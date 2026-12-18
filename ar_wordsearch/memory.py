"""A solved puzzle, stored apart from its pose, and ways to find it again.

Nothing here reads letters. A remembered page is accepted only when its stored
appearance agrees with the current pixels, so another puzzle is never matched.
"""
from dataclasses import dataclass, replace
import cv2 as cv
import numpy as np
from .geometry import transform, rectangle
from .occlusion import SURE, Reference, View, aligned, cells_in_view, contrast
from .preprocessing import gray
from .tracker import points_in, register, visible_area


# Academic reference:
# Not in the supplied labs.
# Outside the labs: engineering structure.
# Assignment: T4 page 5, do not detect, read or search again in every frame
# Purpose: keep the solution of a page and what is needed to find the page again.
@dataclass
class Puzzle:
    solution: object
    overlay: np.ndarray
    reference: Reference
    anchor: np.ndarray            # gray rectified page for registration
    pattern: np.ndarray           # trackable points on it
    keyframe: np.ndarray          # larger rectified page for ORB
    quality: float = 0.
    features: tuple = None

    @classmethod
    def learn(cls, solution, overlay, patch, keyframe):
        anchor = gray(patch)
        p = cls(solution,overlay,Reference(patch),anchor,
                points_in(anchor,rectangle(*anchor.shape[::-1]),limit=130),keyframe,clearness(patch))
        p.features = cv.ORB_create(**ORB).detectAndCompute(keyframe,None)
        return p

    def grid(self, q):
        g = self.solution.grid
        return replace(g,q=np.float32(q))

    def view(self, frame, q, motion=None) -> View:
        grid = self.grid(q)
        return self.reference.view(aligned(frame,grid),cells_in_view(grid,frame.shape),motion)

    def refine(self, frame, q):
        """Pose corrected by registering the stored page to the current pixels."""
        q = np.float32(q)
        patch = gray(aligned(frame,self.grid(q)))
        correction = register(self.anchor,patch,self.pattern)
        if correction is None:
            return q
        rect = rectangle(*self.anchor.shape[::-1])
        better = transform(transform(rect,correction),cv.getPerspectiveTransform(rect,q))
        return better if cv.isContourConvex(better) else q

    def inspect(self, frame, q, motion=None):
        """Refined pose and its view. Falls back to the given pose if that fits better."""
        better = self.refine(frame,q)
        view = self.view(frame,better,motion)
        if view.verdict!="same" and not np.array_equal(better,q):
            plain = self.view(frame,q,motion)
            if plain.agreement>view.agreement:
                return np.float32(q),plain
        return better,view


# Academic reference:
# Lab 2, CV_Lab2_3_Filtering_and_Morphological_Operations.ipynb
#   section 4.1, cells 25/26: Sobel gradient magnitude
# Assignment: T4 page 5, do not use blurred frames
# Purpose: mean edge strength as a measure of sharpness.
def clearness(patch):
    """Mean edge strength of the normalized page. Blur and low resolution reduce it."""
    normal = contrast(patch).astype(np.float32)
    return float(np.hypot(cv.Sobel(normal,cv.CV_32F,1,0),cv.Sobel(normal,cv.CV_32F,0,1)).mean())


def outlines(grids, debug, scale):
    """Validated grids first, then plain quadrilaterals, without near duplicates."""
    quads = [g.q for g in grids]
    for q in debug.get("candidates",()):
        full = np.float32((q+.5)/scale-.5)
        if all(np.linalg.norm(full.mean(0)-o.mean(0))>.1*np.sqrt(cv.contourArea(full)) for o in quads):
            quads.append(full)
    return quads[:4]


def glances(frame, q, puzzle):
    """Quick agreement of one outline with a stored page in all four rotations."""
    out = []
    g = puzzle.solution.grid
    for k in range(4):
        pose = np.roll(q,-k,axis=0)
        if k and g.rows==g.cols:
            # Rolling the corners turns the rectified square, no new warp is needed.
            norm,seen = np.rot90(first[0],k),np.rot90(first[1],k)
        else:
            grid = puzzle.grid(pose)
            norm,seen = contrast(aligned(frame,grid)),cells_in_view(grid,frame.shape)
        if not k:
            first = norm,seen
        out.append((*puzzle.reference.glance(np.ascontiguousarray(norm),seen),pose))
    return sorted(out,key=lambda item:-item[0])


def by_outline(frame, quads, puzzles):
    """(puzzle, corners, view) of the first outline that shows a stored page."""
    for puzzle in puzzles:
        ranked = sorted((item for q in quads for item in glances(frame,q,puzzle)),key=lambda item:-item[0])
        for score,_,_,q in ranked[:2]:
            q,view = puzzle.inspect(frame,q)
            if view.verdict=="same":
                return puzzle,q,view


CLEAR,WEAK = 8,1


# Academic reference:
# Lab 6, CV_Lab6_Feature_Detection_and_Matching.ipynb
#   section 6, cell 71: a best match always exists, so a score limit is needed
# Assignment: T4 page 5, detect that another page replaced this one
# Purpose: collect proof that the letters belong to no stored page before starting over.
def contradicts(frame, q, puzzles):
    """Weight of the evidence that the outline shows a puzzle that is not stored.

    CLEAR: legible letters that agree with no stored page. WEAK: a sharp, fully legible
    page that falls short of the agreement of the same page. Another puzzle can share a
    third of its letters by chance, so this needs several sightings. 0: no evidence.
    """
    weight = CLEAR
    for puzzle in puzzles:
        score,legible,sharp,_ = glances(frame,q,puzzle)[0]
        if score>=SURE or legible<.6:
            return 0
        if score>=.2:
            if sharp<.8 or legible<.9:
                return 0
            weight = WEAK
    return weight


ORB = dict(nfeatures=900,scaleFactor=1.25,nlevels=7,fastThreshold=12)


# Academic reference:
# Lab 6, CV_Lab6_Feature_Detection_and_Matching.ipynb
#   section 4, cells 42/43: ORB_create
# Lab 6, CV_Lab6_Feature_Detection_and_Matching.ipynb
#   section 7, cells 85/86: BFMatcher, NORM_HAMMING, findHomography
# Outside the labs: cross-check instead of the ratio test of the lab, because letters repeat, and
#   USAC_PROSAC (Chum and Matas, 2005), a RANSAC that tries the best matches first.
# Assignment: T4 page 5, ORB features
# Purpose: find a stored page when its outline is hidden or leaves the image.
def by_features(g, puzzle):
    """ORB pose for a page whose outline is hidden, broken or outside the image."""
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
