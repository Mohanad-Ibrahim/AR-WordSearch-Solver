"""Replay a logged live session: its real camera path with its real page pixels.

The poses in frames.jsonl move the saved capture, so the true corners are known. Blur,
noise, a finger or a shadow can be added. Gaps in the log are bridged by straight lines.
Private sessions stay in results/live_camera. Only the measured numbers are saved.
"""
import argparse
import json
from collections import Counter
from pathlib import Path
from time import perf_counter
import cv2 as cv
import numpy as np
from ar_wordsearch.engine import Engine
from ar_wordsearch.source import load_words

SIZE = 1280,720
FRAME = np.float32([[0,0],[SIZE[0],0],SIZE,[0,SIZE[1]]])


def load(session):
    """Saved page, its corners and the path of new images as (second, corners)."""
    rows = [json.loads(line) for line in (session/"frames.jsonl").open(encoding="utf8")]
    folder = next(p.parent for p in sorted(session.glob("*/raw.png")))
    page = cv.imread(str(folder/"raw.png"))
    corners = np.float32(json.loads((folder/"solution.json").read_text())["corners"])
    start = rows[0]["time_ns"]
    path,gap = [],0
    for row in rows:
        if row["state"]=="TRACK" and "repeat" not in row["stages_ms"]:
            q = np.float32(row["q"])
            for k in range(gap if path else 0):
                a = path[-1-k][1]
                path.append((row["time_ns"]/1e9-start/1e9,a+(q-a)*(k+1)/(gap+1)))
            path.append(((row["time_ns"]-start)/1e9,q))
            gap = 0
        elif row["state"]!="TRACK":
            gap += 1
    words = Path(rows[0]["words"].replace("\\","/"))
    return page,corners,path,words


def clean(page,corners):
    """Remove the caption from the printed frame line, so that it does not move with the page."""
    a,b = corners[1],corners[2]
    strip = np.float32([a+[-45,-28],b+[-150,-28],b+[-150,2],a+[-45,2]])
    paper = np.median(page[60:72,300:600],axis=(0,1))
    page = page.copy()
    cv.fillPoly(page,[np.int32(strip)],paper.tolist())
    cv.line(page,tuple(np.int32(a)),tuple(np.int32(b)),(25,25,25),3,cv.LINE_AA)
    return page


def frames(page,corners,path,exposure,cover=None,seed=0,caption=False):
    """Yield second, image, true corners and the mask of an added object."""
    from .motion import caption as stamp
    rng = np.random.default_rng(seed)
    previous = path[0][1]
    unit = np.float32([[0,0],[1,0],[1,1],[0,1]])
    for k,(t,q) in enumerate(path):
        step = (q-previous)*exposure
        count = int(np.clip(np.linalg.norm(step,axis=1).mean()/2,1,9))
        total = np.zeros((SIZE[1],SIZE[0],3),np.float32)
        for s in np.linspace(-.5,.5,count) if count>1 else [0.]:
            H = cv.getPerspectiveTransform(corners,np.float32(q+step*s))
            total += cv.warpPerspective(page,H,SIZE,borderMode=cv.BORDER_REPLICATE)
        image = total/count
        mask = np.zeros(SIZE[::-1],np.uint8)
        if cover and (t%6)>2.5:
            place = lambda pts: np.int32(cv.perspectiveTransform(np.float32([pts]),
                                         cv.getPerspectiveTransform(unit,np.float32(q)))[0])
            tip = .25+.1*np.sin(t)
            if cover=="finger":
                a,b,c,d = place([[tip,.45],[tip+.13,.42],[tip+.45,1.4],[tip+.18,1.5]])
                cv.fillConvexPoly(mask,np.int32([a,b,c,d]),255)
                image[mask>0] = (105,125,170)
            if cover=="pen":
                a,b = place([[tip,.4],[tip+.7,1.1]])
                cv.line(mask,tuple(a.tolist()),tuple(b.tolist()),255,
                        max(5,round(np.sqrt(cv.contourArea(np.float32(q)))*.03)))
                image[mask>0] = (48,42,40)
            if cover=="shadow":
                dark = np.zeros(SIZE[::-1],np.uint8)
                cv.fillConvexPoly(dark,place([[tip,-.5],[1.6,-.5],[1.6,1.5],[tip+.25,1.5]]),255)
                image *= (1-.5*cv.GaussianBlur(dark,(0,0),4)[:,:,None]/255.)
        image = np.uint8(np.clip(image+rng.normal(0,3,image.shape),0,255))
        if caption:
            stamp(image)
        yield t,image,q,mask
        previous = q


def measure(source,words,settle=6,engine=Engine,**options):
    e = engine(load_words(words))
    rows,losses,lost,reasons = [],0,0,Counter()
    shown,started,gap,recovery = False,False,0,[]
    covered = None
    path = source[2]
    stream = frames(*source,**options)
    first = next(stream)
    lead = [first]*settle
    for t,image,q,mask in (*lead,*stream):
        start = perf_counter()
        out = e.process(image)
        ms = (perf_counter()-start)*1000
        before,shown = shown,bool(e.state=="TRACK" and e.overlay is not None)
        started |= shown
        if not started:
            continue
        pitch = np.sqrt(abs(cv.contourArea(q)))/e.known[0].solution.grid.rows if getattr(e,"known",None) else np.sqrt(abs(cv.contourArea(q)))/8
        error = float(np.linalg.norm(e.grid.q-q,axis=1).mean()) if shown else None
        # Only letters inside the image matter for a page that is partly outside.
        row = dict(ms=ms,shown=shown,error=error,cells=error/pitch if shown else None)
        if shown and e.blocked is not None:
            g = e.grid
            x,y = np.meshgrid((np.arange(g.cols)+.5)*g.cell,(np.arange(g.rows)+.5)*g.cell)
            p = cv.perspectiveTransform(np.float32(np.dstack((x,y))).reshape(1,-1,2),
                                        np.linalg.inv(g.H))[0]
            inside = ((p>8) & (p<np.float32(SIZE)-8)).all(1)
            hidden = cv.resize(e.blocked,(g.cols,g.rows),interpolation=cv.INTER_AREA).ravel()>127
            near = cv.dilate(mask,np.ones((2*int(.75*pitch)+1,)*2,np.uint8))
            px = np.int32(np.clip(p,0,np.float32(SIZE)-1))
            free = inside & (near[px[:,1],px[:,0]]==0)
            row["false"] = float(hidden[free].mean()) if free.any() else 0.
            if covered is not None and len(covered[0])==len(hidden):
                both = free & covered[1]
                row["flicker"] = float((hidden!=covered[0])[both].mean()) if both.any() else 0.
            covered = hidden,free
            if mask.any():
                row["leak"] = int((np.any(out!=image,axis=2) & (cv.erode(mask,np.ones((5,5),np.uint8))>0)).sum())
        rows.append(row)
        if before and not shown:
            losses += 1
            reasons[(getattr(e,"reason","") or e.note).split(",")[0][:34]] += 1
        if not shown:
            gap += 1
        elif gap:
            recovery.append(gap)
            gap = 0
    good = [r for r in rows if r["shown"] and r["cells"]<.35]
    value = lambda key: [r[key] for r in rows if r.get(key) is not None]
    q = lambda key,p: [round(float(v),3) for v in np.percentile(value(key) or [0],p)]
    return dict(frames=len(rows),tracked=len(good)/max(1,len(rows)),losses=losses,
                wrong=sum(r["shown"] and r["cells"]>=.35 for r in rows),
                gap_frames=[int(np.median(recovery)),max(recovery)] if recovery else [0,0],
                error_px=q("error",(50,95,99)),error_cells=q("cells",(95,99)),
                hidden=round(float(np.mean(value("false") or [0])),4),
                flicker=round(float(np.mean(value("flicker") or [0])),4),
                leak=[int(max(value("leak") or [0])),int(np.sum(np.array(value("leak") or [0])>20))],
                detections=e.detections,reads=getattr(e,"reads",None),updates=getattr(e,"updates",None),
                ms=q("ms",(50,95,100)),reasons=dict(reasons.most_common(5)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session",type=Path)
    parser.add_argument("--exposure",type=float,nargs="+",default=[0.,.3,.6])
    parser.add_argument("--cover",nargs="+",choices=["none","finger","pen","shadow"],default=["none"])
    parser.add_argument("--seconds",type=float,nargs=2,default=[0,1e9])
    parser.add_argument("--caption",action="store_true")
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    page,corners,path,words = load(args.session)
    path = [p for p in path if args.seconds[0]<=p[0]<=args.seconds[1]]
    source = clean(page,corners),corners,path
    results = []
    for cover in args.cover:
        for exposure in args.exposure:
            r = dict(cover=cover,exposure=exposure,**measure(source,words,exposure=exposure,
                     cover=None if cover=="none" else cover,caption=args.caption))
            results.append(r)
            print(f"{cover:7s} blur {exposure:.1f}  tracked {r['tracked']:6.1%}  wrong {r['wrong']:3d}  losses {r['losses']:3d}"
                  f"  gap {r['gap_frames']}  err px {r['error_px']}  cells {r['error_cells']}"
                  f"  hidden {r['hidden']:.1%}  flicker {r['flicker']:.2%}  leak {r['leak']}"
                  f"  detect {r['detections']}  reads {r['reads']}  updates {r['updates']}  ms {r['ms']}  {r['reasons']}",flush=True)
    if args.output:
        args.output.write_text(json.dumps(results,indent=2,default=float))


if __name__=="__main__":
    main()
