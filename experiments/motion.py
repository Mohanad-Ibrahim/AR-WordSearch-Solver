"""Synthetic phone footage with known pose, for tracking measurements.

The stream copies what DroidCam telemetry showed: the driver returns 30 frames/s but
the phone supplies about 18 new ones, so motion arrives as repeats followed by jumps.
Exposure blur, sensor noise, JPEG, clutter and the burnt-in caption are included.
Everything here is generated. None of it is a physical camera measurement.

    python -m experiments.motion                     all scenarios, writes results/tracking.json
    python -m experiments.motion --only pan_x shake  selected scenarios

Rendered sequences are cached under tmp/motion so two solver versions see equal pixels.
"""
import argparse
import hashlib
import json
import pickle
from collections import Counter
from pathlib import Path
from time import perf_counter
import cv2 as cv
import numpy as np
from ar_wordsearch.engine import Engine
from ar_wordsearch.reader import matrix
from .synthetic import WORDS,board

SIZE = 1280,720
FOCAL = 1050.
PITCH = 50
DELIVERED,PHONE = 30.,18.
SETTLE = 1.4
TAU = 2*np.pi


def sheet(n=10,seed=401,font="arialbd",lines=False):
    """White page holding one framed grid. Returns pixels and the frame corners."""
    grid,truth = board(n,font,seed,lines)
    grid = cv.resize(grid,(n*PITCH,n*PITCH),interpolation=cv.INTER_AREA)
    side = n*PITCH
    page = np.full((side+330,side+170,3),246,np.uint8)
    page[170:170+side,85:85+side] = grid
    cv.putText(page,"WORD SEARCH",(90,90),0,1.3,(25,25,25),3,cv.LINE_AA)
    for i,word in enumerate(WORDS[:-1]):
        cv.putText(page,word,(90+150*(i%3),side+225+45*(i//3)),0,.7,(40,40,40),1,cv.LINE_AA)
    x,y = 85,170
    return page,np.float32([[x,y],[x+side-1,y],[x+side-1,y+side-1],[x,y+side-1]]),truth


def clutter(seed=3):
    rng = np.random.default_rng(seed)
    image = cv.resize(rng.integers(60,150,(23,40,3),np.uint8),SIZE,interpolation=cv.INTER_CUBIC)
    for _ in range(45):
        a = rng.integers([0,0],SIZE)
        b = a+rng.integers(-220,220,2)
        color = tuple(map(int,rng.integers(20,200,3)))
        cv.line(image,tuple(map(int,a)),tuple(map(int,b)),color,int(rng.integers(2,18)),cv.LINE_AA)
    return image


def caption(frame):
    for i,ch in enumerate("using droidcam.app"):
        cv.putText(frame,ch,(38+24*i,211),0,.85,(250,250,250),2,cv.LINE_AA)


def view(corners,x=0.,y=0.,scale=1.,roll=0.,tilt=0.,yaw=0.):
    """Page to camera homography for a pinhole camera. Angles are degrees."""
    cx,cy = corners.mean(0)
    a,b,c = np.deg2rad([tilt,yaw,roll])
    rx = np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
    ry = np.array([[np.cos(b),0,np.sin(b)],[0,1,0],[-np.sin(b),0,np.cos(b)]])
    rz = np.array([[np.cos(c),-np.sin(c),0],[np.sin(c),np.cos(c),0],[0,0,1]])
    r = rz@ry@rx
    plane = np.column_stack((r[:,0],r[:,1],[x/scale,y/scale,FOCAL/scale]))
    K = np.array([[FOCAL,0,SIZE[0]/2],[0,FOCAL,SIZE[1]/2],[0,0,1]])
    return K@plane@np.array([[1,0,-cx],[0,1,-cy],[0,0,1]],float)


def wave(t,period,phase=0.):
    return np.sin(TAU*t/period+phase)


# Motion starts after the settling time. Speeds are the peak corner speeds quoted in docs.
PATHS = {
    "still": lambda t: {},
    "pan_x": lambda t: dict(x=170*wave(t,2.6)),
    "pan_y": lambda t: dict(y=75*wave(t,1.6)),
    "rotate": lambda t: dict(roll=50*t,scale=.85),
    "tilt": lambda t: dict(tilt=34*wave(t,3.),yaw=30*wave(t,4.1)),
    "zoom": lambda t: dict(scale=1+.32*wave(t,2.7)),
    "shake": lambda t: dict(x=9*wave(t,.23)+6*wave(t,.37,1),y=8*wave(t,.29,2),roll=1.2*wave(t,.31)),
    "combined": lambda t: dict(x=110*wave(t,2.9),y=40*wave(t,2.1),scale=.9+.18*wave(t,3.7),
                               roll=22*wave(t,3.3),tilt=20*wave(t,2.7),yaw=18*wave(t,3.9)),
    "fast": lambda t: dict(x=170*wave(t,1.5),y=45*wave(t,1.1),roll=14*wave(t,1.7)),
    "edge": lambda t: dict(x=440*wave(t,5.2)),
}
OPTIONS = dict(
    blur=dict(path="pan_x",exposure=.033),
    caption=dict(path="pan_x",caption=True,x=-190),
    hand=dict(path="combined",cover="hand"),
    pen=dict(path="combined",cover="pen"),
    covered=dict(path="still",cover="all"),
    leave=dict(path="leave"),
    replace=dict(path="pan_x",replace=True),
)
PATHS["leave"] = lambda t: dict(x=1500*np.clip((t-1.5)*2.5,0,1)-1500*np.clip((t-3.2)*2.5,0,1))


def obstacle(kind,t,H,corners):
    """Skin coloured hand, dark pen or a full cover, as image mask and colour."""
    mask = np.zeros(SIZE[::-1],np.uint8)
    quad = cv.perspectiveTransform(corners[None],H)[0]
    centre,side = quad.mean(0),np.linalg.norm(quad[1]-quad[0])
    if kind=="all":
        if 2<t%4<3:
            cv.rectangle(mask,(0,0),SIZE,255,-1)
        return mask,(95,130,185)
    reach = np.clip(np.sin(TAU*t/4),0,1)
    if not reach:
        return mask,None
    tip = centre+[side*(.75-.65*reach),side*(.65-.35*reach)]
    if kind=="pen":
        cv.line(mask,tuple(np.int32(tip)),tuple(np.int32(tip+[side*.7,side*.5])),255,round(side*.035))
        return mask,(45,40,38)
    for i in range(4):
        end = tip+[side*.03*abs(i-1),side*.115*i]
        cv.line(mask,tuple(np.int32(end)),tuple(np.int32(end+[side*.9,side*.22])),255,round(side*.1))
    return mask,(95,130,185)


CACHE = Path("tmp/motion")


def sequence(name,seconds=8.,seed=0):
    """Yield delivered frame, true corners, obstacle mask, letters and visible fraction."""
    version = hashlib.sha1(Path(__file__).read_bytes().split(b"def measure(")[0]).hexdigest()[:10]
    file = CACHE/f"{name}_{seconds:g}_{seed}_{version}.pkl"
    if not file.exists():
        CACHE.mkdir(parents=True,exist_ok=True)
        unique,order = [],[]
        for item in render(name,seconds,seed):
            if not unique or item is not unique[-1]:
                unique.append(item)
            order.append(len(unique)-1)
        file.write_bytes(pickle.dumps((unique,order)))
    unique,order = pickle.loads(file.read_bytes())
    previous = None
    for k in order:
        if k!=previous:
            image,quad,mask,truth,seen = unique[k]
            item = cv.imdecode(image,1),quad,cv.imdecode(mask,0),truth,seen
            previous = k
        yield item


def render(name,seconds,seed):
    options = dict(OPTIONS.get(name,{}))
    path = PATHS[options.get("path",name)]
    exposure = options.get("exposure",.014)
    rng = np.random.default_rng(1000+seed)
    n,font = [(10,"arialbd"),(13,"verdana"),(8,"tahomabd"),(16,"arialbd")][seed%4]
    pages = [sheet(n,401+seed,font),sheet(n,77+seed,font)]
    size = 430/(n*PITCH)
    background = clutter(seed+3)
    noise = rng.normal(0,3,(SIZE[1]+64,SIZE[0]+64,3)).astype(np.float32)
    stamp,last = 0.,None
    for k in range(int(seconds*DELIVERED)):
        now = k/DELIVERED
        if last is None or now>=stamp:
            t = max(0.,now-SETTLE)
            page,corners,truth = pages[int(options.get("replace",False) and now>seconds/2)]

            def project(moment):
                move = dict(path(max(0.,moment)))
                move["scale"] = move.get("scale",1.)*size
                move["x"] = move.get("x",0.)+options.get("x",0.)
                return view(corners,**move)

            middle = project(t)
            quad = cv.perspectiveTransform(corners[None],middle)[0]
            ends = [cv.perspectiveTransform(corners[None],project(t+s*exposure/2))[0] for s in (-1,1)]
            streak = np.linalg.norm(ends[1]-ends[0],axis=1).max()
            count = int(np.clip(np.ceil(streak/1.5),1,15))
            total = np.zeros((SIZE[1],SIZE[0],3),np.float32)
            for s in np.linspace(-.5,.5,count) if count>1 else [0.]:
                H = project(t+s*exposure)
                image = cv.warpPerspective(page,H,SIZE,dst=background.copy(),borderMode=cv.BORDER_TRANSPARENT)
                mask,color = obstacle(options.get("cover"),t,H,corners) if options.get("cover") else (None,None)
                if color:
                    image[mask>0] = color
                total += image
            i,j = rng.integers(64,size=2)
            image = total/count*np.float32(1+.05*np.sin(now*1.7))+noise[i:i+SIZE[1],j:j+SIZE[0]]
            image = np.uint8(np.clip(image,0,255))
            if options.get("caption"):
                caption(image)
            image = cv.imencode(".jpg",image,[cv.IMWRITE_JPEG_QUALITY,82])[1]
            if not options.get("cover"):
                mask = np.zeros(SIZE[::-1],np.uint8)
            hull = cv.intersectConvexConvex(np.float32(quad),np.float32([[0,0],[SIZE[0],0],SIZE,[0,SIZE[1]]]))[0]
            inside = np.zeros_like(mask)
            cv.fillConvexPoly(inside,np.int32(np.clip(quad,-5000,5000)),255)
            hidden = cv.countNonZero(inside&mask)/max(1,cv.contourArea(quad))
            last = image,quad,cv.imencode(".png",mask)[1],truth,hull/cv.contourArea(quad)-hidden
            stamp = now+rng.choice([1,2,3],p=[.45,.43,.12])/DELIVERED*(DELIVERED/PHONE/1.67)
        yield last


def belongs(solution,truth):
    """Is this the puzzle on the page? A misread letter is an OCR error, not a swap."""
    rows = matrix(solution.cells)
    pairs = list(zip("".join(rows),"".join(truth)))
    return len(rows)==len(truth) and sum(a==b for a,b in pairs)>=.9*len("".join(truth))


def measure(name,seed=0,seconds=8.,engine=Engine):
    """Score from the first overlay onward. Visible means 70% of the grid can be seen."""
    e = engine(WORDS)
    rows,losses,gap,reasons = [],[],None,Counter()
    started = False
    shown = False
    hidden = None
    for index,(frame,quad,mask,truth,seen) in enumerate(sequence(name,seconds,seed)):
        start = perf_counter()
        out = e.process(frame)
        ms = 1000*(perf_counter()-start)
        before,shown = shown,bool(np.any(out!=frame))
        started |= shown
        if not started:
            continue
        visible = seen>=.70
        error = float(np.linalg.norm(e.grid.q-quad,axis=1).mean()) if shown else None
        pitch = np.sqrt(cv.contourArea(quad))/len(truth)
        right = shown and belongs(e.solution,truth)
        good = shown and error<.35*pitch and right
        rows.append(dict(visible=visible,shown=shown,good=good,error=error,ms=ms,right=right,
                         stale=shown and (seen<.25 or not right or error>.5*pitch),
                         flicker=None,
                         leak=int(np.any(out!=frame,axis=2)[mask>0].sum()) if shown else 0))
        # Flicker is a highlight cell that switches although nothing covers the page.
        now = cv.resize(e.blocked,(len(truth),)*2,interpolation=cv.INTER_AREA)>127 if shown and e.blocked is not None and not mask.any() else None
        if now is not None and hidden is not None and now.shape==hidden.shape:
            rows[-1]["flicker"] = float(np.mean(now!=hidden))
        hidden = now
        if before and not shown:
            reasons[getattr(e,"reason",None) or e.note] += 1
            if visible:
                losses.append(index)
        if visible and not shown and gap is None:
            gap = index
        if shown and gap is not None:
            rows[-1]["recovery"] = (index-gap)/DELIVERED
            gap = None
    wanted = [r for r in rows if r["visible"]]
    errors = [r["error"] for r in rows if r["shown"] and r["visible"]]
    recovery = [r["recovery"] for r in rows if "recovery" in r]
    return dict(name=name,seed=seed,frames=e.frames,visible=len(wanted),
                tracked=sum(r["good"] for r in wanted),losses=len(losses),
                recovery_s=recovery,open_gap=gap is not None,
                error_px=[float(np.percentile(errors,p)) for p in (50,95)] if errors else None,
                flicker=float(np.mean([r["flicker"] for r in rows if r["flicker"] is not None] or [0])),
                stale=sum(r["stale"] for r in rows),leak_px=max([r["leak"] for r in rows],default=0),
                detections=e.detections,ms=[float(np.percentile([r["ms"] for r in rows],p)) for p in (50,95)] if rows else None,
                reasons=dict(reasons))


def summary(rows):
    print(f"{'scenario':10s} {'tracked':>8s} {'losses':>6s} {'recovery s':>11s} {'err p50/p95':>12s}"
          f" {'stale':>5s} {'leak':>5s} {'flicker':>7s} {'detect':>7s} {'ms p50/p95':>11s}  reasons")
    for name in dict.fromkeys(r["name"] for r in rows):
        group = [r for r in rows if r["name"]==name]
        add = lambda key: sum(r[key] for r in group)
        times = [t for r in group for t in r["recovery_s"]]
        pair = lambda key: "/".join(f"{np.mean([r[key][i] for r in group if r[key]]):.1f}" for i in (0,1)) if any(r[key] for r in group) else "-"
        why = sum((Counter(r["reasons"]) for r in group),Counter())
        print(f"{name:10s} {add('tracked')/max(1,add('visible')):8.1%} {add('losses'):6d} "
              f"{(f'{np.median(times):.2f}/{max(times):.1f}' if times else '-'):>11s} {pair('error_px'):>12s} "
              f"{add('stale'):5d} {max(r['leak_px'] for r in group):5d} {np.mean([r['flicker'] for r in group]):7.2%} {add('detections')/add('frames'):7.1%} "
              f"{pair('ms'):>11s}  {dict(why.most_common(4))}")


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    names = [n for n in (*PATHS,*OPTIONS)]
    names = list(dict.fromkeys(names))
    parser.add_argument("--only",nargs="+",choices=names,default=names)
    parser.add_argument("--seeds",type=int,default=3)
    parser.add_argument("--output",type=Path,default=Path("results/tracking.json"))
    args = parser.parse_args()
    results = [measure(name,seed) for name in args.only for seed in range(args.seeds)]
    summary(results)
    args.output.write_text(json.dumps(results,indent=2,default=float))
