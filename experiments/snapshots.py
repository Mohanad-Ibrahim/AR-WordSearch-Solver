"""Score genuine captures against the printed answer keys. Does not open a webcam.

python -m experiments.snapshots                 every capture kept by --live sessions
python -m experiments.snapshots <puzzle> folder one folder of your own photographs
"""
import argparse
import json
from datetime import datetime
from pathlib import Path
import cv2 as cv
import numpy as np
from ar_wordsearch.engine import Engine
from ar_wordsearch.reader import matrix
from ar_wordsearch.source import VideoSource
from .truth import cases,present
from .evaluate import table,accuracy


def printed_keys():
    """The supplied puzzles and the validation puzzle, which the application never sees."""
    yield from cases()
    folder = Path("assets/validation")
    rows,words = ((folder/name).read_text(encoding="utf8").split() for name in ("key.txt","words.txt"))
    yield "validation",None,0,rows,words,[w for w in words if not present(rows,w)]


def read(frame,words,index=0):
    e = Engine(words)
    e.index = index
    e.process(frame,True)
    return e


def score(e,truth,words,missing):
    s = e.solution
    valid = s is not None and not s.ambiguous
    found = {w for w,m in s.matches.items() if m} if valid else set()
    expected = set(words)-set(missing)
    dimension = valid and (s.grid.rows,s.grid.cols)==(len(truth),len(truth))
    letters = len(truth)**2
    share = accuracy(truth,matrix(s.cells)) if dimension else 0
    return dict(detected=s is not None,dimension=dimension,accuracy=share,letters=letters,
                correct=round(share*letters),tp=len(found&expected),fp=len(found-expected),
                fn=len(expected-found))


def captures(root):
    """Score every page in every stored raw frame. The key is chosen by the letters."""
    keys = list(printed_keys())
    everything = [w for case in keys for w in case[4]]
    for path in sorted(Path(root).glob("*/*/raw.png")):
        frame = cv.imread(str(path))
        count = len(read(frame,everything).grids)
        when = datetime.fromtimestamp(int(path.parent.name.rsplit("_",1)[1])/1e9)
        best = []
        for i in range(max(1,count)):
            s = read(frame,everything,i).solution
            rows = matrix(s.cells) if s else []
            likely = [k for k in keys if len(k[3])==len(rows)]
            if not likely:
                best.append((0,None,i))
                continue
            key = max(likely,key=lambda k:accuracy(k[3],rows))
            best.append((accuracy(key[3],rows),key,i))
        for _,key,i in best:
            row = dict(capture=path.parent.name.rsplit("_",1)[0],session=path.parent.parent.name,
                       time=when.isoformat(" ","minutes"),grid=i+1,puzzle=key[0] if key else "")
            if key:
                truth,words,missing = key[3:]
                row.update(score(read(frame,words,i),truth,words,missing))
            else:
                row.update(detected=False,dimension=False,accuracy=0,letters=0,correct=0,tp=0,fp=0,fn=0)
            yield row


def locked(root):
    """Every different matrix that was on screen in a live session, with its key."""
    keys = [(k[0],k[3]) for k in printed_keys()]
    for log in sorted(Path(root).glob("*/frames.jsonl")):
        shown = {}
        for line in log.open(encoding="utf8"):
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("matrix") and row["state"]=="TRACK":
                rows = tuple(row["matrix"])
                shown[rows] = shown.get(rows,0)+1
        for rows,frames in shown.items():
            likely = [k for k in keys if len(k[1])==len(rows)]
            name,share = max(((n,accuracy(t,rows)) for n,t in likely),key=lambda x:x[1],default=("",0))
            yield dict(session=log.parent.name,puzzle=name,frames=frames,letters=len(rows)**2,accuracy=share)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("puzzle",nargs="?",help="Reference name from results/supplied.csv")
    parser.add_argument("folder",nargs="?",default="snapshots")
    parser.add_argument("--grid",type=int,default=1)
    args = parser.parse_args()
    if not args.puzzle:
        rows = list(captures("results/live_camera"))
        table("snapshots.csv",rows)
        table("live_readings.csv",list(locked("results/live_camera")))
    else:
        for name,_,_,truth,words,missing in printed_keys():
            if name==args.puzzle:
                break
        else:
            parser.error("Unknown puzzle")
        with VideoSource(args.folder) as images:
            if not images.still:
                parser.error("Supply images only")
            rows = [dict(capture=file,puzzle=name,
                         **score(read(frame,words,args.grid-1),truth,words,missing)) for file,frame in images]
        table("snapshots_"+name+".csv",rows)
    print(len(rows),"pages, mean letter accuracy",np.mean([r["accuracy"] for r in rows]))


if __name__=="__main__":
    main()
