import cv2 as cv
import numpy as np
from .geometry import transform, rectangle

COARSE = 4
REACH = 56
DISTANCE = np.float32(np.hypot(*np.mgrid[-REACH:REACH+1,-REACH:REACH+1])/REACH)


# Academic reference:
# Lab 6, CV_Lab6_Feature_Detection_and_Matching.ipynb
#   section 1, cell 8: corners are good features
# Lab 6, CV_Lab6_Feature_Detection_and_Matching.ipynb
#   section 2, cell 14: gradient matrix and corner score
# Outside the labs: goodFeaturesToTrack (Shi and Tomasi, 1994), a variant of the Harris score.
# Assignment: T4 page 5, points for optical flow
# Purpose: choose points that can be followed in both directions.
def points_in(g,q,limit=180):
    """Corners inside a quadrilateral. Only its bounding box is searched."""
    x,y,w,h = cv.boundingRect(np.float32(q))
    x1,y1,x2,y2 = max(0,x),max(0,y),min(g.shape[1],x+w+1),min(g.shape[0],y+h+1)
    if x2-x1<8 or y2-y1<8:
        return np.empty((0,2),np.float32)
    part = g[y1:y2,x1:x2]
    mask = np.zeros_like(part)
    cv.fillConvexPoly(mask,np.int32(q)-np.int32([x1,y1]),255)
    pts = cv.goodFeaturesToTrack(part,limit,.018,max(5,np.sqrt(cv.contourArea(np.float32(q)))/16),mask=mask)
    return pts.reshape(-1,2)+np.float32([x1,y1]) if pts is not None else np.empty((0,2),np.float32)


# Academic reference:
# Lab 4, CV_Lab4_Skeleton_and_Frequency_Filters.ipynb
#   section 2.2 and 2.3, cells 17/23: low-pass and high-pass filtering
# Lab 6, CV_Lab6_Feature_Detection_and_Matching.ipynb
#   section 3, cell 28: difference of Gaussians inside SIFT
# Assignment: T4 page 5, tracking under fast movement
# Purpose: a band-pass image: no fine strokes, no large flat shapes, only the layout of letters.
def shrink(g):
    """Reduced frame without fine strokes and without large flat shapes.

    Strokes stop matching after a small change of scale. A hand is a large blob that
    would dominate the correlation. The difference of two Gaussians removes both and
    keeps the layout of the letters.
    """
    small = cv.resize(g,None,fx=1/COARSE,fy=1/COARSE,interpolation=cv.INTER_AREA).astype(np.float32)
    return cv.GaussianBlur(small,(0,0),3)-cv.GaussianBlur(small,(0,0),9)


# Academic reference:
# Lab 6, CV_Lab6_Feature_Detection_and_Matching.ipynb
#   section 6, cells 71/72: matchTemplate, TM_CCOEFF_NORMED, minMaxLoc
# Assignment: T4 page 5, tracking under fast movement
# Purpose: a first guess of the page movement, which optical flow then refines.
def coarse_shifts(before,after,q):
    """Likely whole-page displacements between two reduced frames and the best score.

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
        return [still],0.
    room = cv.copyMakeBorder(after,REACH,REACH,REACH,REACH,cv.BORDER_REPLICATE)
    window = room[y1:y2+2*REACH,x1:x2+2*REACH]
    # Among similar peaks prefer the shorter movement.
    score = cv.matchTemplate(window,patch,cv.TM_CCOEFF_NORMED)-.2*DISTANCE
    shifts,top = [],None
    for _ in range(3):
        _,value,_,peak = cv.minMaxLoc(score)
        top = value if top is None else top
        shifts.append(np.float32((np.array(peak)-REACH)*COARSE))
        cv.circle(score,peak,5,-1.,-1)
    return shifts[:1]+[still]+shifts[1:],float(top)


def visible_area(q,shape):
    h,w = shape
    return cv.intersectConvexConvex(np.float32(q),np.float32([[0,0],[w,0],[w,h],[0,h]]))[0]


LK = dict(winSize=(21,21),criteria=(cv.TERM_CRITERIA_COUNT | cv.TERM_CRITERIA_EPS,14,.03))


# Academic reference:
# Lab 6, CV_Lab6_Feature_Detection_and_Matching.ipynb
#   section 7, cells 85/86: findHomography with RANSAC
# Outside the labs: Lucas-Kanade optical flow, named by the assignment.
# Assignment: T4 page 5, Lucas-Kanade with findHomography and RANSAC
# Purpose: align the stored page with the current one, so small errors cannot add up over time.
def register(reference,current,old=None,reach=10):
    """Homography from a stored rectified page to a roughly aligned view of it.

    The reach of 10 pixels stays below half a cell of 24, so it cannot change the letter.
    """
    if old is None:
        old = points_in(reference,rectangle(*reference.shape[::-1]))
    if len(old)<16:
        return
    new,ok,_ = cv.calcOpticalFlowPyrLK(reference,current,old,None,maxLevel=2,**LK)
    back,valid,_ = cv.calcOpticalFlowPyrLK(current,reference,new,None,maxLevel=2,**LK)
    keep = (ok.ravel() & valid.ravel()).astype(bool)
    keep &= np.linalg.norm(old-back,axis=1)<1
    keep &= np.linalg.norm(old-new,axis=1)<reach
    if keep.sum()<12:
        return
    H,good = cv.findHomography(old[keep],new[keep],cv.RANSAC,1.5)
    if H is None or good.sum()<12 or good.mean()<.5:
        return
    # Few points in one corner would bend the rest of the page.
    if cv.contourArea(cv.convexHull(old[keep][good.ravel()>0]))<.25*reference.size:
        return
    return H


# Academic reference:
# Lab 6, CV_Lab6_Feature_Detection_and_Matching.ipynb
#   section 7, cells 85/86: findHomography with RANSAC, inliers and outliers
# Lab 5, CV_Lab5_Interpolation_Pyramids_Contours_and_Hough.ipynb
#   section 3, cell 19: image pyramids
# Outside the labs: pyramidal Lucas-Kanade (Lucas and Kanade, 1981; Bouguet, 2000), named by the
#   assignment. Forward-backward check (Kalal et al., 2010).
# Assignment: T4 page 5, Lucas-Kanade with findHomography and RANSAC, reprojection error
# Purpose: follow the page without detecting or reading it again.
class Tracker:
    """Fit the current frame to fixed page coordinates.

    While a puzzle is being read, the page is the first frame. Once it is known, the
    points come from the stored page, so they never age and never need a new search.
    """
    def __init__(self,g,q,pattern=None,size=None):
        self.ratio = self.error = self.score = 0.
        self.reason = ""
        self.shifts = []
        self.rejected = np.empty((0,2),np.float32)
        self.pattern = pattern
        self.base = np.float32(q).copy() if pattern is None else rectangle(*size)
        self.prev,self.small = g,shrink(g)
        self.place(q)
        if pattern is None:
            self.anchors = self.points = points_in(g,q)

    def place(self,q,blocked=None):
        """Set the pose and lay the stored points out again, except under an object."""
        self.last = np.float32(q).copy()
        self.H = cv.getPerspectiveTransform(self.base,self.last)
        if self.pattern is None:
            return
        pts = transform(self.pattern,self.H)
        h,w = self.prev.shape
        keep = ((pts>4) & (pts<[w-5,h-5])).all(1)
        if blocked is not None:
            x,y = np.int32(self.pattern).T
            free = keep & (blocked[y,x]==0)
            keep = free if free.sum()>=30 else keep
        self.anchors,self.points = self.pattern[keep],pts[keep]

    def advance(self,g,q,blocked=None):
        """Accept a pose found by other means."""
        self.prev,self.small = g,shrink(g)
        self.place(q,blocked)

    def fail(self,reason):
        self.reason = reason

    def step(self,g):
        """Return the new corners, or None with the cause in self.reason."""
        self.reason,self.shifts = "",[]
        if self.prev.shape != g.shape:
            return self.fail("frame size changed")
        if len(self.points)<12:
            return self.fail(f"only {len(self.points)} points")
        small = shrink(g)
        self.shifts,self.score = coarse_shifts(self.small,small,self.last)
        best = self.flow(g,self.shifts[0])
        if best[3].sum()<.5*len(self.points):
            # Compare the other starts on a sample, then run only the best one in full.
            pick = np.linspace(0,len(self.points)-1,min(40,len(self.points))).astype(int)
            trials = [(self.flow(g,s,pick)[3].sum()/len(pick),i) for i,s in enumerate(self.shifts[1:],1)]
            share,i = max(trials,default=(0,0))
            if share>best[3].sum()/len(self.points):
                other = self.flow(g,self.shifts[i])
                best = other if other[3].sum()>best[3].sum() else best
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

    def flow(self,g,shift,pick=slice(None)):
        """LK from a shifted start, the round-trip check, then one plane for all points."""
        anchors,points = self.anchors[pick],self.points[pick]
        params = dict(maxLevel=3,flags=cv.OPTFLOW_USE_INITIAL_FLOW,**LK)
        nxt,ok,_ = cv.calcOpticalFlowPyrLK(self.prev,g,points,points+shift,**params)
        # Forward-backward check: a point that does not return to its start was lost.
        back,valid,_ = cv.calcOpticalFlowPyrLK(g,self.prev,nxt,nxt-shift,**params)
        nxt = nxt.reshape(-1,2)
        fb = np.linalg.norm(points-back.reshape(-1,2),axis=1)
        keep = (ok.ravel() & valid.ravel()).astype(bool) & (fb < 1.4)
        H,inliers = None,None
        if keep.sum() >= 12:
            H, inliers = cv.findHomography(anchors[keep],nxt[keep],cv.RANSAC,2.7)
        good = np.zeros(keep.sum(),bool) if H is None else inliers.ravel().astype(bool)
        return nxt,keep,H,good
