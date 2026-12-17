import cv2 as cv
import numpy as np
from .geometry import Grid, Config, order, rectangle
from .preprocessing import gray, ink, smooth, strip_lines


def period(profile):
    """Reward foreground near cell centers, penalize ink on cell boundaries."""
    p = cv.GaussianBlur(profile.astype(np.float32)[None], (13,1), 2)[0]
    x = (np.arange(len(p)) + .5)/len(p)
    counts = np.arange(8,17)
    cosines = -np.cos(2*np.pi*counts[:,None]*x)
    scores = cosines @ p / max(1, p.sum())
    best = scores.argmax()
    return int(counts[best]), float(scores[best]), p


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


def refine(g, q, scale):
    radius = max(3, round(4/scale))
    if np.any(q < radius+1) or np.any(q >= np.array(g.shape[::-1])-radius-1):
        return q
    out = q.copy()
    cv.cornerSubPix(g, out, (radius,radius), (-1,-1),
                    (cv.TERM_CRITERIA_EPS | cv.TERM_CRITERIA_COUNT, 25, .02))
    return out if np.max(np.abs(q-out)) <= radius else q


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
