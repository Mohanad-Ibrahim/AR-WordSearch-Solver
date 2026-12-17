"""Geometry and text here are independent of detector and search code."""
from functools import lru_cache
import cv2 as cv
import numpy as np
from PIL import Image,ImageFont,ImageDraw


@lru_cache
def board(n=10,font="arialbd",seed=401,lines=False):
    rng = np.random.default_rng(seed)
    chars = rng.choice(list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"),(n,n))
    for r,word in enumerate(["RIVER","CLOUD","SUNSET","TRAIL","LAKE"]):
        start = rng.integers(n-len(word)+1)
        chars[2*r if n>=9 else r,start:start+len(word)] = list(word[::(-1)**r])
    page = Image.new("RGB",(n*80+1,n*80+1),"white")
    draw = ImageDraw.Draw(page)
    face = ImageFont.truetype("C:/Windows/Fonts/"+font+".ttf",49)
    for i,j in np.ndindex(n,n):
        if lines:
            draw.rectangle((80*j,80*i,80*j+80,80*i+80),outline="black",width=2)
        draw.text((80*j+40,80*i+40),chars[i,j],font=face,anchor="mm",fill="black")
    draw.rectangle((0,0,n*80,n*80),outline="black",width=7)
    return np.asarray(page).copy(),["".join(row) for row in chars]


WORDS = ["RIVER","CLOUD","SUNSET","TRAIL","LAKE","IMPOSSIBLEWORD"]


def pose(side=460, angle=0, tilt=0,offset=(0,0)):
    # Pinhole projection of a square rotated about Y, then about the optical axis.
    u,v = np.float32([[-1,-1],[1,-1],[1,1],[-1,1]]).T*side/2
    a,t = np.deg2rad([angle,tilt])
    z = 1+u*np.sin(t)/1050
    x,y = u*np.cos(t)/z,v/z
    return np.float32(np.column_stack((x*np.cos(a)-y*np.sin(a),x*np.sin(a)+y*np.cos(a)))
                      + np.array([640,360])+offset)


def scene(board,q):
    h,w = board.shape[:2]
    src = np.float32([[0,0],[w-1,0],[w-1,h-1],[0,h-1]])
    return cv.warpPerspective(board,cv.getPerspectiveTransform(src,q),(1280,720),
                              borderValue=(242,242,242))


def occlude(frame,kind):
    out = frame.copy()
    mask = np.zeros(frame.shape[:2],np.uint8)
    color = (106,155,204)
    if kind=="hand":
        cv.rectangle(mask,(525,245),(754,474),255,-1)
    if kind=="finger":
        cv.line(mask,(640,650),(640,330),255,52)
    if kind=="pen":
        cv.line(mask,(455,505),(788,210),255,11)
        color = (37,37,37)
    out[mask>0] = color
    return out,mask


def sequence(i):
    t = max(i-6,0)
    q = pose(460+26*np.sin(t/20),14*np.sin(t/25),16*np.sin(t/32),
             (60*np.sin(t/22),22*np.sin(t/17)))
    return scene(board()[0],q),q