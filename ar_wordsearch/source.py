from pathlib import Path
from time import perf_counter
import cv2 as cv

IMAGES = {".png",".jpg",".jpeg",".bmp",".webp",".tiff",".tif"}


def load_words(path):
    lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    words = [s.strip() for s in lines if s.strip()]
    if not words or any(not w.isascii() or not w.isalpha() for w in words):
        raise ValueError("Expected one English A-Z word per line in "+str(path))
    return list(dict.fromkeys(w.upper() for w in words))


# Academic reference:
# Lab 7, CV_Lab7_Segmentation_Background_Subtraction_and_Motion.ipynb
#   section 2, cell 20: VideoCapture
# Lecture 1, lecture1_computer_vision.ipynb
#   section 1.1, cells 3/4: imread
# Assignment: T1 page 3, one class for camera, video file and image folder
# Purpose: the engine never knows where a frame comes from.
class VideoSource:
    def __init__(self,source: str,backend='auto',width=1280,height=720,fps=30):
        self.capture_ms = 0.
        self.cap = None
        self.camera = source.isdecimal()
        path = Path(source)
        self.still = not self.camera and (path.is_dir() or path.suffix.lower() in IMAGES)
        if not self.camera and not path.exists():
            raise ValueError(f"Source does not exist: {source}")
        if self.still:
            self.files = sorted(f for f in path.iterdir() if f.suffix.lower() in IMAGES) if path.is_dir() else [path]
            if not self.files:
                raise ValueError(f"No supported images in {path}")
            self.fps = 0
        else:
            if self.camera and backend != "auto":
                api = {"msmf":cv.CAP_MSMF,"dshow":cv.CAP_DSHOW}[backend]
                self.cap = cv.VideoCapture(int(source),api)
            else:
                self.cap = cv.VideoCapture(int(source) if self.camera else source)
            if not self.cap.isOpened():
                self.cap.release()
                raise ValueError(f"Cannot open camera or video {source}. Check permissions, index or codec.")
            if self.camera:
                try:
                    self.cap.set(cv.CAP_PROP_FRAME_WIDTH,width)
                    self.cap.set(cv.CAP_PROP_FRAME_HEIGHT,height)
                    self.cap.set(cv.CAP_PROP_FPS,fps)
                except cv.error:
                    self.cap.release()
                    raise
            self.fps = self.cap.get(cv.CAP_PROP_FPS) or 30

    def __iter__(self):
        if self.still:
            for path in self.files:
                frame = cv.imread(str(path))
                if frame is None:
                    raise ValueError(f"Cannot decode image {path}")
                yield path.name,frame
            return
        i = 0
        while True:
            start = perf_counter()
            ok,frame = self.cap.read()
            self.capture_ms = 1000*(perf_counter()-start)
            if not ok:
                if self.camera or not i or i+1<self.cap.get(cv.CAP_PROP_FRAME_COUNT):
                    raise ValueError(f"Capture or decoding failed at frame {i}")
                return
            yield f"frame_{i:05d}",frame
            i += 1

    def __enter__(self):
        return self

    def __exit__(self,*args):
        if self.cap is not None:
            self.cap.release()
