from time import perf_counter
import cv2 as cv
import numpy as np
from .geometry import Config, transform, update_centers
from .preprocessing import gray
from .detector import detect
from .solve import orient, stabilize
from .reader import observe
from .tracker import Tracker
from .memory import DIFFERENT, FOUND, Puzzle, by_features, by_outline, outlines
from .occlusion import PITCH, Reference, aligned, cells_in_view
from .overlay import layer, project


def directional_detail(patch):
    """Normalized gradient energy along the weakest direction at a fixed scale."""
    x,y = (cv.Sobel(patch,cv.CV_32F,a,b,ksize=3)/8 for a,b in [(1,0),(0,1)])
    cross = np.mean(x*y)
    tensor = [[np.mean(x*x),cross],[cross,np.mean(y*y)]]
    return np.linalg.eigvalsh(tensor)[0]/max(1.,patch.var())


class Engine:
    def __init__(self,words,config=Config()):
        self.words = tuple(words)
        self.cfg = config
        self.frames = self.detections = self.index = 0
        self.reset()

    def reset(self):
        """Forget every puzzle and start over."""
        self.puzzle = None
        self.known = []
        self.reason = ""
        self.strangers = 0
        self.last_quad = None
        self.release()
        self.state = "SEARCH"
        self.note = "Show the complete black frame"

    def release(self):
        """Drop the pose and everything drawn with it. Solved puzzles stay in memory."""
        self.grids = []
        self.debug = {}
        self.grid = self.solution = self.overlay = self.tracker = self.blocked = None
        self.reference = self.anchor_image = None
        self.samples = []
        self.previous = self.output = None
        self.stable = self.age = 0
        self.sharpness = 0.

    def lost(self,reason):
        if self.puzzle and self.grid is not None:
            self.last_quad = self.grid.q.copy()
        self.release()
        self.strangers = 0
        self.state = "LOST"
        self.note = self.reason = reason

    def mark(self,stage):
        now = perf_counter()
        self.times[stage] = (now-self.clock)*1000
        self.clock = now

    def process(self, frame, still=False):
        self.clock = perf_counter()
        self.times = {}
        self.frames += 1
        if still:
            self.reset()
        if self.state=="TRACK" and self.previous is not None and np.array_equal(frame,self.previous):
            # The phone supplies fewer images than the driver returns.
            self.mark("repeat")
            return self.output
        g = gray(frame)
        self.mark("gray")
        if still:
            return self.read_still(frame,g)
        if self.state=="TRACK":
            reason = self.follow(frame,g)
            if reason and not self.relocate(frame,g):
                self.lost(reason)
                return frame
        elif self.state in ("LOCK","READ"):
            q = self.tracker.step(g)
            self.mark("flow")
            if q is None:
                self.lost("Pose lost: "+self.tracker.reason)
                return frame
            motion = self.move(q)
            self.age += 1
            if not self.read(frame,g,motion):
                return frame
        else:
            if self.state=="LOST":
                self.state = "SEARCH"
                self.note = "Page hidden, solution kept" if self.known else "Show the complete black frame"
            if not (self.known and self.relocate(frame,g)):
                if not self.known:
                    self.search(g)
                    if self.grids:
                        self.begin(g)
                elif self.unfamiliar(g):
                    self.puzzle = None
                    self.begin(g)
                return frame
        self.previous = frame.copy()
        self.output = project(frame,self.grid,self.overlay,self.blocked)
        self.mark("project")
        return self.output

    def search(self,g):
        self.detections += 1
        self.debug = {}
        self.grids = detect(g,self.cfg,self.debug)
        self.mark("detect")
        if not self.grids:
            self.note = "Page hidden, solution kept" if self.known else "No regular letter grid"

    def begin(self,g):
        """Start reading the selected grid."""
        self.index %= len(self.grids)
        self.grid = self.grids[self.index]
        self.tracker = Tracker(g,self.grid.q)
        self.samples = []
        self.stable = self.age = self.strangers = 0
        self.mark("seed")
        self.state,self.note = "LOCK","Hold still"

    def read_still(self,frame,g):
        self.search(g)
        if not self.grids:
            return frame
        self.index %= len(self.grids)
        self.grid = self.grids[self.index]
        self.solution,_ = orient(self.grid,self.grid.warp(g),self.words,self.cfg)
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
        weight = min(1.,.4+.3*motion)
        self.grid.update(self.grid.q*(1-weight)+q*weight)
        return motion

    def follow(self,frame,g):
        """Advance the pose and verify it. Return the reason if it cannot be trusted."""
        before = self.grid.q.copy()
        q = self.tracker.step(g)
        self.mark("flow")
        if q is None:
            return "Pose lost: "+self.tracker.reason
        self.move(q)
        self.age += 1
        return self.verify(frame,before)

    def verify(self,frame,before=None):
        current = aligned(frame,self.grid)
        if self.age%12==0 or self.tracker.error>.85 or len(self.tracker.points)<65 or before is None:
            corrected = self.tracker.reanchor(self.anchor_image,gray(current),self.grid.q)
            if corrected is not None:
                self.grid.update(corrected)
                current = aligned(frame,self.grid)
            self.mark("anchor")
        motion = None
        if before is not None:
            centre = before.mean(0)
            motion = np.diff(transform([centre,self.grid.q.mean(0)],self.grid.H),axis=0)[0]*PITCH/self.grid.cell
        self.blocked,changed = self.reference.compare(current,cells_in_view(self.grid,frame.shape),motion)
        self.mark("verify")
        if changed:
            return "Content changed"
        if len(self.tracker.points)<90:
            mask = cv.warpPerspective(cv.resize(self.blocked,self.grid.size),self.grid.inverse,
                                      frame.shape[1::-1],flags=cv.INTER_NEAREST)
            self.tracker.replenish(mask)
            self.mark("replenish")
        update_centers(self.solution.cells,self.grid)
        self.note = f"{len(self.tracker.points)} pts   {self.tracker.error:.2f} px RMS"

    def relocate(self,frame,g):
        """Find a solved page again without reading letters."""
        self.search(g)
        scale = min(1.,self.cfg.detection_width/max(g.shape))
        self.quads = outlines(self.grids,self.debug,scale)
        score,puzzle,q = by_outline(frame,self.quads,self.known)
        self.familiar = score
        self.mark("outline")
        if score<FOUND:
            q = by_features(g,self.known[0])
            self.mark("features")
            if q is None:
                return False
            puzzle = self.known[0]
            score,q = puzzle.refine(frame,q)
            if score<FOUND:
                return False
        return self.resume(puzzle,q,frame,g)

    def resume(self,puzzle,q,frame,g):
        grids,debug = self.grids,self.debug
        self.puzzle = puzzle
        self.known = [puzzle]+[p for p in self.known if p is not puzzle]
        self.solution,self.overlay = puzzle.solution,puzzle.overlay
        self.reference,self.anchor_image = puzzle.reference,puzzle.anchor
        self.grid = self.solution.grid
        self.grid.update(q)
        self.tracker = Tracker(g,q)
        self.age = self.strangers = 0
        reason = self.verify(frame)
        if reason:
            self.release()
            self.grids,self.debug = grids,debug
            return False
        self.state = "TRACK"
        return True

    def unfamiliar(self,g):
        """True once another sharp puzzle has clearly taken the place of the old one."""
        if not self.grids or self.familiar>=DIFFERENT:
            self.strangers = 0
            return False
        self.index %= len(self.grids)
        grid = self.grids[self.index]
        if directional_detail(grid.warp(g))<.027:
            return False
        self.strangers += 1
        # A page in the old position replaced it. A page elsewhere may just be a neighbour.
        same_place = (self.last_quad is not None
                      and cv.pointPolygonTest(self.last_quad,tuple(map(float,grid.q.mean(0))),False)>=0)
        return self.strangers >= (1 if same_place else 12)

    def read(self,frame,g,motion):
        patch = self.grid.warp(g)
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
        if self.stable<2:
            return False
        if self.state=="LOCK":
            self.state = "READ"
            self.solution,sample = orient(self.grid,patch,self.words,self.cfg)
            if self.solution.ambiguous:
                self.lost("Orientation unclear")
                return False
            self.grid = self.solution.grid
            self.tracker = Tracker(g,self.grid.q)
            initial = aligned(frame,self.grid)
            self.anchor_image = gray(initial)
            self.reference = Reference(initial)
        else:
            mask,changed = self.reference.compare(aligned(frame,self.grid),cells_in_view(self.grid,frame.shape))
            if changed or cv.countNonZero(mask)>.12*mask.size:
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
        self.overlay = layer(self.solution)
        self.state,self.note = "TRACK","Locked"
        self.puzzle = Puzzle(self.solution,self.overlay,self.reference,self.anchor_image,patch)
        self.known = [self.puzzle]+self.known[:2]
        self.mark("layer")
        return True

