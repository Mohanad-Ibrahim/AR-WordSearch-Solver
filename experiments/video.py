"""Reproducible 720p motion, recovery, suppression and timing."""
from pathlib import Path
from time import perf_counter
import json
import cv2 as cv
import numpy as np
from ar_wordsearch.engine import Engine
from ar_wordsearch.view import dashboard,debug_view
from ar_wordsearch.source import VideoSource
from ar_wordsearch.reader import matrix
from .synthetic import scene,board,pose,sequence,WORDS,occlude

OUT = Path("results")
VIDEO = OUT/"motion.avi"


def make_video():
    writer = cv.VideoWriter(str(VIDEO),cv.VideoWriter_fourcc(*"MJPG"),30,(1280,720))
    if not writer.isOpened():
        raise RuntimeError("MJPG encoder unavailable")
    for i in range(120):
        writer.write(sequence(i)[0])
    writer.release()


def timing():
    make_video()
    e = Engine(WORDS)
    records = []
    with VideoSource(str(VIDEO)) as stream:
        iterator = iter(stream)
        for i in range(120):
            _,q = sequence(i)
            start = perf_counter()
            _,frame = next(iterator)
            decode = perf_counter()
            out = e.process(frame)
            render = perf_counter()
            dashboard(out,e,0)
            end = perf_counter()
            row = dict(frame=i,state=e.state,total=(end-start)*1000,decode=(decode-start)*1000,
                       dashboard=(end-render)*1000,**e.times)
            if e.state=="TRACK":
                row.update(inlier=e.tracker.ratio,residual=e.tracker.error,
                           points=len(e.tracker.points),corner_error=np.linalg.norm(e.grid.q-q,axis=1).tolist(),
                           hidden=cv.countNonZero(e.blocked)/e.blocked.size if e.blocked is not None else 0)
            records.append(row)
            if i==42:
                cv.imwrite("results/tracked.jpg",debug_view(frame,e,out))
    values = lambda field: [r[field] for r in records if field in r]
    times = values("total")
    stages = ("decode","gray","detect","seed","flow","clarity","read","layer","anchor","verify","project","dashboard")
    metrics = dict(frames=e.frames,detections=e.detections,ratio=e.detections/e.frames,
                   median_fps=1000/np.median(times),throughput=1000/np.mean(times),
                   ms_p50_p90_p95_p99_max=np.percentile(times,[50,90,95,99,100]).tolist(),
                   mean_ms_when_run={k:float(np.mean(values(k))) for k in stages if values(k)},
                   tracked=len(values("points")),mean_inliers=np.mean(values("inlier")),
                   mean_points=np.mean(values("points")),rms_flow_px=np.mean(values("residual")),
                   mean_corners_px=np.mean(values("corner_error"),axis=0).tolist(),
                   max_corners_px=np.max(values("corner_error"),axis=0).tolist(),
                   mean_hidden=np.mean(values("hidden")),
                   correct_final=e.solution is not None and matrix(e.solution.cells)==board()[1])
    (OUT/"timing.json").write_text(json.dumps(dict(summary=metrics,frames=records),indent=2))
    print(metrics)


def recovery():
    frame = scene(board()[0],pose())
    e = Engine(WORDS)
    for _ in range(6):
        base = e.process(frame)
    highlights = np.any(base!=frame,axis=2)
    rows = {}
    for kind in ("finger","hand","pen","shadow","light"):
        test,mask = occlude(frame,kind)
        if kind=="shadow":
            test[:,:640] = test[:,:640]*.60
        if kind=="light":
            test = np.uint8(test*.72)
        for _ in range(6):
            out = e.process(test)
        affected = highlights & (mask>0)
        changed = np.any(out!=test,axis=2)
        rows[kind] = dict(state=e.state,covered=int(affected.sum()),
                          leaks=int((changed & (mask>0)).sum()),
                          visible_fraction=float(changed.sum()/max(1,highlights.sum())))
        cv.imwrite("results/"+kind+".jpg",dashboard(out,e,0))
        for _ in range(6):
            e.process(frame)
    other,truth = board(seed=88)
    replacement = scene(other,pose())
    rows["replace"] = []
    for _ in range(9):
        out = e.process(replacement)
        rows["replace"].append((e.state,bool(np.any(out!=replacement)),
                                e.solution is not None and matrix(e.solution.cells)==truth))
    rows["disappear"] = []
    for image in [np.full_like(frame,254)]*3+[frame]*7:
        e.process(image)
        rows["disappear"].append(e.state)
    (OUT/"recovery.json").write_text(json.dumps(rows,indent=2))
    print(rows)


def full_turn():
    e = Engine(WORDS)
    errors = []
    for i in range(190):
        q = pose(420,max(0,i-8)*2,15*np.sin(i/15))
        e.process(scene(board()[0],q))
        if e.state=="TRACK":
            errors.append(float(np.linalg.norm(e.grid.q-q,axis=1).mean()))
    row = dict(frames=e.frames,detections=e.detections,tracked=len(errors),
               mean_error_px=float(np.mean(errors)),max_frame_mean_px=max(errors))
    (OUT/"turn.json").write_text(json.dumps(row,indent=2))
    print(row)


if __name__=="__main__":
    timing()
    recovery()
    full_turn()

