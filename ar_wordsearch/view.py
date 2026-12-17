import cv2 as cv
import numpy as np
from .overlay import palette

DARK = (39,27,19)
WHITE = (247,244,237)
MINT = (187,225,86)
MUTED = (190,168,146)


def text(a,label,x,y,color=WHITE,size=.5,weight=1):
    cv.putText(a,str(label),(x,y),cv.FONT_HERSHEY_SIMPLEX,size,color,weight,cv.LINE_AA)


def dashboard(image,e,fps,mirror=False,paused=False):
    h,w = image.shape[:2]
    scale = min(1100/w,730/h)
    view = cv.resize(image,None,fx=scale,fy=scale,interpolation=cv.INTER_AREA)
    h,w = view.shape[:2]
    h = max(490,h,205+25*len(e.words))
    panel = np.full((h+44,w+286,3),DARK,np.uint8)
    panel[:len(view),:w] = cv.flip(view,1) if mirror else view
    x = w+21
    text(panel,"WORD SEARCH   /   AR",x,34,MUTED,.53)
    text(panel,"PAUSED" if paused else e.state,x,74,MINT,.85,2)
    text(panel,f"{fps:.1f} fps",x+157,72,WHITE,.52)
    text(panel,e.note,x,102,MUTED,.42)
    if e.grid:
        text(panel,f"{e.grid.rows} x {e.grid.cols}    GRID {e.index+1} OF {len(e.grids)}",x,127,MUTED,.45)
    cv.line(panel,(x,145),(w+262,145),(78,59,45))
    # The list stays while the page is hidden. Nothing is drawn on the image then.
    solution = e.solution if e.overlay is not None else e.puzzle and e.puzzle.solution
    ready = bool(solution) and not solution.ambiguous
    matches = solution.matches if ready else {}
    count = sum(bool(m) and not m[0].uncertain for m in matches.values())
    text(panel,f"FOUND   {count} / {len(e.words)}" if ready else "TARGETS",x,174,WHITE,.52,1)
    for i,(word,color) in enumerate(palette(e.words).items()):
        paths = matches.get(word,[])
        y = 201+25*i
        if paths:
            cv.circle(panel,(x+6,y-5),6,color,-1,cv.LINE_AA)
        status = ("CHECK" if paths[0].uncertain else "") if paths else ("MISSING" if ready else "")
        text(panel,word,x+23,y,WHITE if paths else MUTED,min(.49,7/len(word)))
        text(panel,status,x+180,y,(110,169,255),.4)
    cv.line(panel,(0,h),(panel.shape[1],h),(78,59,45))
    text(panel,"SPACE Pause / Next    S Save    R Reset    D Debug    N Grid    Q Exit",16,h+28,MUTED,.46)
    return panel


def debug_view(frame,e,out):
    def tile(label,im):
        a = np.full((220,312,3),DARK,np.uint8)
        text(a,label,9,20,MINT,.45)
        if im is not None:
            if im.ndim==2:
                im = cv.cvtColor(im,cv.COLOR_GRAY2BGR)
            factor = min(308/im.shape[1],188/im.shape[0])
            resized = cv.resize(im,None,fx=factor,fy=factor,interpolation=cv.INTER_AREA)
            x = (312-resized.shape[1])//2
            a[27:27+len(resized),x:x+resized.shape[1]] = resized
        return a

    small = e.debug.get("small")
    candidates = cv.cvtColor(small,cv.COLOR_GRAY2BGR) if small is not None else None
    if candidates is not None:
        cv.polylines(candidates,[np.int32(q) for q in e.debug["candidates"]],True,MINT,3)
    pose = frame.copy()
    track = frame.copy()
    if e.tracker:
        for pts,color in ((e.tracker.points,MINT),(e.tracker.rejected,(0,0,255))):
            for p in pts:
                cv.circle(track,tuple(np.int32(p)),4,color,-1)
    patch = cells = letters = profile = None
    if e.grid:
        g = e.grid
        cv.polylines(pose,[np.int32(g.q)],True,(0,120,255),5)
        for i,(x,y) in enumerate(np.int32(g.q)):
            text(pose,i,x,y,(0,0,255),1.3,3)
        patch = g.warp(frame)
        cells = patch.copy()
        letters = np.full_like(patch,DARK)
        s = g.cell
        for r in range(g.rows):
            for c in range(g.cols):
                x,y = c*s,r*s
                cv.rectangle(cells,(x,y),(x+s,y+s),(255,135,0),1)
                cv.circle(cells,(x+s//2,y+s//2),3,(0,0,255),-1)
                text(cells,f"{r},{c}",x+1,y+10,(0,0,210),.31)
                if e.solution:
                    cell = e.solution.cells[r,c]
                    text(letters,cell.letter,x+s//4,y+3*s//4,(55,115,255) if cell.flags else WHITE,s/48,2)
        profile = np.full((320,512,3),DARK,np.uint8)
        for y,p,n in zip([150,310],g.profiles,[g.rows,g.cols]):
            for x in range(n):
                xx = int(x*512/n)
                cv.line(profile,(xx,y),(xx,y-140),(140,90,60))
            cv.polylines(profile,[np.int32(np.column_stack((np.arange(len(p)),y-130*p/max(p))))],False,MINT,2)
    panels = [("Camera",frame),("Detection input",small),("Adaptive mask",e.debug.get("mask")),
              ("Quad candidates",candidates),("Ordered corners",pose),("Rectified",patch),
              ("Rows / columns",profile),("Centers and indices",cells),("Read / orange = weak",letters),
              ("LK inliers / rejected",track),("Suppression mask",e.blocked),("Projection",out)]
    return np.vstack([np.hstack([tile(*p) for p in panels[i:i+4]]) for i in range(0,12,4)])