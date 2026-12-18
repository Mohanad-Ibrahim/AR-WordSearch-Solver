import argparse
from contextlib import ExitStack
from collections import deque
from dataclasses import asdict
from pathlib import Path
from time import perf_counter, time_ns
import json
import cv2 as cv
from .source import load_words, VideoSource
from .geometry import Config
from .engine import Engine
from .live import LiveSession
from .reader import matrix
from .view import dashboard,debug_view

WINDOW = "Word Search | AR"


def save(path,image):
    path.parent.mkdir(parents=True,exist_ok=True)
    if not cv.imwrite(str(path),image):
        raise OSError(f"Cannot save {path}")


def report(e):
    data = dict(state=e.state, status=e.note, stages_ms=e.times, detections=e.detections)
    if e.overlay is not None:
        sol = e.solution
        data.update(matrix=matrix(sol.cells), rotation_ccw=sol.rotation, ambiguous=sol.ambiguous,
                    corners=sol.grid.q.tolist(),quality=sol.quality,
                    words={w:[dict(asdict(m),start=m.start,end=m.end) for m in ms]
                           for w,ms in sol.matches.items()},
                    cells=[dict(asdict(c),neighbors=list(c.neighbors.values())) for c in sol.cells.values()])
    return data


# Academic reference:
# Lab 7, CV_Lab7_Segmentation_Background_Subtraction_and_Motion.ipynb
#   section 2, cell 20: VideoCapture loop with waitKey
# Assignment: T1 page 3 (live loop, keys, snapshot), T5 page 6 (one command, debug, reset)
# Purpose: the main loop: read, process, show, log, react to keys.
def run(args):
    if not 24<=args.cell<=128:
        raise ValueError("Choose a cell width from 24 to 128")
    e = Engine(load_words(args.words),Config(cell=args.cell,threshold=args.threshold,smoothing=args.filter))
    e.index = args.grid-1
    if e.index<0:
        raise ValueError("Grid numbering starts at 1")
    history = deque(maxlen=30)
    debug,paused = args.debug,False
    with ExitStack() as stack:
        if args.live and not args.source.isdecimal():
            raise ValueError("--live requires a camera index")
        source = stack.enter_context(VideoSource(args.source,args.backend,args.width,args.height,args.fps))
        live = LiveSession(Path("results/live_camera"),args.words,source,args.source,
                           args.loss_images) if args.live else None
        if live:
            stack.callback(live.finish)
            args.metrics = live.path/"frames.jsonl"
        if args.metrics:
            args.metrics.parent.mkdir(exist_ok=True,parents=True)
            metrics = stack.enter_context(args.metrics.open("w",encoding="utf8"))
        if not args.headless:
            cv.namedWindow(WINDOW,cv.WINDOW_NORMAL | cv.WINDOW_KEEPRATIO)
        if args.output:
            args.output.mkdir(parents=True,exist_ok=True)
        last = perf_counter()
        shown = None
        for name,frame in source:
            refresh = True
            while True:
                control = live.poll(e) if live else None
                processed = refresh
                start = perf_counter()
                if refresh:
                    out = e.process(frame,source.still)
                    refresh = False
                engine_ms = (perf_counter()-start)*1000
                elapsed = perf_counter()-last
                if processed and not paused:
                    history.append(elapsed)
                last = perf_counter()
                fps = len(history)/max(.0001,sum(history))
                # The same camera image again gives the same picture. Only the keys are read.
                fresh = not (processed and e.repeated and e.state=="TRACK" and shown is out)
                if fresh:
                    display = dashboard(out,e,fps,args.mirror,paused)
                    shown = out
                if args.output and processed:
                    base = args.output/name
                    if source.still:
                        save(Path(str(base)+".overlay.png"),out)
                        save(Path(str(base)+".dashboard.png"),display)
                        Path(str(base)+".json").write_text(json.dumps(report(e),indent=2),encoding="utf8")
                        if debug:
                            save(Path(str(base)+".debug.png"),debug_view(frame,e,out))
                    else:
                        save(Path(str(base)+".jpg"),display)
                if args.metrics and processed:
                    row = dict(name=name,frame=e.frames,state=e.state,detections=e.detections,
                               size=frame.shape[:2],status=e.note,sharpness=e.sharpness,
                               interval_ms=elapsed*1000,stages_ms=e.times)
                    if e.tracker:
                        row.update(inliers=e.tracker.ratio,rms_px=e.tracker.error)
                    row.update(engine_ms=engine_ms,capture_ms=source.capture_ms,debug=debug)
                    auto_save = live and live.observe(row,e,frame)
                    if live:
                        live.log(row,metrics)
                    else:
                        print(json.dumps(row),file=metrics,flush=True)
                    if auto_save:
                        live.snapshot(e,frame,out,display,report(e))
                if args.headless:
                    break
                if e.frames==1 and processed:
                    if live:
                        cv.resizeWindow(WINDOW,880,500)
                        cv.moveWindow(WINDOW,0,20)
                    else:
                        cv.resizeWindow(WINDOW,display.shape[1],display.shape[0])
                if fresh:
                    cv.imshow(WINDOW,display)
                if debug and fresh:
                    if live and (e.frames==1 or e.frames%5==0):
                        if e.frames==1:
                            cv.namedWindow("Diagnostics",cv.WINDOW_NORMAL)
                            cv.resizeWindow("Diagnostics",530,280)
                            cv.moveWindow("Diagnostics",885,20)
                        cv.imshow("Diagnostics",debug_view(frame,e,out))
                    elif not live:
                        cv.imshow("Diagnostics",debug_view(frame,e,out))
                work = (perf_counter()-last)+sum(e.times.values())/1000
                delay = 1 if source.camera or source.still else max(1,int(1000/source.fps-1000*work))
                key = cv.waitKey(35 if paused or source.still else delay)&255
                if live:
                    if key==255 and control is not None:
                        key = control
                    if 32<=key<=126:
                        live.key = chr(key)
                if key in (27,ord("q")) or cv.getWindowProperty(WINDOW,cv.WND_PROP_VISIBLE)<1:
                    return
                if key==ord("s") and live:
                    live.snapshot(e,frame,out,display,report(e))
                elif key==ord("s"):
                    stem = str(time_ns())+".png"
                    save(Path("snapshots")/stem,frame)
                    save(Path("results/captures")/stem,display)
                    print("Saved",stem)
                if key==ord("d"):
                    if debug:
                        cv.destroyWindow("Diagnostics")
                    debug = not debug
                if key in (ord("r"),ord("n")):
                    e.index = e.index+1 if key==ord("n") else 0
                    e.reset()
                    refresh = True
                if key==32:
                    if source.still:
                        break
                    paused = not paused
                if not source.still and not paused:
                    break
    print(f"{e.frames} frames, {e.detections} full detections. Final state {e.state}")
    if e.overlay is not None:
        print(*matrix(e.solution.cells),sep="\n")
        print("Missing:",[w for w,m in e.solution.matches.items() if not m])


def main():
    parser = argparse.ArgumentParser(description="Classical AR word search")
    parser.add_argument("--source",default="0")
    parser.add_argument("--words",default="words.txt")
    parser.add_argument("--cell",type=int,default=48)
    parser.add_argument("--grid",type=int,default=1)
    parser.add_argument("--backend",choices=["auto","msmf","dshow"],default="auto")
    parser.add_argument("--width",type=int,default=1280)
    parser.add_argument("--height",type=int,default=720)
    parser.add_argument("--fps",type=int,default=30)
    parser.add_argument("--live",action="store_true",help="Save live telemetry and snapshots locally")
    parser.add_argument("--no-loss-images",dest="loss_images",action="store_false",
                        help="With --live, log why tracking was lost without saving images")
    parser.add_argument("--filter",choices=["none","gaussian","median","bilateral"],default="gaussian")
    parser.add_argument("--threshold",choices=["normalized","otsu","mean","adaptive"],default="normalized")
    parser.add_argument("--output",type=Path)
    parser.add_argument("--metrics",type=Path)
    for flag in ("mirror","debug","headless"):
        parser.add_argument("--"+flag,action="store_true")
    args = parser.parse_args()
    try:
        run(args)
    except (OSError,ValueError,cv.error) as exc:
        parser.error(str(exc))
    finally:
        if not args.headless:
            cv.destroyAllWindows()


