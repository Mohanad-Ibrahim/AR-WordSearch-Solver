import cv2 as cv
import numpy as np
from .geometry import Grid, Config, order, rectangle
from .preprocessing import gray, ink, smooth, strip_lines


# Academic reference:
# Not in the supplied labs.
# Outside the labs: projection profile, named by the assignment.
# Assignment: T2 page 4, rows and columns from the projection profile
# Purpose: score 8 to 16 equal cells. Ink should peak at cell centres and vanish between them,
#   so the profile is compared with a cosine of each possible period.
def period(profile):
    """Reward foreground near cell centers, penalize ink on cell boundaries."""
    p = cv.GaussianBlur(profile.astype(np.float32)[None], (13,1), 2)[0]
    x = (np.arange(len(p)) + .5)/len(p)
    counts = np.arange(8,17)
    cosines = -np.cos(2*np.pi*counts[:,None]*x)
    scores = cosines @ p / max(1, p.sum())
    best = scores.argmax()
    return int(counts[best]), float(scores[best]), p


# Academic reference:
# Not in the supplied labs.
# Outside the labs: connected components, named by the assignment (T3 page 4).
# Assignment: T2 page 4, choose the candidate with regular rows and columns, and "Rejection"
# Purpose: accept a quadrilateral only if letters fill the centres of a regular grid.
def lattice(patch):
    mask = strip_lines(ink(patch))
    margin = max(2, len(mask)//55)
    mask[:margin] = mask[-margin:] = 0
    mask[:, :margin] = mask[:, -margin:] = 0
    r, a, py = period(mask.sum(1))
    c, b, px = period(mask.sum(0))
    if min(a,b) < .20:
        return
    _, _, stats, centers = cv.connectedComponentsWithStats(mask)
    w, h = mask.shape[1]/c, mask.shape[0]/r
    sizes = stats[1:,2:4]/[w,h]
    valid = (sizes.max(1) > .21) & (sizes.max(1) < .91) & (stats[1:,4] > .009*w*h)
    pos = centers[1:][valid] / [w,h]
    aligned = np.abs(pos % 1 - .5).max(1) < .23
    occupied = len(np.unique(pos[aligned].astype(int),axis=0))/(r*c)
    if occupied < .74 or np.std(sizes[valid],axis=0).max() < .015:
        return
    return r, c, (py, px), occupied + (a+b)/2


# Academic reference:
# Lab 6, CV_Lab6_Feature_Detection_and_Matching.ipynb
#   section 2, cell 14: a corner has strong gradients in two directions
# Outside the labs: cornerSubPix (Foerstner and Guelch, 1987).
# Assignment: T2 page 4, corners at sub-pixel accuracy
# Purpose: move each corner to the point where the nearby gradients meet.
def refine(g, q, scale):
    radius = max(3, round(4/scale))
    if np.any(q < radius+1) or np.any(q >= np.array(g.shape[::-1])-radius-1):
        return q
    out = q.copy()
    cv.cornerSubPix(g, out, (radius,radius), (-1,-1),
                    (cv.TERM_CRITERIA_EPS | cv.TERM_CRITERIA_COUNT, 25, .02))
    return out if np.max(np.abs(q-out)) <= radius else q


# Academic reference:
# Lab 5, CV_Lab5_Interpolation_Pyramids_Contours_and_Hough.ipynb
#   section 4, cell 25: the grid frame as an outline of straight sides
# Outside the labs: robust line fitting, fitLine with the Huber distance (Huber, 1964).
# Assignment: T2 page 4, corners at sub-pixel accuracy
# Purpose: a fitted line uses 64 samples per side, so one hidden or damaged corner does not matter.
def snap(g, q, cell):
    """Corners from straight lines fitted to the printed frame, or None.

    Each side is sampled across its width. The darkest point of every sample votes for a
    line, so a caption letter or a finger tip only removes a few votes.
    """
    q = np.float32(q)
    centre = q.mean(0)
    reach = max(3.,.16*cell)
    offsets = np.arange(-reach,reach+.01,.5,np.float32)
    lines = []
    for a,b in zip(q,np.roll(q,-1,axis=0)):
        along = (b-a)/max(1e-6,np.linalg.norm(b-a))
        normal = np.float32([-along[1],along[0]])
        base = a+np.linspace(.05,.95,64,dtype=np.float32)[:,None]*(b-a)
        p = base[:,None]+offsets[None,:,None]*normal
        profile = cv.remap(g,p[...,0],p[...,1],cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
        profile = cv.GaussianBlur(profile,(5,1),0).astype(np.float32)
        low = profile.argmin(1)
        dark = np.median(profile,axis=1)-profile.min(1)>25
        votes = dark & (low>0) & (low<len(offsets)-1)
        if votes.sum()<32:
            return
        points = base[votes]+offsets[low[votes],None]*normal
        for _ in range(3):
            vx,vy,x0,y0 = cv.fitLine(points,cv.DIST_HUBER,0,.01,.01).ravel()
            gap = np.abs((points-[x0,y0])@[-vy,vx])
            if (gap<1.5).sum()<32:
                return
            points = points[gap<max(1.5,2*np.median(gap))]
        lines.append((np.array([vx,vy]),np.array([x0,y0])))
    corners = []
    for (d1,p1),(d2,p2) in zip(np.roll(np.array(lines),1,axis=0),lines):
        t = np.linalg.solve(np.column_stack((d1,-d2)),p2-p1)
        corners.append(p1+t[0]*d1)
    corners = np.float32(corners)
    if np.linalg.norm(corners-q,axis=1).max()>.3*cell or not cv.isContourConvex(corners):
        return
    return corners


# Academic reference:
# Not in the supplied labs.
# Outside the labs: own check built from connected components (T3 page 4).
# Assignment: T2 page 4, square cells around the letters
# Purpose: reject corners that the letters themselves contradict, before anything is read.
def centred(g,q,rows,cols):
    """Share of letters in the middle of their cells, at the worst of the four corners.

    One displaced corner shifts only the letters around it, so the whole page still looks
    regular while those cells contain the frame line.
    """
    s = 32
    w,h = s*cols,s*rows
    H = cv.getPerspectiveTransform(np.float32(q),rectangle(w,h))
    mask = strip_lines(ink(cv.warpPerspective(g,H,(w,h))))
    _,_,stats,centers = cv.connectedComponentsWithStats(mask)
    size = stats[1:,2:4].max(1)/s
    pos = centers[1:][(size>.25) & (size<.95)]/s
    middle = np.abs(pos%1-.5).max(1)<.25
    share = [1.]
    for side in (pos[:,0]<cols/3,pos[:,0]>cols*2/3):
        for end in (pos[:,1]<rows/3,pos[:,1]>rows*2/3):
            # A covered corner holds too few letters to say anything.
            if (side & end).sum()>2:
                share.append(float(middle[side & end].mean()))
    return min(share)


# Academic reference:
# Lecture 1, lecture1_computer_vision.ipynb
#   section 3.1, cells 17/18: resize with INTER_AREA
# Lab 7, CV_Lab7_Segmentation_Background_Subtraction_and_Motion.ipynb
#   section 1.1, cells 3/4: adaptiveThreshold
# Lab 5, CV_Lab5_Interpolation_Pyramids_Contours_and_Hough.ipynb
#   section 4, cells 25/26: findContours
# Lab 7, CV_Lab7_Segmentation_Background_Subtraction_and_Motion.ipynb
#   section 3, cell 25: contourArea
# Outside the labs: convexHull and approxPolyDP (Douglas and Peucker, 1973), the usual way to obtain
#   the convex quadrilaterals that the assignment asks for.
# Assignment: T1 page 3 (detect on a reduced copy), T2 page 4 (convex quadrilaterals, not the largest)
# Purpose: find the printed frame and return only outlines that contain a regular letter grid.
def detect(frame, cfg=Config(), debug=None) -> list[Grid]:
    g = gray(frame)
    scale = min(1.,cfg.detection_width/max(g.shape))
    small = cv.resize(g,None,fx=scale,fy=scale,interpolation=cv.INTER_AREA)
    filtered = smooth(small,cfg.smoothing)
    mask = ink(filtered, "mean")
    contours = cv.findContours(mask,cv.RETR_LIST,cv.CHAIN_APPROX_SIMPLE)[0]
    candidates = []
    for contour in contours:
        # Text printed over the frame cuts notches into it. The hull closes them.
        contour = cv.convexHull(contour)
        area = cv.contourArea(contour)
        if area < max(3600,small.size*.012):
            continue
        approx = cv.approxPolyDP(contour,.018*cv.arcLength(contour,True),True)
        if len(approx)!=4 or not cv.isContourConvex(approx):
            continue
        q = order(approx)
        sides = np.linalg.norm(q-np.roll(q,1,axis=0),axis=1)
        if min(sides) > .26*max(sides) and area > .28*max(sides)**2:
            candidates.append((area,q))
    if debug is not None:
        debug.update(small=small, mask=mask, candidates=[q for _,q in candidates])
    grids = []
    for _, q in sorted(candidates,key=lambda pair:-pair[0]):
        full = refine(g,(q+.5)/scale-.5,scale)
        if any(np.linalg.norm(grid.q.mean(0)-full.mean(0)) < .1*np.sqrt(cv.contourArea(full))
               for grid in grids):
            continue
        if not cv.isContourConvex(full):
            continue
        H = cv.getPerspectiveTransform(full,rectangle(512,512))
        patch = cv.warpPerspective(g,H,(512,512))
        evidence = lattice(patch)
        if evidence:
            grids.append(Grid(full,*evidence[:2],cfg.cell,*evidence[2:]))
    return sorted(grids,key=lambda grid: np.linalg.norm(grid.q.mean(0)-np.array(g.shape[::-1])/2))
