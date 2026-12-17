"""Local evidence for live validation only. Never reads a puzzle key."""
from collections import deque
import json
from pathlib import Path
from time import time_ns
import cv2 as cv
import numpy as np
from .view import debug_view
from .reader import matrix
from .source import load_words

LOSSES = 40      # image strips kept per session, about 100 kB each
BEFORE = 3       # images kept in memory from before the loss


def write_json(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data,indent=2),encoding="utf-8")
    temporary.replace(path)


class LossRecorder:
    """One small image strip and one line of text for every loss of tracking.

    The strip shows the last tracked images, the failed image and the recovered one. It
    is written after recovery or after two seconds. The text has no limit, the images do.
    """
    def __init__(self,folder,images=True):
        self.folder = folder
        self.images = images
        self.count = self.saved = 0
        self.recent = deque(maxlen=BEFORE)
        self.state = None
        self.reads = 0
        self.event = None

    def remember(self,e,frame):
        if not self.images or self.saved>=LOSSES:
            small = None
        else:
            small = cv.resize(frame,(480,round(480*frame.shape[0]/frame.shape[1])),interpolation=cv.INTER_AREA)
        shown = e.state=="TRACK" and e.grid is not None
        return dict(frame=e.frames,state=e.state,evidence=dict(e.evidence),
                    corners=(e.grid.q*480/frame.shape[1]).round(1).tolist() if shown else None),small

    def observe(self,e,frame):
        """Call for every frame. Returns the event once it is complete."""
        state,before = e.state,self.state
        self.state = state
        if e.repeated and state==before:
            return
        done = None
        if state=="TRACK":
            view = self.remember(e,frame)
            if self.event:
                how = "read again" if e.reads>self.reads else "found again"
                done = self.close(view,dict(frames=e.frames-self.event["frame"],
                                            seconds=(time_ns()-self.event["time_ns"])/1e9,how=how))
            self.recent.append(view)
            self.reads = e.reads
        elif before=="TRACK" and e.known:
            self.count += 1
            views = [*self.recent,self.remember(e,frame)]
            self.recent.clear()
            self.event = dict(event=self.count,frame=e.frames,time_ns=time_ns(),reason=e.reason,
                              evidence=dict(e.evidence),recovered=None,views=views)
        elif self.event and time_ns()-self.event["time_ns"]>2e9:
            done = self.close()
        return done

    def close(self,view=None,recovered=None):
        event,self.event = self.event,None
        views = event.pop("views")
        event["recovered"] = recovered
        event["frames"] = [v for v,_ in views]
        images = views+[view]*(view is not None)
        return event,[(v,small) for v,small in images if small is not None]

    def save(self,event,views):
        self.folder.mkdir(exist_ok=True)
        event["image"] = None
        try:
            if views and self.saved<LOSSES:
                name = f"{event['event']:04d}_frame{event['frame']}.jpg"
                tiles = [self.tile(*view) for view in views]
                if not cv.imwrite(str(self.folder/name),np.hstack(tiles),[cv.IMWRITE_JPEG_QUALITY,80]):
                    raise OSError("Unable to save "+name)
                self.saved += 1
                event["image"] = name
        finally:
            with (self.folder/"losses.jsonl").open("a",encoding="utf8") as file:
                print(json.dumps(event),file=file)

    @staticmethod
    def tile(view,small):
        small = small.copy()
        if view["corners"]:
            cv.polylines(small,[np.int32(view["corners"])],True,(90,220,120),1,cv.LINE_AA)
        agreement = view["evidence"].get("agreement")
        label = f"{view['frame']} {view['state']}"+("" if agreement is None else f" match {agreement:.2f}")
        cv.rectangle(small,(0,0),(235,18),(30,30,30),-1)
        cv.putText(small,label,(5,13),cv.FONT_HERSHEY_SIMPLEX,.42,(255,)*3,1,cv.LINE_AA)
        return small


class LiveSession:
    def __init__(self,root,words,source,index,images=True):
        self.path = root / str(time_ns())
        self.path.mkdir(parents=True)
        self.words = Path(words)
        self.phase = "baseline"
        self.last_command = ""
        self.auto = True
        self.streak = 0
        self.key = None
        self.previous_state = None
        self.started = time_ns()
        self.failures = 0
        self.losses = LossRecorder(self.path/"losses",images)
        self.attempt(write_json,self.path/"source.json",
                     dict(index=index,backend=source.cap.getBackendName(),
                          reported=[source.cap.get(k) for k in (3,4,5)],words=str(self.words)))
        print("Live session",self.path,flush=True)

    def attempt(self,action,*args,**options):
        """Evidence is optional. A locked or full disk must not stop the camera."""
        try:
            return action(*args,**options)
        except (OSError,ValueError,cv.error) as error:
            self.failures += 1
            if self.failures==1:
                print("Live evidence could not be saved, the solver continues:",error,flush=True)

    def poll(self,engine):
        # Optional local operator controls. Only allow existing project word lists.
        command = self.path/"command.json"
        if not command.exists():
            return
        try:
            content = command.read_text(encoding="utf-8-sig")
            if content==self.last_command:
                return
            self.last_command = content
            return self.execute(json.loads(content),engine)
        except (OSError,ValueError,TypeError) as error:
            print("Ignored operator command:",error,flush=True)

    def execute(self,data,engine):
        if not isinstance(data,dict) or any(not isinstance(data.get(k,""),str)
                                            for k in ("words","phase","key")):
            raise ValueError("command.json needs text values for words, phase and key")
        if data.get("words"):
            path = Path(data["words"]).resolve()
            if path.is_relative_to(Path("assets/word_lists").resolve()) and path.suffix==".txt" and path.is_file():
                engine.words = tuple(load_words(path))
                self.words = path.relative_to(Path.cwd())
                engine.index = 0
                engine.reset()
        label = data.get("phase","")
        if label and label.replace("_","").isalnum():
            self.phase = label
            self.auto = data.get("auto",True)
            self.streak = 0
        key = data.get("key")
        return ord(key) if key in ("s","r","n","q","d") else None

    def observe(self,row,e,frame):
        row.update(phase=self.phase,words=str(self.words),time_ns=time_ns(),
                   grids=len(e.grids),index=e.index,key=self.key,repeated=e.repeated,
                   reads=e.reads,updates=e.updates,evidence=e.evidence)
        self.key = None
        if e.grid:
            row.update(shape=[e.grid.rows,e.grid.cols],q=e.grid.q.round(2).tolist())
        if e.tracker:
            row["points"] = len(e.tracker.points)
        if e.blocked is not None:
            row["masked"] = cv.countNonZero(e.blocked)/e.blocked.size
        if e.state=="TRACK":
            row.update(matrix=matrix(e.solution.cells),
                       found=[w for w,paths in e.solution.matches.items() if paths and not paths[0].uncertain],
                       tentative=[w for w,paths in e.solution.matches.items() if paths and paths[0].uncertain])
            self.streak += 1
        else:
            self.streak = 0
        self.attempt(self.record_loss,e,frame)
        if e.frames%10==0 or e.state!=self.previous_state:
            row["spatial_std"] = cv.meanStdDev(frame[::8,::8])[1].ravel().tolist()
            self.attempt(write_json,self.path/"latest.json",row)
        self.previous_state = e.state
        if self.auto and self.streak==6:
            self.auto = False
            return True
        return False

    def record_loss(self,e,frame):
        done = self.losses.observe(e,frame)
        if done:
            self.losses.save(*done)

    def finish(self):
        """Write a loss that had not recovered when the program ended."""
        if self.losses.event:
            self.attempt(self.losses.save,*self.losses.close())

    def log(self,row,file):
        self.attempt(print,json.dumps(row),file=file,flush=True)

    def snapshot(self,*args):
        self.attempt(self.save_evidence,*args)

    def save_evidence(self,e,frame,out,display,data):
        folder = self.path/f"{e.frames:07d}_{self.phase}_{time_ns()}"
        folder.mkdir()
        images = {"raw":frame,"ar":out,"display":display,"debug":debug_view(frame,e,out)}
        if e.blocked is not None:
            images["mask"] = e.blocked
        if e.grid:
            images["rectified"] = e.grid.warp(frame)
        for name,image in images.items():
            if not cv.imwrite(str(folder/(name+".png")),image):
                raise OSError("Unable to save "+name)
        data.update(frame=e.frames,phase=self.phase,word_file=str(self.words),index=e.index,
                    candidates=len(e.grids),size=frame.shape[:2])
        write_json(folder/"solution.json",data)
        print("Captured",folder,flush=True)