import cv2 as cv
import numpy as np
from .geometry import transform, rectangle

COARSE = 4
REACH = 56


def points_in(g,q,blocked=None):
    mask = np.zeros_like(g)
    cv.fillConvexPoly(mask,np.int32(q),255)
    if blocked is not None:
        mask[blocked>0] = 0
    pts = cv.goodFeaturesToTrack(g,180,.018,max(5,np.sqrt(cv.contourArea(q))/16),mask=mask)
    return pts.reshape(-1,2) if pts is not None else np.empty((0,2),np.float32)


def shrink(g):
    return cv.resize(g,None,fx=1/COARSE,fy=1/COARSE,interpolation=cv.INTER_AREA)


def coarse_shift(before,after,q):
    """Whole-page displacement between two reduced frames.

    Letters repeat with the cell pitch, so a small flow window fits the neighbouring
    letter once the page jumps by half a cell. The arrangement of all letters together
    occurs once, which makes one correlation over the complete grid unambiguous.
    """
    size = before.shape[::-1]
    x1,y1 = np.clip(np.floor(q.min(0)/COARSE).astype(int),0,size)
    x2,y2 = np.clip(np.ceil(q.max(0)/COARSE).astype(int),0,size)
    patch = before[y1:y2,x1:x2]
    if min(patch.shape)<16 or patch.std()<2:
        return np.zeros(2,np.float32)
    room = cv.copyMakeBorder(after,REACH,REACH,REACH,REACH,cv.BORDER_REPLICATE)
    window = room[y1:y2+2*REACH,x1:x2+2*REACH]
    peak = cv.minMaxLoc(cv.matchTemplate(window,patch,cv.TM_CCOEFF_NORMED))[3]
    return np.float32((np.array(peak)-REACH)*COARSE)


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
        self.shift = np.zeros(2,np.float32)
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
        self.shift = coarse_shift(self.small,small,self.last)
        params = dict(winSize=(21,21),maxLevel=3,flags=cv.OPTFLOW_USE_INITIAL_FLOW,
                      criteria=(cv.TERM_CRITERIA_COUNT | cv.TERM_CRITERIA_EPS,20,.02))
        nxt,ok,_ = cv.calcOpticalFlowPyrLK(self.prev,g,self.points,self.points+self.shift,**params)
        back,valid,_ = cv.calcOpticalFlowPyrLK(g,self.prev,nxt,nxt-self.shift,**params)
        nxt = nxt.reshape(-1,2)
        fb = np.linalg.norm(self.points-back.reshape(-1,2),axis=1)
        keep = (ok.ravel() & valid.ravel()).astype(bool) & (fb < 1.4)
        if keep.sum() < 12:
            return self.fail(f"{keep.sum()} of {len(keep)} points survived the round trip")
        src, dst = self.anchors[keep], nxt[keep]
        H, inliers = cv.findHomography(src,dst,cv.RANSAC,2.7)
        if H is None:
            return self.fail("no homography for the points")
        good = inliers.ravel().astype(bool)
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
