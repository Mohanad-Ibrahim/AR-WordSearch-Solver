from time import perf_counter
import cv2 as cv
import numpy as np
from .geometry import Config, update_centers
from .preprocessing import gray
from .detector import detect
from .solve import orient, stabilize
from .reader import observe
from .tracker import Tracker
from .occlusion import Reference, aligned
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
        self.state = "SEARCH"
        self.note = "Show the complete black frame"
        self.grids = []
        self.debug = {}
        self.grid = self.solution = self.overlay = self.tracker = self.blocked = None
        self.reference = self.anchor_image = None
        self.samples = []
        self.stable = self.age = 0
        self.sharpness = 0.

    def lost(self,reason):
        self.reset()
        self.state = "LOST"
        self.note = reason

    def mark(self,stage):
        now = perf_counter()
        self.times[stage] = (now-self.clock)*1000
        self.clock = now

    def process(self, frame, still=False):
        self.clock = perf_counter()
        self.times = {}
        self.frames += 1
        g = gray(frame)
        self.mark("gray")
        if still or self.state=="LOST":
            self.reset()
        if self.state=="SEARCH":
            self.detections += 1
            self.grids = detect(g,self.cfg,self.debug)
            self.mark("detect")
            if not self.grids:
                self.note = "No regular letter grid"
                return frame
            self.index %= len(self.grids)
            self.grid = self.grids[self.index]
            if still:
                self.solution,_ = orient(self.grid,self.grid.warp(g),self.words,self.cfg)
                self.grid = self.solution.grid
                self.mark("read")
                self.overlay = layer(self.solution)
                self.state = "READ"
                self.note = "Orientation unclear" if self.solution.ambiguous else "Single image"
                self.mark("layer")
            else:
                self.tracker = Tracker(g,self.grid.q)
                self.mark("seed")
                self.state,self.note = "LOCK","Hold still"
                return frame
        else:
            q = self.tracker.step(g)
            self.mark("flow")
            if q is None:
                self.lost("Pose lost")
                return frame
            motion = float(np.linalg.norm(q-self.grid.q,axis=1).mean())
            # Retain more history for subpixel jitter than for deliberate motion.
            weight = .48 if motion<1.5 else .93
            self.grid.update(self.grid.q*(1-weight)+q*weight)
            self.age += 1
            if self.state in ("LOCK","READ"):
                if not self.read(frame,g,motion):
                    return frame
            else:
                current = aligned(frame,self.grid)
                if self.age%12==0 or self.tracker.error>.85 or len(self.tracker.points)<65:
                    corrected = self.tracker.reanchor(self.anchor_image,gray(current),self.grid.q)
                    if corrected is not None:
                        self.grid.update(corrected)
                        current = aligned(frame,self.grid)
                    self.mark("anchor")
                self.blocked,changed = self.reference.compare(current)
                self.mark("verify")
                if changed:
                    self.lost("Content changed")
                    return frame
                if cv.countNonZero(self.blocked)<.03*self.blocked.size:
                    self.tracker.replenish()
                update_centers(self.solution.cells,self.grid)
                self.note = f"{len(self.tracker.points)} pts   {self.tracker.error:.2f} px RMS"
        out = project(frame,self.grid,self.overlay,self.blocked)
        self.mark("project")
        return out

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
            mask,changed = self.reference.compare(aligned(frame,self.grid))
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
        self.mark("layer")
        return True

