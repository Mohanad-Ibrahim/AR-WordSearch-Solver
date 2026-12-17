"""A solved puzzle, stored apart from its pose, and ways to find it again.

Nothing here reads letters. A remembered page is accepted only when its stored
appearance agrees with the current pixels, so another puzzle is never matched.
"""
from dataclasses import dataclass, replace
import cv2 as cv
import numpy as np
from .geometry import transform, rectangle
from .occlusion import SAME, Reference, aligned, cells_in_view, contrast
from .preprocessing import gray
from .tracker import register, visible_area

# Share of visible cells showing the stored letter. Other puzzles stay near .03 and
# reach .2 at the 95th percentile. An aligned view of the same page is near .9.
FOUND = .55
DIFFERENT = .30


@dataclass
class Puzzle:
    solution: object
    overlay: np.ndarray
    reference: Reference
    anchor: np.ndarray
    keyframe: np.ndarray
    features: tuple = None

    def grid(self, q):
        g = self.solution.grid
        return replace(g,q=np.float32(q))

    def cells(self, frame, q):
        """Letter identity of the visible cells at a proposed pose."""
        grid = self.grid(q)
        visible = cells_in_view(grid,frame.shape)
        if visible.mean()<.4:
            return np.zeros(1)
        return self.reference.identity(contrast(aligned(gray(frame),grid)))[visible]

    def refine(self, frame, q):
        """Register the proposed pose to the stored page, then score it."""
        correction = register(self.anchor,aligned(gray(frame),self.grid(q)))
        if correction is not None:
            rect = rectangle(*self.anchor.shape[::-1])
            q = transform(transform(rect,correction),cv.getPerspectiveTransform(rect,np.float32(q)))
        return float((self.cells(frame,q)>SAME).mean()),q


def outlines(grids, debug, scale):
    """Validated grids first, then plain quadrilaterals, without near duplicates."""
    quads = [g.q for g in grids]
    for q in debug.get("candidates",()):
        full = np.float32((q+.5)/scale-.5)
        if all(np.linalg.norm(full.mean(0)-o.mean(0))>.1*np.sqrt(cv.contourArea(full)) for o in quads):
            quads.append(full)
    return quads[:5]


def by_outline(frame, quads, puzzles):
    """Best (agreement, puzzle, corners) over outlines and the four rotations."""
    best = 0.,None,None
    for puzzle in puzzles:
        poses = [np.roll(q,-k,axis=0) for q in quads for k in range(4)]
        ranked = sorted(poses,key=lambda q:-np.median(puzzle.cells(frame,q)))
        for q in ranked[:2]:
            score,q = puzzle.refine(frame,q)
            if score>best[0]:
                best = score,puzzle,q
        if best[0]>=FOUND:
            break
    return best


ORB = dict(nfeatures=900,scaleFactor=1.25,nlevels=7,fastThreshold=12)


def by_features(g, puzzle):
    """ORB pose for a page whose outline is hidden, broken or outside the image."""
    if puzzle.features is None:
        puzzle.features = cv.ORB_create(**ORB).detectAndCompute(puzzle.keyframe,None)
    points,codes = puzzle.features
    scene,found = cv.ORB_create(**(ORB | dict(nfeatures=1800))).detectAndCompute(g,None)
    if codes is None or found is None:
        return
    pairs = cv.BFMatcher(cv.NORM_HAMMING,crossCheck=True).match(codes,found)
    pairs = sorted((m for m in pairs if m.distance<64),key=lambda m:m.distance)[:400]
    if len(pairs)<15:
        return
    src = np.float32([points[m.queryIdx].pt for m in pairs])
    dst = np.float32([scene[m.trainIdx].pt for m in pairs])
    # PROSAC is RANSAC that samples the best matches first. The pairs are sorted above.
    H,good = cv.findHomography(src,dst,cv.USAC_PROSAC,4.,maxIters=3000,confidence=.995)
    if H is None or good.sum()<14:
        return
    h,w = puzzle.keyframe.shape
    q = transform(rectangle(w,h),H)
    area = cv.contourArea(q)
    if (not cv.isContourConvex(q) or cv.contourArea(q,True)<0 or area<5000
            or visible_area(q,g.shape)<.4*area):
        return
    return q
