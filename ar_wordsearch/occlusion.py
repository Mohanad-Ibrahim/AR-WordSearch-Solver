import cv2 as cv
import numpy as np
from .geometry import rectangle
from .preprocessing import gray

PITCH = 24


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


class Reference:
    def __init__(self, patch):
        self.normal = contrast(patch)
        self.structure = signature(self.normal)
        self.saturation = cv.cvtColor(patch,cv.COLOR_BGR2HSV)[:,:,1]

    def compare(self,patch):
        norm = contrast(patch)
        corr = (self.structure*signature(norm)).sum((2,3))
        # A local interruption may be a hand. Widespread change invalidates identity.
        replaced = (corr<.76).mean() > .43 or np.median(corr)<.75
        sat = cv.cvtColor(patch,cv.COLOR_BGR2HSV)[:,:,1]
        # Auto white balance can shift saturation over the entire sheet.
        # Estimate that common shift from a subsample before testing local changes.
        delta = sat.astype(np.int16)-self.saturation
        offset = int(np.median(delta[::4,::4]))
        chroma = delta-offset
        diff = cv.absdiff(norm,self.normal)
        mask = np.uint8((diff>90) | ((chroma>37) & (gray(patch)>55)))*255
        mask = cv.morphologyEx(mask,cv.MORPH_OPEN,np.ones((2,2),np.uint8))
        mask = cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((5,5),np.uint8))
        # Suppress the whole cell when its glyph is no longer reliable.
        blocked = (corr<.72) | (tiles(mask).mean((2,3))>42)
        mask = cv.max(mask,cv.resize(np.uint8(blocked)*255,norm.shape[::-1],interpolation=cv.INTER_NEAREST))
        return cv.dilate(mask,np.ones((7,7),np.uint8)),bool(replaced)
