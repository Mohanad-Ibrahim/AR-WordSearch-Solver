"""Compare a rectified view with the stored page: which puzzle, and what covers it.

Three questions are kept apart because they need different evidence.
* Is this the same puzzle? The distinctive part of every letter votes.
* Is something lying on the page? It has another colour, or adds dark ink to paper.
* Is the view merely poor? Blur and a small offset affect all cells alike.
"""
from dataclasses import dataclass
import cv2 as cv
import numpy as np
from .geometry import rectangle, transform
from .preprocessing import gray

PITCH = 24
SAME = .6
REACH = 2

# Mean distinctive agreement over the visible cells. Measured in docs/TESTING.md.
# Right page: at least .47 sharp and .63 blurred. Wrong page or a slip by one letter:
# at most .10 sharp and .52 blurred.
SURE,SURE_BLURRED = .40,.58
WRONG = .15


def aligned(frame, grid):
    size = grid.cols*PITCH, grid.rows*PITCH
    return cv.warpPerspective(frame,cv.getPerspectiveTransform(grid.q,rectangle(*size)),size)


def tiles(a):
    s = PITCH
    return a.reshape(len(a)//s,s,a.shape[1]//s,s).transpose(0,2,1,3)


def spread(cells):
    """Cell values as an image of the rectified page."""
    return np.repeat(np.repeat(cells,PITCH,0),PITCH,1)


# Academic reference:
# Lab 2, CV_Lab2_3_Filtering_and_Morphological_Operations.ipynb
#   section 6.4, cells 44/45: closing, MORPH_CLOSE
# Assignment: T4 page 5, uneven light and shadow with background normalization
# Purpose: the same correction as preprocessing.ink, without the threshold.
def contrast(patch):
    """Ink on white paper. The closing keeps the step at a shadow edge, so a shadow vanishes."""
    g = gray(patch)
    paper = cv.morphologyEx(g,cv.MORPH_CLOSE,np.ones((19,19),np.uint8))
    return cv.GaussianBlur(cv.divide(g,np.maximum(paper,1),scale=255),(5,5),1)


# Academic reference:
# Lab 6, CV_Lab6_Feature_Detection_and_Matching.ipynb
#   section 6, cells 71/72: TM_CCOEFF_NORMED
# Assignment: T4 page 5, page replacement and occlusion
# Purpose: one zero-mean unit vector per cell, ready for normalized correlation.
def signature(normalized):
    a = tiles(normalized)[:,:,3:-3,3:-3].astype(np.float32)
    a -= a.mean((2,3),keepdims=True)
    return a/np.maximum(np.linalg.norm(a,axis=(2,3),keepdims=True),1)


# Academic reference:
# Lab 6, CV_Lab6_Feature_Detection_and_Matching.ipynb
#   section 6, cell 71: correlation after subtracting a mean
# Outside the labs: own step: the mean letter is subtracted in addition to the mean brightness.
# Assignment: T4 page 5, detect that another page replaced this one
# Purpose: remove what all letters share, so that only the difference between letters counts.
def distinctive(structure, common):
    """Glyph evidence without the average letter, which every puzzle shares.

    Bold letters are all dark blobs near the cell center, so plain correlation between
    different letters reaches .9. Only the remainder tells one letter from another.
    """
    a = structure-common
    return a/np.maximum(np.linalg.norm(a,axis=(2,3),keepdims=True),1e-3)


def agreement(structure, found, usable):
    """Distinctive correlation per cell. Both sides lose their own average letter, so
    unrelated pages score zero on average, sharp or blurred."""
    if not usable.any():
        return np.zeros(usable.shape,np.float32)
    return (distinctive(structure,structure[usable].mean(0))
            *distinctive(found,found[usable].mean(0))).sum((2,3))


def edges(normal):
    """Mean gradient strength. It depends on the view alone, not on the reference."""
    a = normal.astype(np.float32)
    return float(np.hypot(cv.Sobel(a,cv.CV_32F,1,0),cv.Sobel(a,cv.CV_32F,0,1)).mean())


# Academic reference:
# Lecture 1, lecture1_computer_vision.ipynb
#   section 2.2, cells 15/16: separate colour from brightness (HSV)
# Outside the labs: normalized RGB instead of the HSV of the lab, stable for almost grey paper.
# Assignment: T4 page 5 and T5 page 6, occlusion, with shadow tolerated
# Purpose: skin changes the share of red, green and blue. A shadow changes only the brightness.
def tone(patch):
    """Colour without brightness. A shadow keeps it, skin changes it."""
    a = cv.GaussianBlur(patch,(3,3),0).astype(np.float32)+4
    return a/a.sum(2,keepdims=True)


def cells_in_view(grid, shape):
    """Cells whose four corners lie inside the camera image."""
    x,y = np.meshgrid(np.arange(grid.cols+1),np.arange(grid.rows+1))
    points = np.column_stack((x.ravel(),y.ravel()))*grid.cell
    p = transform(points,grid.inverse).reshape(grid.rows+1,grid.cols+1,2)
    inside = ((p>=0) & (p<=np.array(shape[1::-1])-1)).all(2)
    return inside[:-1,:-1] & inside[1:,:-1] & inside[:-1,1:] & inside[1:,1:]


# Academic reference:
# Lab 6, CV_Lab6_Feature_Detection_and_Matching.ipynb
#   section 5, cell 57: filter2D with an own kernel
# Outside the labs: linear motion blur kernel.
# Assignment: T1 page 3 (motion blur) and T4 page 5
# Purpose: blur the stored page like the moving camera does, before comparing them.
def streak(size, vector):
    """Line kernel for motion blur along a displacement in rectified pixels."""
    kernel = np.zeros((2*size+1,2*size+1),np.float32)
    d = vector/max(1e-6,np.linalg.norm(vector))*size
    c = np.array([size,size])
    cv.line(kernel,tuple(map(int,np.rint(c-d))),tuple(map(int,np.rint(c+d))),1.,1)
    return kernel/kernel.sum()


@dataclass
class View:
    """What one frame says about the stored page at one pose."""
    mask: np.ndarray       # pixels where nothing may be drawn
    covered: np.ndarray    # cells with a foreign object
    identity: np.ndarray   # distinctive agreement per cell
    visible: np.ndarray    # cells inside the camera image
    fit: float             # median plain correlation, drops with blur and offset
    agreement: float       # mean identity of the usable cells
    legible: float         # share of usable cells that show a clear letter
    blur: float            # blur added to the reference to explain the view
    certain: np.ndarray    # covered cells that need no second look
    foreign: np.ndarray    # pixels of another object

    @property
    def verdict(self):
        if self.visible.mean()<.3:
            return "outside"
        if self.agreement>=(SURE_BLURRED if self.blur else SURE):
            return "same"
        # Only clear letters can contradict. A smeared or covered page stays undecided.
        if self.legible>=.4 and self.agreement<WRONG:
            return "different"
        return "unclear"


# Academic reference:
# Lab 6, CV_Lab6_Feature_Detection_and_Matching.ipynb
#   section 6, cells 71/72: normalized correlation
# Lab 6, CV_Lab6_Feature_Detection_and_Matching.ipynb
#   section 9, cells 113/114: masks
# Lab 2, CV_Lab2_3_Filtering_and_Morphological_Operations.ipynb
#   section 6, cell 34: morphology cleans the mask
# Assignment: T4 page 5 "Occlusion and Lighting", T5 page 6 "Occlusion"
# Purpose: decide for every cell: same letter, covered by an object, or merely unclear.
class Reference:
    def __init__(self, patch):
        self.patch = patch
        self.normal = contrast(patch)
        self.structure = signature(self.normal)
        self.energy = self.ink(self.normal)
        self.edges = edges(self.normal)
        self.small = cv.resize(patch,None,fx=.5,fy=.5,interpolation=cv.INTER_AREA).astype(np.float32)
        self.smeared = {}

    @staticmethod
    def ink(normal):
        return tiles(normal)[:,:,3:-3,3:-3].astype(np.float32).std((2,3))

    def variant(self, key, kernel=None):
        """The stored page as a blurred camera would show it."""
        if key not in self.smeared:
            patch = (cv.GaussianBlur(self.patch,(0,0),key) if kernel is None
                     else cv.filter2D(self.patch,-1,kernel))
            normal = contrast(patch)
            result = normal,signature(normal)
            if kernel is not None:
                return result
            self.smeared[key] = result
        return self.smeared[key]

    def explain(self, found, visible, motion):
        """Reference variant that fits best. Blur is a cause, not a disagreement."""
        best = self.normal,self.structure,0.
        corr = (self.structure*found).sum((2,3))
        if not visible.any() or np.median(corr[visible])>=.88:
            return best,corr
        trials = [(s,self.variant(s)) for s in (.8,1.3,2.)]
        length = 0 if motion is None else float(np.linalg.norm(motion))
        if length>1.5:
            trials += [(size,self.variant(None,streak(size,motion))) for size in
                       sorted({int(np.clip(round(length*f),1,7)) for f in (.15,.3,.5)})]
        for size,(normal,structure) in trials:
            trial = (structure*found).sum((2,3))
            if np.median(trial[visible])>np.median(corr[visible]):
                corr,best = trial,(normal,structure,float(size))
        return best,corr

    @staticmethod
    def settle(normal, norm):
        """One common shift of the whole page, up to 3 of 24 pixels.

        The right page gains from it. Cells of another page would each need a different
        shift, so a wrong puzzle gains nothing.
        """
        area = cv.copyMakeBorder(norm,3,3,3,3,cv.BORDER_REPLICATE)
        score = cv.matchTemplate(area[::2,::2],normal[::2,::2],cv.TM_CCOEFF_NORMED)
        x,y = (np.array(cv.minMaxLoc(score)[3])*2).tolist()
        return area[y:y+norm.shape[0],x:x+norm.shape[1]]

    @staticmethod
    def wander(normal, norm, corr, doubtful):
        """Bent paper moves single letters. Only used to decide whether a cell is covered."""
        s,edge,corr = PITCH,3,corr.copy()
        for r,c in np.argwhere(doubtful):
            y,x = r*s+edge,c*s+edge
            part = normal[y:y+s-2*edge,x:x+s-2*edge]
            area = norm[y-REACH:y+s-2*edge+REACH,x-REACH:x+s-2*edge+REACH]
            corr[r,c] = max(corr[r,c],cv.minMaxLoc(cv.matchTemplate(area,part,cv.TM_CCOEFF_NORMED))[1])
        return corr

    def foreign(self, patch, normal, norm, clean):
        """Pixels of another colour, and new dark ink on paper."""
        new = cv.resize(patch,None,fx=.5,fy=.5,interpolation=cv.INTER_AREA)
        sample = clean[::2,::2]
        if sample.sum()<150:
            sample = np.ones(sample.shape,bool)
        gain = np.median(new[sample][::3],0)/np.maximum(np.median(self.small[sample][::3],0),1)
        change = tone(new)-tone(np.uint8(np.clip(self.small*gain,0,255)))
        # Colour carries no information where the image is almost black.
        coloured = np.uint8((change**2).sum(2)>np.maximum(.06,3.5/np.maximum(gray(new),1))**2)
        coloured = cv.resize(coloured,norm.shape[::-1],interpolation=cv.INTER_NEAREST)>0
        # One pixel around the stored ink is tolerated for a small offset.
        dark = norm<cv.erode(normal,np.ones((5,5),np.uint8)).astype(np.int16)-70
        mask = cv.morphologyEx(np.uint8(coloured | dark)*255,cv.MORPH_OPEN,np.ones((3,3),np.uint8))
        return cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((5,5),np.uint8))

    def match(self, norm, visible, motion=None):
        """Best explanation of a view by blur and one small shift of the page."""
        found = signature(norm)
        (normal,structure,blur),corr = self.explain(found,visible,motion)
        if visible.any() and np.median(corr[visible])<.95:
            moved = self.settle(normal,norm)
            near = signature(moved)
            trial = (structure*near).sum((2,3))
            if np.median(trial[visible])>np.median(corr[visible]):
                norm,found,corr = moved,near,trial
        return norm,found,corr,normal,structure,blur

    def glance(self, norm, visible):
        """Quick identity of a normalized patch, without looking for objects.

        Returns agreement, the share of legible cells and the sharpness relative to the
        stored page. A blurred reference may fit another puzzle better, so the blur
        chosen by match() does not show whether the view itself is sharp.
        """
        sharp = edges(norm)/max(1e-3,self.edges)
        norm,found,_,_,structure,_ = self.match(norm,visible)
        legible = (self.ink(norm)>.55*self.energy)[visible].mean() if visible.any() else 0.
        score = agreement(structure,found,visible)
        return float(score[visible].mean()) if visible.any() else 0.,float(legible),sharp

    def view(self, patch, visible=None, motion=None):
        norm = contrast(patch)
        visible = np.ones(self.energy.shape,bool) if visible is None else visible
        norm,found,corr,normal,structure,blur = self.match(norm,visible,motion)
        doubtful = (corr<.8) & visible
        if 0<doubtful.sum()<=.5*visible.sum():
            corr = self.wander(normal,norm,corr,doubtful)
        mask = self.foreign(patch,normal,norm,spread((corr>.8) & visible))
        share = tiles(mask).mean((2,3))/255
        # Blur and offset lower all cells. An object lowers some of them.
        limit = min(.72,np.percentile(corr[visible],70)-.18) if visible.any() else .72
        covered = visible & ((corr<limit) | (share>.12))
        usable = visible & (share<.3)
        identity = agreement(structure,found,usable)
        legible = usable & (self.ink(norm)>.55*self.energy)
        return View(self.paint(mask,covered),covered,identity,visible,
                    float(np.median(corr[visible])) if visible.any() else 0.,
                    float(identity[usable].mean()) if usable.any() else 0.,
                    float(legible.sum()/max(1,visible.sum())),blur,
                    covered & ((share>.12) | (corr<.4)),mask)

    @staticmethod
    def paint(foreign, covered):
        """Suppression mask: single pixels of an object and whole unreliable cells."""
        block = np.uint8(spread(covered))*255
        return cv.dilate(cv.max(foreign,block),np.ones((5,5),np.uint8))
