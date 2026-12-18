import cv2 as cv
import numpy as np
from .overlay import palette

DARK = (39,27,19)
WHITE = (247,244,237)
MINT = (187,225,86)
MUTED = (190,168,146)
MISSING = (150,140,132)
STATE_ROW = 34
FOOTER = 24


def text(a,label,x,y,color=WHITE,size=.5,weight=1):
    cv.putText(a,str(label),(x,y),cv.FONT_HERSHEY_SIMPLEX,size,color,weight,cv.LINE_AA)


def measure(label,size,weight=1):
    return cv.getTextSize(label,cv.FONT_HERSHEY_SIMPLEX,size,weight)[0][0]


# Academic reference:
# Lab 6, CV_Lab6_Feature_Detection_and_Matching.ipynb
#   section 8, cells 99/100: addWeighted
# Assignment: T5 page 5, "Status Bar" on the frame itself
# Purpose: words in their line colours, missing words grey and struck out, state and FPS.
def status_bar(view,e,fps,paused=False):
    """Draw the state, rate and word list on the video itself (assignment T5, page 5)."""
    width = view.shape[1]
    # The list stays while the page is hidden. Nothing else is drawn on the image then.
    solution = e.solution if e.overlay is not None else e.puzzle and e.puzzle.solution
    ready = bool(solution) and not solution.ambiguous
    matches = solution.matches if ready else {}
    count = sum(bool(m) and not m[0].uncertain for m in matches.values())

    words = []
    x,y = 14,STATE_ROW+14
    for word,color in palette(e.words).items():
        paths = matches.get(word,[])
        label = word+"?" if paths and paths[0].uncertain else word
        step = measure(label,.5,2)+20
        if x+step>width and x>14:
            x,y = 14,y+21
        words.append((label,x,y,color if paths else MISSING if ready else WHITE,ready and not paths))
        x += step
    bar = view[:y+9]
    cv.addWeighted(bar,.22,np.full_like(bar,DARK),.78,0,dst=bar)

    state = "PAUSED" if paused else e.state
    text(bar,state,14,24,MINT,.7,2)
    x = 24+measure(state,.7,2)
    details = [f"{fps:.1f} fps",f"FOUND {count}/{len(e.words)}" if ready else "TARGETS"]
    if e.grid:
        details.append(f"{e.grid.rows}x{e.grid.cols}  GRID {e.index+1}/{len(e.grids)}")
    for label,color in [*((d,WHITE) for d in details),(e.note,MUTED)]:
        if x+measure(label,.45)>width-10:
            break
        text(bar,label,x,23,color,.45)
        x += measure(label,.45)+18
    for label,x,y,color,missing in words:
        text(bar,label,x,y,color,.5,1 if missing else 2)
        if missing:
            cv.line(bar,(x,y-5),(x+measure(label,.5),y-5),color,1)


# Academic reference:
# Lab 6, CV_Lab6_Feature_Detection_and_Matching.ipynb
#   section 8, cells 99/100: addWeighted
# Assignment: T1 page 3, show the time of every stage
# Purpose: milliseconds of the stages that ran for this frame.
def footer(view,e):
    """Time of every stage of this frame (assignment T1, page 3) and the keys."""
    width = view.shape[1]
    bar = view[-FOOTER:]
    cv.addWeighted(bar,.22,np.full_like(bar,DARK),.78,0,dst=bar)
    label = "   ".join(f"{stage} {ms:.1f}" for stage,ms in e.times.items())+" ms"
    text(bar,label,14,16,WHITE,.4)
    keys = "Space pause  S save  R reset  D debug  N grid  Q exit"
    x = width-14-measure(keys,.4)
    if x>24+measure(label,.4):
        text(bar,keys,x,16,MUTED,.4)


# Academic reference:
# Lecture 1, lecture1_computer_vision.ipynb
#   section 3.5, cells 25/26: flip
# Assignment: T5 page 5, --mirror
# Purpose: mirror the picture first and write afterwards, so the text stays readable.
def dashboard(image,e,fps,mirror=False,paused=False):
    h,w = image.shape[:2]
    scale = min(1100/w,730/h)
    view = cv.resize(image,None,fx=scale,fy=scale,interpolation=cv.INTER_AREA)
    if mirror:
        view = cv.flip(view,1)
    # After mirroring, so the text stays readable.
    status_bar(view,e,fps,paused)
    footer(view,e)
    return view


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