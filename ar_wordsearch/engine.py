from time import perf_counter
import cv2 as cv
import numpy as np
from .geometry import Config, transform, update_centers
from .preprocessing import gray
from .detector import centred, detect, snap
from .solve import orient, stabilize
from .reader import matrix, observe
from .tracker import Tracker
from .memory import CLEAR, Puzzle, by_features, by_outline, clearness, contradicts, outlines
from .occlusion import PITCH, Reference, aligned, cells_in_view
from .overlay import layer, project


# Academic reference:
# Lab 2, CV_Lab2_3_Filtering_and_Morphological_Operations.ipynb
#   section 4.1, cells 25/26: Sobel
# Lab 6, CV_Lab6_Feature_Detection_and_Matching.ipynb
#   section 2, cell 14: the matrix M of gradient products
# Assignment: T4 page 5, do not read frames with motion blur
# Purpose: the smaller eigenvalue of M is low if one direction was smeared.
def directional_detail(patch):
    """Normalized gradient energy along the weakest direction at a fixed scale."""
    x,y = (cv.Sobel(patch,cv.CV_32F,a,b,ksize=3)/8 for a,b in [(1,0),(0,1)])
    cross = np.mean(x*y)
    tensor = [[np.mean(x*x),cross],[cross,np.mean(y*y)]]
    return np.linalg.eigvalsh(tensor)[0]/max(1.,patch.var())


# Academic reference:
# Not in the supplied labs.
# Outside the labs: state machine, required by the assignment.
# Assignment: T4 page 5, "State Machine" with SEARCH, LOCK, READ, TRACK and LOST
# Purpose: connect all stages and decide in every frame which of them must run.
class Engine:
    HOLD = 4          # fresh undecided frames before the overlay is withdrawn
    STRANGER = 8      # evidence for another puzzle: one clear sighting where the old page
                      # was, else eight sightings in a row

    def __init__(self,words,config=Config()):
        self.words = tuple(words)
        self.cfg = config
        self.frames = self.detections = self.reads = self.updates = self.index = 0
        self.last_frame = None
        self.times = {}
        # The first ORB call starts OpenCL, about 200 ms. Pay it before the camera runs,
        # not at the moment the first puzzle is stored.
        cv.ocl.haveOpenCL()
        self.reset()

    def reset(self):
        """Forget every puzzle and start over."""
        self.puzzle = None
        self.known = []
        self.reason = ""
        self.strangers = 0
        self.last_quad = None
        self.repeats = 0
        self.release()
        self.state = "SEARCH"
        self.note = "Show the complete black frame"

    def release(self):
        """Drop the pose and everything drawn with it. Solved puzzles stay in memory."""
        self.grids = []
        self.debug = {}
        self.grid = self.solution = self.overlay = self.tracker = self.blocked = None
        self.pose = self.hidden = None
        self.samples = []
        self.output = None
        self.stable = self.age = self.doubt = self.denied = 0
        self.calm = None
        self.sharpness = 0.
        self.evidence = {}

    def lost(self,reason):
        evidence = self.evidence
        if self.puzzle and self.grid is not None:
            self.last_quad = self.grid.q.copy()
        self.release()
        self.evidence = evidence
        self.strangers = 0
        self.state = "LOST"
        self.note = self.reason = reason

    def mark(self,stage):
        now = perf_counter()
        self.times[stage] = self.times.get(stage,0)+(now-self.clock)*1000
        self.clock = now

    def seen_before(self,frame):
        """The phone supplies fewer images than the driver returns. Compare a sample first."""
        old = self.last_frame
        if (old is not None and old.shape==frame.shape and np.array_equal(old[::36],frame[::36])
                and np.array_equal(old,frame)):
            self.repeats += 1
            return True
        self.last_frame = frame.copy()
        self.repeats = 0
        return False

    def process(self, frame, still=False):
        self.clock = perf_counter()
        self.times = {}
        self.frames += 1
        if still:
            self.reset()
        self.repeated = self.seen_before(frame)
        if self.repeated and not still:
            if self.state=="TRACK" and self.output is not None:
                self.mark("repeat")
                return self.output
            # A frozen source repeats without end. Its frames count after two repeats.
            if self.known and self.state in ("LOST","SEARCH") and self.repeats<3 and not self.strangers:
                self.search_note()
                self.mark("repeat")
                return frame
        g = gray(frame)
        self.mark("gray")
        if still:
            return self.read_still(frame,g)
        if self.state=="TRACK":
            reason = self.follow(frame,g)
            if reason and not self.relocate(frame,g):
                self.strangers_after(reason,frame)
                return frame
        elif self.state in ("LOCK","READ"):
            if not self.prepare(frame,g):
                return frame
        else:
            if not (self.known and self.relocate(frame,g)):
                if not self.known:
                    self.search(g)
                    if self.grids:
                        self.begin(g)
                elif self.unfamiliar(frame,g):
                    self.puzzle = None
                    self.begin(g)
                return frame
        self.output = project(frame,self.grid,self.overlay,self.blocked)
        self.mark("project")
        return self.output

    def search_note(self):
        if self.state=="LOST":
            self.state = "SEARCH"
        self.note = "Page hidden, solution kept" if self.known else "Show the complete black frame"

    def strangers_after(self,reason,frame):
        """Lost. The same image may already show that another puzzle replaced this one."""
        self.lost(reason)
        grids,self.grids = self.found,[]
        self.strangers = bool(grids) and self.replaced(frame,grids)

    def search(self,g):
        self.detections += 1
        self.debug = {}
        self.grids = self.found = detect(g,self.cfg,self.debug)
        self.mark("detect")
        if not self.grids:
            self.note = "Page hidden, solution kept" if self.known else "No regular letter grid"

    def begin(self,g):
        """Follow the selected grid until it can be read."""
        self.index %= len(self.grids)
        self.grid = self.grids[self.index]
        self.tracker = Tracker(g,self.grid.q)
        self.samples = []
        self.stable = self.age = self.strangers = self.denied = 0
        self.calm = None
        self.mark("seed")
        self.state,self.note = "LOCK","Hold still"

    def read_still(self,frame,g):
        self.search(g)
        if not self.grids:
            return frame
        self.index %= len(self.grids)
        self.grid = self.grids[self.index]
        self.solution,_ = orient(self.grid,self.grid.warp(g),self.words,self.cfg)
        self.reads += 1
        self.grid = self.solution.grid
        self.mark("read")
        self.overlay = layer(self.solution)
        self.state = "READ"
        self.note = "Orientation unclear" if self.solution.ambiguous else "Single image"
        self.mark("layer")
        out = project(frame,self.grid,self.overlay)
        self.mark("project")
        return out

    def move(self,q):
        """Blend small jitter, follow real movement without lag."""
        motion = float(np.linalg.norm(q-self.grid.q,axis=1).mean())
        weight = min(1.,.3+.35*motion)
        self.grid.update(self.grid.q*(1-weight)+q*weight)
        return motion

    # ---------------------------------------------------------------- following a page

    def follow(self,frame,g):
        """Advance and verify the pose. Return the reason if it cannot be trusted."""
        before = self.pose
        q = self.tracker.step(g)
        self.mark("flow")
        reason,view = "Pose lost: "+self.tracker.reason,None
        if q is not None:
            q,view = self.puzzle.inspect(frame,q,self.smear(before,q))
            reason = self.judge(view,q)
        if reason:
            # Flow can slip or fail under blur. Register the stored page at the other
            # likely positions before the costly search of the whole image.
            kept = reason,view
            q,view = self.rescue(frame,before)
            if q is not None:
                reason = self.judge(view,q)
            else:
                reason,view = kept
        self.mark("verify")
        self.note_evidence(view)
        if reason:
            return reason
        self.accept(g,q,view)

    def smear(self,before,q):
        """Displacement of the page centre in rectified pixels, the likely blur direction."""
        grid = self.puzzle.grid(q)
        centre = transform([before.mean(0),q.mean(0)],grid.H)
        return np.diff(centre,axis=0)[0]*PITCH/grid.cell

    def steady(self,q):
        """Without letters to confirm it, only a small step from the last pose is trusted."""
        pitch = np.sqrt(cv.contourArea(self.pose)/self.puzzle.reference.energy.size)
        return np.linalg.norm(q-self.pose,axis=1).max()<.5*pitch

    def judge(self,view,q):
        """Empty if the overlay may be shown. Doubt is tolerated briefly, contradiction never."""
        if view.verdict=="same":
            self.doubt = 0
            return ""
        if (view.verdict=="unclear" and view.agreement>.2 and self.tracker.ratio>=.8 and self.tracker.error<1.5\
                and self.steady(q)):
            self.doubt += 1
            if self.doubt<=self.HOLD:
                return ""
        return dict(different="Letters disagree",outside="Page leaves the image",
                    unclear="Page unclear")[view.verdict]+f", agreement {view.agreement:.2f}"

    def rescue(self,frame,before):
        if self.tracker.score<.25:
            return None,None
        for shift in self.tracker.shifts[:3]:
            q,view = self.puzzle.inspect(frame,before+shift)
            if view.verdict=="same":
                self.tracker.ratio,self.tracker.error = 1.,0.
                return q,view
        return None,None

    def accept(self,g,q,view):
        self.age += 1
        motion = self.move(q)
        self.pose = np.float32(q)
        self.blocked = self.suppress(view)
        self.tracker.advance(g,self.pose,self.blocked)
        update_centers(self.solution.cells,self.grid)
        self.improve(g,view,motion)
        self.note = f"{len(self.tracker.points)} pts   {100*max(0,view.agreement):.0f}% match"

    def suppress(self,view):
        """Hide at once where an object is certain. A weak cell needs two looks to change."""
        if self.hidden is None or self.hidden.shape!=view.covered.shape:
            self.hidden = np.where(view.covered,2,0)
        else:
            step = np.where(view.covered,1,-1)
            self.hidden = np.where(view.certain,3,np.clip(self.hidden+step,0,3))
        return Reference.paint(view.foreign,self.hidden>=2)

    def improve(self,g,view,motion):
        """Replace the stored page by a clearly better image of itself, at measured corners."""
        puzzle = self.puzzle
        pitch = np.sqrt(cv.contourArea(self.pose)/view.visible.size)
        steady = (view.verdict=="same" and view.visible.all() and not view.covered.any()
                  and motion<.06*pitch and self.age%5==0)
        if not steady:
            return
        frame = self.last_frame
        corners = snap(g,self.pose,pitch)
        if corners is None:
            return
        grid = puzzle.grid(corners)
        patch = aligned(frame,grid)
        offset = np.linalg.norm(corners-self.pose,axis=1).max()/pitch
        quality = clearness(patch)
        if not (quality>1.1*puzzle.quality or offset>.05 and quality>.95*puzzle.quality):
            return
        # The letters must agree with the old reference. The corners come from the frame
        # line and not from the old reference, so errors cannot add up over updates.
        if puzzle.view(frame,corners).verdict!="same":
            return
        keyframe = grid.warp(g)
        if quality>1.1*puzzle.quality:
            self.correct(keyframe)
        fresh = Puzzle.learn(puzzle.solution,self.overlay,patch,keyframe)
        self.known = [fresh]+[p for p in self.known if p is not puzzle]
        self.puzzle = fresh
        self.pose = corners
        self.updates += 1
        size = fresh.anchor.shape[::-1]
        self.tracker = Tracker(g,corners,fresh.pattern,size)
        self.mark("reference")

    def correct(self,patch):
        """Read a sharper image of the same page once. Better template scores win."""
        sample = observe(patch,self.solution.grid,self.cfg)
        if sample[0].max(1).mean()<=self.solution.quality:
            return
        before = matrix(self.solution.cells)
        stabilize(self.solution,[sample],self.words)
        update_centers(self.solution.cells,self.grid)
        if matrix(self.solution.cells)!=before:
            self.overlay = layer(self.solution)

    def note_evidence(self,view):
        t = self.tracker
        self.evidence = dict(score=round(t.score,3),inliers=round(t.ratio,3),rms=round(t.error,3),
                             points=len(t.points),flow=t.reason,doubt=self.doubt)
        if view is not None:
            self.evidence.update(verdict=view.verdict,agreement=round(view.agreement,3),
                                 fit=round(view.fit,3),legible=round(view.legible,3),blur=view.blur,
                                 covered=int(view.covered.sum()),visible=int(view.visible.sum()),
                                 cells=view.visible.size)

    # ---------------------------------------------------------------- finding a page again

    def relocate(self,frame,g):
        """Find a solved page again without reading letters."""
        self.search_note()
        self.search(g)
        scale = min(1.,self.cfg.detection_width/max(g.shape))
        hit = by_outline(frame,outlines(self.grids,self.debug,scale),self.known)
        self.mark("outline")
        if hit is None:
            q = by_features(g,self.known[0])
            if q is not None:
                q,view = self.known[0].inspect(frame,q)
                hit = (self.known[0],q,view) if view.verdict=="same" else None
            self.mark("features")
        if hit is None:
            return False
        self.resume(*hit,g)
        return True

    def resume(self,puzzle,q,view,g):
        self.puzzle = puzzle
        self.known = [puzzle]+[p for p in self.known if p is not puzzle]
        self.solution,self.overlay = puzzle.solution,puzzle.overlay
        self.grid = self.solution.grid
        self.grid.update(q)
        self.pose = np.float32(q)
        self.hidden = None
        self.blocked = self.suppress(view)
        self.tracker = Tracker(g,q,puzzle.pattern,puzzle.anchor.shape[::-1])
        self.tracker.ratio = 1.
        self.tracker.place(q,self.blocked)
        self.age = self.strangers = self.doubt = 0
        update_centers(self.solution.cells,self.grid)
        self.note_evidence(view)
        self.mark("resume")
        self.state,self.note = "TRACK","Found again"

    def replaced(self,frame,grids):
        """One clear sighting of letters that belong to no stored page."""
        self.index %= len(grids)
        grid = grids[self.index]
        return contradicts(frame,grid.q,self.known)

    def unfamiliar(self,frame,g):
        """True if another puzzle deserves a closer look. Reading still needs more proof."""
        weight = self.replaced(frame,self.grids) if self.grids else 0
        if not weight:
            self.strangers = 0
            return False
        grid = self.grids[self.index]
        # A page in the old position replaced it. A page elsewhere may just be a neighbour.
        same_place = (self.last_quad is not None
                      and cv.pointPolygonTest(self.last_quad,tuple(map(float,grid.q.mean(0))),False)>=0)
        self.strangers += weight if same_place else 1
        self.evidence = dict(stranger=weight,strangers=self.strangers,same_place=same_place)
        return self.strangers >= self.STRANGER

    # ---------------------------------------------------------------- reading a new page

    def prepare(self,frame,g):
        """LOCK and READ. True once the puzzle is solved or recognised."""
        if self.repeated:
            # No new image, so no new evidence about movement.
            motion = self.calm or 0.
        else:
            q = self.tracker.step(g)
            self.mark("flow")
            if q is None:
                self.lost("Pose lost: "+self.tracker.reason)
                return False
            motion = self.calm = self.move(q)
        self.age += 1
        return self.recognise(frame,g) or self.read(frame,g,motion)

    def recognise(self,frame,g):
        """A grid being locked may be a stored page that was blurred a moment ago."""
        if not self.known or self.solution is not None:
            return False
        hit = by_outline(frame,[self.grid.q],self.known)
        self.mark("outline")
        if hit:
            self.resume(*hit,g)
            return True
        # Two clear sightings, or sixteen weak ones, before any letter is read.
        weight = contradicts(frame,self.grid.q,self.known)
        self.denied = self.denied+weight if weight else 0
        return False

    def read(self,frame,g,motion):
        patch = self.grid.warp(g)
        # Variance of the Laplacian: few strong second derivatives mean a blurred page.
        # Not in the supplied labs. It serves "do not read blurred frames" (T4 page 5).
        self.sharpness = float(cv.Laplacian(patch,cv.CV_32F).var())
        self.mark("clarity")
        if self.age>65:
            self.lost("Retry with a clear view")
            return False
        pitch = np.sqrt(cv.contourArea(self.grid.q)/(self.grid.rows*self.grid.cols))
        standard = cv.resize(patch,(48*self.grid.cols,48*self.grid.rows))
        if (motion > .18*pitch or self.sharpness<self.cfg.min_sharpness
                or directional_detail(standard)<.027):
            self.stable = 0
            self.note = "Hold still / improve focus"
            return False
        self.stable += 1
        if self.stable<2 or self.known and self.denied<2*CLEAR and self.solution is None:
            return False
        if self.state=="LOCK":
            self.state = "READ"
            corners = snap(g,self.grid.q,pitch)
            if corners is not None:
                self.grid.update(corners)
                patch = self.grid.warp(g)
            # Curved paper hides a line from snap, so ask the letters about every corner.
            if centred(g,self.grid.q,self.grid.rows,self.grid.cols)<.4:
                self.lost("Corners unclear")
                return False
            self.solution,sample = orient(self.grid,patch,self.words,self.cfg)
            self.reads += 1
            if self.solution.ambiguous:
                self.lost("Orientation unclear")
                return False
            self.grid = self.solution.grid
            self.tracker = Tracker(g,self.grid.q)
            self.draft = aligned(frame,self.grid)
            self.keyframe = self.grid.warp(g)
            self.reference = Reference(self.draft)
        elif self.repeated and self.repeats<3:
            sample = self.samples[-1]
        else:
            view = self.reference.view(aligned(frame,self.grid),cells_in_view(self.grid,frame.shape))
            if view.verdict!="same" or view.covered.mean()>.12:
                self.lost("Need a clear grid")
                return False
            sample = observe(patch,self.grid,self.cfg)
        self.samples.append(sample)
        self.note = f"Reading {len(self.samples)} / {self.cfg.votes}"
        self.mark("read")
        if len(self.samples)<self.cfg.votes:
            return False
        agreement = stabilize(self.solution,self.samples,self.words)
        if agreement<.88 or self.solution.quality<.78:
            self.lost("Low agreement / move closer")
            return False
        self.store(frame,g)
        return True

    def store(self,frame,g):
        """Keep the solved page. The same letters read twice are one puzzle."""
        self.overlay = layer(self.solution)
        self.puzzle = Puzzle.learn(self.solution,self.overlay,self.draft,self.keyframe)
        rows = matrix(self.solution.cells)
        self.known = [self.puzzle]+[p for p in self.known if matrix(p.solution.cells)!=rows][:2]
        q = self.puzzle.refine(frame,self.grid.q)
        self.grid.update(q)
        self.pose = np.float32(q)
        self.tracker = Tracker(g,q,self.puzzle.pattern,self.puzzle.anchor.shape[::-1])
        self.blocked = self.hidden = None
        self.age = self.doubt = 0
        self.state,self.note = "TRACK","Locked"
        self.mark("layer")
