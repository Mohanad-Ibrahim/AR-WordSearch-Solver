"""Score genuine captures supplied by the operator. Does not open a webcam."""
import argparse
from ar_wordsearch.engine import Engine
from ar_wordsearch.reader import matrix
from ar_wordsearch.source import VideoSource
from .truth import cases
from .evaluate import table,accuracy


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("puzzle",help="Reference name from results/supplied.csv")
    parser.add_argument("folder",nargs="?",default="snapshots")
    parser.add_argument("--grid",type=int,default=1)
    args = parser.parse_args()
    for name,_,_,truth,words,missing in cases():
        if name==args.puzzle:
            break
    else:
        parser.error("Unknown puzzle")
    rows = []
    with VideoSource(args.folder) as images:
        if not images.still:
            parser.error("Supply images only")
        for file,frame in images:
            e = Engine(words)
            e.index = args.grid-1
            e.process(frame,True)
            s = e.solution
            valid = s is not None and not s.ambiguous
            found = {w for w,m in s.matches.items() if m} if valid else set()
            expected = set(words)-set(missing)
            dimension = valid and (s.grid.rows,s.grid.cols)==(len(truth),len(truth))
            rows.append(dict(file=file,reference=name,detected=s is not None,dimension=dimension,
                             accuracy=accuracy(truth,matrix(s.cells)) if dimension else 0,
                             tp=len(found&expected),fp=len(found-expected),fn=len(expected-found)))
    table("snapshots_"+name+".csv",rows)
    print(len(rows),"images, mean letter accuracy",sum(r["accuracy"] for r in rows)/len(rows))


if __name__=="__main__":
    main()