import cv2 as cv
import numpy as np
from .geometry import rectangle, transform
from .preprocessing import gray

PITCH = 24
SAME = .6


def aligned(frame, grid):
    size = grid.cols*PITCH, grid.rows*PITCH
    return cv.warpPerspective(frame,cv.getPerspectiveTransform(grid.q,rectangle(*size)),size)


def tiles(a):
    s = PITCH
    return a.reshape(len(a)//s,s,a.shape[1]//s,s).transpose(0,2,1,3)


def contrast(patch):
    g = gray(patch)
    bg = cv.dilate(g,np.ones((17,17),np.uint8))
    return cv.GaussianBlur(cv.divide(g,np.maximum(bg,1),scale=255),(5,5),1)


def signature(normalized):
    a = tiles(normalized)[:,:,3:-3,3:-3].astype(np.float32)
    a -= a.mean((2,3),keepdims=True)
    return a/np.maximum(np.linalg.norm(a,axis=(2,3),keepdims=True),1)


def distinctive(structure, common):
    """Glyph evidence without the average letter, which every puzzle shares.

    Bold letters are all dark blobs near the cell center, so plain correlation between
    different letters reaches .9. Only the remainder tells one letter from another.
    """
    a = structure-common
    return a/np.maximum(np.linalg.norm(a,axis=(2,3),keepdims=True),1e-3)


def cells_in_view(grid, shape):
    """Cells whose four corners lie inside the camera image."""
    x,y = np.meshgrid(np.arange(grid.cols+1),np.arange(grid.rows+1))
    points = np.column_stack((x.ravel(),y.ravel()))*grid.cell
    p = transform(points,grid.inverse).reshape(grid.rows+1,grid.cols+1,2)
    inside = ((p>=0) & (p<=np.array(shape[1::-1])-1)).all(2)
    return inside[:-1,:-1] & inside[1:,:-1] & inside[:-1,1:] & inside[1:,1:]


def streak(size, vector):
    """Line kernel for motion blur along a displacement in rectified pixels."""
    kernel = np.zeros((2*size+1,2*size+1),np.float32)
    d = vector/max(1e-6,np.linalg.norm(vector))*size
    c = np.array([size,size])
    cv.line(kernel,tuple(map(int,np.rint(c-d))),tuple(map(int,np.rint(c+d))),1.,1)
    return kernel/kernel.sum()


class Reference:
    def __init__(self, patch):
        self.patch = patch
        self.normal = contrast(patch)
        self.structure = signature(self.normal)
        self.saturation = cv.cvtColor(patch,cv.COLOR_BGR2HSV)[:,:,1]

    def identity(self, norm, structure=None):
        """Per-cell agreement of distinctive letter shape with the stored page."""
        mine = self.structure if structure is None else structure
        common = mine.mean((0,1))
        return (distinctive(mine,common)*distinctive(signature(norm),common)).sum((2,3))

    def compare(self, patch, visible=None, motion=None):
        """Return the suppression mask and whether the page content disagrees."""
        norm = contrast(patch)
        found = signature(norm)
        corr = (self.structure*found).sum((2,3))
        if visible is None:
            visible = np.ones(corr.shape,bool)
        normal,structure = self.normal,self.structure
        if visible.any() and motion is not None and np.median(corr[visible])<.88:
            # A moving page is smeared by the exposure. Smear the clean reference the
            # same way instead of mistaking the blur for a hand or another puzzle.
            length = np.linalg.norm(motion)
            for size in sorted({int(np.clip(round(length*f),1,7)) for f in (.15,.3,.5)} if length>1.5 else ()):
                blurred = contrast(cv.filter2D(self.patch,-1,streak(size,motion)))
                smeared = signature(blurred)
                trial = (smeared*found).sum((2,3))
                if np.median(trial[visible])>np.median(corr[visible]):
                    corr,normal,structure = trial,blurred,smeared
        # A local interruption may be a hand. Widespread change invalidates identity.
        # A pose shifted by one letter scores below .44, a page 35% covered above .55.
        known = self.identity(norm,structure)[visible]>SAME
        replaced = visible.mean()<.3 or known.mean()<.45
        sat = cv.cvtColor(patch,cv.COLOR_BGR2HSV)[:,:,1]
        # Auto white balance can shift saturation over the entire sheet.
        # Estimate that common shift from a subsample before testing local changes.
        delta = sat.astype(np.int16)-self.saturation
        offset = int(np.median(delta[::4,::4]))
        chroma = delta-offset
        diff = cv.absdiff(norm,normal)
        mask = np.uint8((diff>90) | ((chroma>37) & (gray(patch)>55)))*255
        mask = cv.morphologyEx(mask,cv.MORPH_OPEN,np.ones((2,2),np.uint8))
        mask = cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((5,5),np.uint8))
        # Suppress the whole cell when its glyph is no longer reliable.
        blocked = (corr<.72) | (tiles(mask).mean((2,3))>42)
        mask = cv.max(mask,cv.resize(np.uint8(blocked)*255,norm.shape[::-1],interpolation=cv.INTER_NEAREST))
        return cv.dilate(mask,np.ones((7,7),np.uint8)),bool(replaced)
