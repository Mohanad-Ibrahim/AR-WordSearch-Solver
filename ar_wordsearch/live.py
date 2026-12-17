"""Local evidence for live validation only. Never reads a puzzle key."""
import json
from pathlib import Path
from time import time_ns
import cv2 as cv
from .view import debug_view
from .reader import matrix
from .source import load_words


def write_json(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data,indent=2),encoding="utf-8")
    temporary.replace(path)


class LiveSession:
    def __init__(self,root,words,source,index):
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
                   grids=len(e.grids),index=e.index,key=self.key)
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
        if e.frames%10==0 or e.state!=self.previous_state:
            row["spatial_std"] = cv.meanStdDev(frame[::8,::8])[1].ravel().tolist()
            self.attempt(write_json,self.path/"latest.json",row)
        self.previous_state = e.state
        if self.auto and self.streak==6:
            self.auto = False
            return True
        return False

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