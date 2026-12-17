import cv2 as cv
import numpy as np
from .geometry import transform, rectangle

COARSE = 4
REACH = 56
DISTANCE = np.float32(np.hypot(*np.mgrid[-REACH:REACH+1,-REACH:REACH+1])/REACH)


def points_in(g,q,blocked=None):
    mask = np.zeros_like(g)
    cv.fillConvexPoly(mask,np.int32(q),255)
    if blocked is not None:
        mask[blocked>0] = 0
    pts = cv.goodFeaturesToTrack(g,180,.018,max(5,np.sqrt(cv.contourArea(q))/16),mask=mask)
    return pts.reshape(-1,2) if pts is not None else np.empty((0,2),np.float32)


def shrink(g):
    """Reduced frame without fine strokes and without large flat shapes.

    Strokes stop matching after a small change of scale. A hand is a large blob that
    would dominate the correlation. The difference of two Gaussians removes both and
    keeps the layout of the letters.
    """
    small = cv.resize(g,None,fx=1/COARSE,fy=1/COARSE,interpolation=cv.INTER_AREA).astype(np.float32)
    return cv.GaussianBlur(small,(0,0),3)-cv.GaussianBlur(small,(0,0),9)


def coarse_shifts(before,after,q):
    """Likely whole-page displacements between two reduced frames, best first.

    Letters repeat with the cell pitch, so a small flow window fits the neighbouring
    letter once the page jumps by half a cell. The arrangement of all letters together
    occurs once, so the complete grid gives one clear peak under plain movement. Zoom
    and rotation weaken it. The next peaks and "no movement" follow as alternatives.
    """
    still = np.zeros(2,np.float32)
    size = before.shape[::-1]
    x1,y1 = np.clip(np.floor(q.min(0)/COARSE).astype(int),0,size)
    x2,y2 = np.clip(np.ceil(q.max(0)/COARSE).astype(int),0,size)
    patch = before[y1:y2,x1:x2]
    if min(patch.shape)<16 or patch.std()<1:
        return [still]
    room = cv.copyMakeBorder(after,REACH,REACH,REACH,REACH,cv.BORDER_REPLICATE)
    window = room[y1:y2+2*REACH,x1:x2+2*REACH]
    # Among similar peaks prefer the shorter movement.
    score = cv.matchTemplate(window,patch,cv.TM_CCOEFF_NORMED)-.2*DISTANCE
    shifts = []
    for _ in range(3):
        peak = cv.minMaxLoc(score)[3]
        shifts.append(np.float32((np.array(peak)-REACH)*COARSE))
        cv.circle(score,peak,5,-1.,-1)
    return shifts[:1]+[still]+shifts[1:]


def visible_area(q,shape):
    h,w = shape
    return cv.intersectConvexConvex(np.float32(q),np.float32([[0,0],[w,0],[w,h],[0,h]]))[0]


def register(reference,current,reach=10):
    """Homography from a stored rectified page to a roughly aligned view of it."""
    old = points_in(reference,rectangle(*reference.shape[::-1]))
    if len(old)<16:
        return
    kwargs = dict(winSize=(21,21),maxLevel=2)
    new,ok,_ = cv.calcOpticalFlowPyrLK(reference,current,old,None,**kwargs)
    back,valid,_ = cv.calcOpticalFlowPyrLK(current,reference,new,None,**kwargs)
    new = new.reshape(-1,2)
    keep = (ok.ravel() & valid.ravel()).astype(bool)
    keep &= np.linalg.norm(old-back.reshape(-1,2),axis=1)<1
    keep &= np.linalg.norm(old-new,axis=1)<reach
    if keep.sum()<12:
        return
    H,good = cv.findHomography(old[keep],new[keep],cv.RANSAC,1.5)
    if H is not None and good.sum()>=12 and good.mean()>=.5:
        return H


class Tracker:
    """Track points between frames but always fit to the original coordinate system."""
    def __init__(self,g,q):
        self.prev = g
        self.small = shrink(g)
        self.base = self.last = np.float32(q).copy()
        self.points = points_in(g,q)
        self.anchors = self.points.copy()
        self.ratio = self.error = 0.
        self.H = np.eye(3)
        self.reason = ""
        self.rejected = np.empty((0,2))

    def fail(self,reason):
        self.reason = reason

    def step(self,g):
        """Return the new corners, or None with the cause in self.reason."""
        self.reason = ""
        if self.prev.shape != g.shape:
            return self.fail("frame size changed")
        if len(self.points)<12:
            return self.fail(f"only {len(self.points)} points")
        small = shrink(g)
        best = None
        for shift in coarse_shifts(self.small,small,self.last):
            trial = self.flow(g,shift)
            if best is None or trial[3].sum()>best[3].sum():
                best = trial
            if best[3].sum()>=.5*len(self.points):
                break
        nxt,keep,H,good = best
        if keep.sum() < 12:
            return self.fail(f"{keep.sum()} of {len(keep)} points survived the round trip")
        if H is None:
            return self.fail("no homography for the points")
        src, dst = self.anchors[keep], nxt[keep]
        self.ratio = float(good.mean())
        if self.ratio < .5 or good.sum()<12:
            return self.fail(f"points disagree, {self.ratio:.0%} inliers of {len(good)}")
        self.rejected = np.vstack((nxt[~keep],dst[~good]))
        src,dst = src[good],dst[good]
        residual = transform(src,H)-dst
        self.error = float(np.sqrt(np.mean(np.sum(residual**2,axis=1))))
        q = transform(self.base,H)
        area = cv.contourArea(q)
        seen = visible_area(q,g.shape) if cv.isContourConvex(q) else 0
        # A corner may leave the image. The rest of the plane still fixes its position.
        for wrong,reason in (
                (self.error>1.8,f"residual {self.error:.1f} px"),
                (not seen,"folded outline"),
                (area<5000,"page too small"),
                (not .6 < area/cv.contourArea(self.last) < 1.67,"sudden size change"),
                (seen<.35*area,"page leaves the image"),
                (cv.contourArea(cv.convexHull(dst))<.25*seen,"points cover too little of the page")):
            if wrong:
                return self.fail(reason)
        self.anchors,self.points,self.prev,self.small,self.last,self.H = src,dst,g,small,q,H
        return q

    def flow(self,g,shift):
        """LK from a shifted start, the round-trip check, then one plane for all points."""
        params = dict(winSize=(21,21),maxLevel=3,flags=cv.OPTFLOW_USE_INITIAL_FLOW,
                      criteria=(cv.TERM_CRITERIA_COUNT | cv.TERM_CRITERIA_EPS,20,.02))
        nxt,ok,_ = cv.calcOpticalFlowPyrLK(self.prev,g,self.points,self.points+shift,**params)
        back,valid,_ = cv.calcOpticalFlowPyrLK(g,self.prev,nxt,nxt-shift,**params)
        nxt = nxt.reshape(-1,2)
        fb = np.linalg.norm(self.points-back.reshape(-1,2),axis=1)
        keep = (ok.ravel() & valid.ravel()).astype(bool) & (fb < 1.4)
        H,inliers = None,None
        if keep.sum() >= 12:
            H, inliers = cv.findHomography(self.anchors[keep],nxt[keep],cv.RANSAC,2.7)
        good = np.zeros(keep.sum(),bool) if H is None else inliers.ravel().astype(bool)
        return nxt,keep,H,good

    def reanchor(self, reference, current, q):
        """Correct accumulated LK drift in the already rectified, small view."""
        rect = rectangle(*reference.shape[::-1])
        old = points_in(reference,rect)
        if len(old)<16:
            return
        kwargs = dict(winSize=(13,13),maxLevel=1)
        new,ok,_ = cv.calcOpticalFlowPyrLK(reference,current,old,None,**kwargs)
        back,valid,_ = cv.calcOpticalFlowPyrLK(current,reference,new,None,**kwargs)
        new = new.reshape(-1,2)
        keep = (ok.ravel() & valid.ravel()).astype(bool)
        keep &= np.linalg.norm(old-back.reshape(-1,2),axis=1)<.7
        keep &= np.linalg.norm(old-new,axis=1)<4
        if keep.sum()<len(old)*.60:
            return
        old,new = old[keep],new[keep]
        correction,mask = cv.findHomography(old,new,cv.RANSAC,1.3)
        if correction is None or mask.mean()<.78:
            return
        good = mask.ravel().astype(bool)
        if cv.contourArea(cv.convexHull(old[good]))<.38*reference.size:
            return
        target = transform(rect,correction)
        if np.max(np.linalg.norm(target-rect,axis=1))>4:
            return
        camera = cv.getPerspectiveTransform(rect,q)
        self.last = transform(target,camera)
        self.points = transform(new[good],camera)
        self.anchors = transform(old[good],cv.getPerspectiveTransform(rect,self.base))
        self.H = cv.getPerspectiveTransform(self.base,self.last)
        return self.last

    def replenish(self,blocked=None):
        """Refill thinned regions. The blocked image mask keeps points off a hand."""
        if len(self.points)>=90:
            return
        new = points_in(self.prev,self.last,blocked)
        if len(new):
            distances = np.linalg.norm(new[:,None]-self.points,axis=2)
            fresh = new[distances.min(1)>6][:180-len(self.points)]
            if len(fresh):
                self.points = np.vstack((self.points,fresh))
                self.anchors = np.vstack((self.anchors,transform(fresh,np.linalg.inv(self.H))))
