"""Summarize the logs of live camera sessions. Reads only, never opens the camera.

python -m experiments.sessions results/live_camera/<session> [...]
"""
import argparse
import json
from collections import Counter
from pathlib import Path
import numpy as np


def rows(path):
    for line in path.open(encoding="utf8"):
        try:
            yield json.loads(line)
        except ValueError:
            pass       # the last line can be cut off if the program was closed


def summary(folder):
    data = list(rows(folder/"frames.jsonl"))
    time = np.array([r["time_ns"] for r in data])/1e9
    states = [r["state"] for r in data]
    result = dict(session=folder.name,words=data[0].get("words"),seconds=round(time[-1]-time[0],1),
                  frames=len(data),size=data[0]["size"],states=dict(Counter(states)),
                  median_fps=round(1000/np.median([r["interval_ms"] for r in data[1:]]),1),
                  new_images_per_s=round(sum(not r.get("repeated") for r in data)/(time[-1]-time[0]),1),
                  engine_ms_p50_p95=np.percentile([r["engine_ms"] for r in data],[50,95]).round(1).tolist())
    if "TRACK" not in states:
        return result
    first = states.index("TRACK")
    after = data[first:]
    tracked = np.array([r["state"]=="TRACK" for r in after[:-1]])
    gaps = np.diff(time[first:])
    quads = [np.array(r["q"]) if r["state"]=="TRACK" else None for r in after]
    moves = np.array([np.abs(b-a).max() if a is not None and b is not None else np.inf
                      for a,b in zip(quads,quads[1:])])
    searched = np.diff([r["detections"] for r in after])
    still = moves<1
    covered = [r["evidence"].get("covered",0)/max(1,r["evidence"].get("cells",1))
               for r in after if r["state"]=="TRACK" and "evidence" in r]
    sides = [np.linalg.norm(q-np.roll(q,1,axis=0),axis=1).mean()/r["shape"][0]
             for q,r in zip(quads,after) if q is not None]
    angles = {int(np.degrees(np.arctan2(*(q[1]-q[0])[::-1]))%360//30*30) for q in quads if q is not None}
    result.update(first_lock_s=round(time[first]-time[0],1),
                  tracked_share_of_time=round(float((gaps*tracked).sum()/gaps.sum()),3),
                  detection_share_after_lock=round(float(searched.sum()/len(after)),3),
                  still_frames=int(still.sum()),detections_in_still_frames=int(searched[still].sum()),
                  readings=data[-1].get("reads"),
                  frames_with_quarter_covered=sum(c>=.25 for c in covered),
                  cell_px_min_max=[round(min(sides),1),round(max(sides),1)],
                  directions_seen_deg=sorted(angles))
    losses = folder/"losses/losses.jsonl"
    if losses.exists():
        events = list(rows(losses))
        found = [r["recovered"]["seconds"] for r in events if r["recovered"]]
        result.update(losses=len(events),recovered_within_2s=len(found),
                      recovery_s_min_max=[round(min(found),2),round(max(found),2)] if found else None)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("sessions",nargs="+",type=Path)
    for folder in parser.parse_args().sessions:
        print(json.dumps(summary(folder),indent=2))


if __name__=="__main__":
    main()
