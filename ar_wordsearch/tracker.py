import cv2 as cv
import numpy as np
from .geometry import transform, rectangle


def points_in(g,q):
    mask = np.zeros_like(g)
    cv.fillConvexPoly(mask,np.int32(q),255)
    pts = cv.goodFeaturesToTrack(g,180,.018,max(5,np.sqrt(cv.contourArea(q))/16),mask=mask)
    return pts.reshape(-1,2) if pts is not None else np.empty((0,2),np.float32)


class Tracker:
    """Track points between frames but always fit to the original coordinate system."""
    def __init__(self,g,q):
        self.prev = g
        self.base = self.last = q.copy()
        self.points = points_in(g,q)
        self.anchors = self.points.copy()
        self.ratio = self.error = 0.
        self.H = np.eye(3)
        self.rejected = np.empty((0,2))

    def step(self,g):
        if self.prev.shape != g.shape or len(self.points)<12:
            return
        params = dict(winSize=(21,21),maxLevel=3,
                      criteria=(cv.TERM_CRITERIA_COUNT | cv.TERM_CRITERIA_EPS,20,.02))
        nxt,ok,_ = cv.calcOpticalFlowPyrLK(self.prev,g,self.points,None,**params)
        back,valid,_ = cv.calcOpticalFlowPyrLK(g,self.prev,nxt,None,**params)
        nxt = nxt.reshape(-1,2)
        fb = np.linalg.norm(self.points-back.reshape(-1,2),axis=1)
        keep = (ok.ravel() & valid.ravel()).astype(bool) & (fb < 1.4)
        if keep.sum() < max(12,.38*len(keep)):
            return
        src, dst = self.anchors[keep], nxt[keep]
        H, inliers = cv.findHomography(src,dst,cv.RANSAC,2.7)
        if H is None:
            return
        good = inliers.ravel().astype(bool)
        self.ratio = float(good.mean())
        if self.ratio < .64 or good.sum()<12:
            return
        self.rejected = np.vstack((nxt[~keep],dst[~good]))
        src,dst = src[good],dst[good]
        residual = transform(src,H)-dst
        self.error = float(np.sqrt(np.mean(np.sum(residual**2,axis=1))))
        q = transform(self.base,H)
        area = cv.contourArea(q)
        if (self.error>1.8 or not cv.isContourConvex(q) or area < 5000
                or not .66 < area/cv.contourArea(self.last) < 1.48
                or cv.contourArea(cv.convexHull(dst)) < .29*area
                or np.any(q < 0) or np.any(q >= g.shape[::-1])
                or np.linalg.norm(q-self.last,axis=1).max()>.22*np.sqrt(area)):
            return
        self.anchors,self.points,self.prev,self.last,self.H = src,dst,g,q,H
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

    def replenish(self):
        if len(self.points)>=75:
            return
        new = points_in(self.prev,self.last)
        if len(new):
            distances = np.linalg.norm(new[:,None]-self.points,axis=2)
            fresh = new[distances.min(1)>6][:180-len(self.points)]
            if len(fresh):
                self.points = np.vstack((self.points,fresh))
                self.anchors = np.vstack((self.anchors,transform(fresh,np.linalg.inv(self.H))))
