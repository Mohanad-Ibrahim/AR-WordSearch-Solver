"""Run from the root with python -m experiments.evaluate."""
import csv
import json
from pathlib import Path
from string import ascii_uppercase as ABC
from time import perf_counter
import numpy as np
import cv2 as cv
from .truth import cases
from .synthetic import board,pose,scene,WORDS
from ar_wordsearch.detector import detect
from ar_wordsearch.geometry import Config,Grid,rectangle
from ar_wordsearch.reader import observe,decode,matrix
from ar_wordsearch.solve import orient
from ar_wordsearch.overlay import project,layer
from ar_wordsearch.preprocessing import gray,smooth,ink

OUT = Path("results")


def table(name,rows):
    with (OUT/name).open("w",newline="",encoding="utf8") as file:
        writer = csv.DictWriter(file,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def accuracy(truth,pred):
    return sum(a==b for a,b in zip("".join(truth),"".join(pred)))/len("".join(truth))


def supplied():
    rows,errors = [],[]
    confusion = {mode:np.zeros((26,27),int) for mode in ("ncc","enhanced")}
    for name,f,index,truth,words,missing in cases():
        grids = sorted(detect(f),key=lambda g:g.q[:,0].mean())
        g = grids[index]
        sol,(enhanced,raw) = orient(g,g.warp(gray(f)),words)
        cv.imwrite(str(OUT/(name+".jpg")),project(f,sol.grid,layer(sol)))
        expected = set(words)-set(missing)
        actual = {w for w,m in sol.matches.items() if m}
        row = dict(name=name,grids=len(grids),rows=g.rows,cols=g.cols,rotation=sol.rotation,
                   cells=len(sol.cells),tp=len(actual&expected),fp=len(actual-expected),
                   fn=len(expected-actual),tn=len(missing)-len(actual-expected))
        for mode,scores in zip(confusion,(raw,enhanced)):
            cells = decode(sol.grid,scores,raw)
            row[mode] = accuracy(truth,matrix(cells))
            for (r,c),cell in cells.items():
                target = truth[r][c]
                confusion[mode][ABC.index(target),(ABC+"?").index(cell.letter)] += 1
                if target!=cell.letter:
                    errors.append(dict(name=name,method=mode,r=r,c=c,truth=target,read=cell.letter,
                                       candidates=cell.top))
        rows.append(row)
    for mode,counts in confusion.items():
        table(mode+"_confusion.csv",[dict(actual=ch,**dict(zip(ABC+"?",line))) for ch,line in zip(ABC,counts)])
    table("supplied.csv",rows)
    (OUT/"errors.json").write_text(json.dumps(errors,indent=2))
    print({k:sum(r[k] for r in rows) for k in ("cells","tp","fp","fn","tn")},len(errors),"errors")


def blur(im,n,angle):
    kernel = np.zeros((n,n),np.float32)
    kernel[n//2] = 1
    kernel = cv.warpAffine(kernel,cv.getRotationMatrix2D((n//2,n//2),angle,1),(n,n))
    return cv.filter2D(im,-1,kernel/kernel.sum())


def preprocess():
    rng = np.random.default_rng(108)
    source,truth = board()
    clean = cv.resize(gray(source),(360,360),interpolation=cv.INTER_AREA)
    grid = Grid(rectangle(360,360),10,10,36)
    noise = rng.random(clean.shape)
    salt = clean.copy()
    salt[noise<.03],salt[noise>.97] = 0,255
    gaussian = np.uint8(np.clip(clean+rng.normal(0,36,clean.shape),0,255))
    shadow = np.uint8(clean*np.linspace(.22,1.,360))
    rows = []
    def evaluate(group,mode,image,fn,threshold="normalized"):
        start = perf_counter()
        for _ in range(30):
            output = fn(image)
        ms = (perf_counter()-start)*1000/30
        test = image if group=="illumination" else output
        scores,raw = observe(test,grid,Config(cell=36,threshold=threshold))
        rows.append(dict(group=group,method=mode,ms=round(ms,4),
                    psnr_db=round(cv.PSNR(clean,test),2) if group!="illumination" else "",
                    accuracy=accuracy(truth,matrix(decode(grid,scores,raw)))))
    for label,image in [("Gaussian",gaussian),("Impulse",salt)]:
        for mode in ("none","gaussian","median","bilateral"):
            evaluate(label,mode,image,lambda g:smooth(g,mode))
    for mode in ("otsu","mean","adaptive","normalized"):
        evaluate("illumination",mode,shadow,lambda g:ink(g,mode,19),mode)
    for angle in (0,45,90):
        for size in (3,7,11,15):
            evaluate(f"blur {angle} deg",str(size)+" px",clean,lambda g:blur(g,size,angle))
    table("preprocessing.csv",rows)
    chart = np.full((820,970,3), (41,30,20),np.uint8)
    def label(value,x,y,color=(241,236,230)):
        cv.putText(chart,str(value),(x,y),cv.FONT_HERSHEY_SIMPLEX,.54,color,1,cv.LINE_AA)
    for x,title in zip((22,185,334,695,834),("Distortion","Method","Correct letters","Time (ms)","PSNR (dB)")):
        label(title,x,37,(184,230,110))
    for i,r in enumerate(rows):
        y = 77+30*i
        label(r["group"] if i%4==0 else "",22,y)
        label(r["method"],185,y)
        cv.rectangle(chart,(334,y-12),(334+int(270*r["accuracy"]),y),(182,208,74),-1)
        label(f'{r["accuracy"]:.0%}',617,y)
        label(r["ms"],695,y)
        label(r["psnr_db"],834,y)
    cv.imwrite("results/comparison.png",chart)


def robustness():
    rows = []
    def trial(kind,value,pair,q,modify=lambda f:f):
        source,truth = pair
        f = modify(scene(source,q))
        grids = detect(f)
        row = dict(test=kind,value=value,detected=int(bool(grids)),dimension=0,orientation=0,
                   accuracy=0,words=0,fp=0,mean_corner_px=None)
        if grids:
            g = grids[0]
            sol,_ = orient(g,g.warp(gray(f)),WORDS)
            error = np.linalg.norm(sol.grid.q-q,axis=1).mean()
            row.update(dimension=int(g.rows==g.cols==len(truth)),orientation=int(error<15 and not sol.ambiguous),
                       accuracy=round(accuracy(truth,matrix(sol.cells)),4),
                       words=sum(bool(sol.matches[w]) for w in WORDS[:-1]),
                       fp=int(bool(sol.matches[WORDS[-1]])),mean_corner_px=round(float(error),3))
        rows.append(row)
    for angle in [0,30,45,61,90,132,180,225,270,315,351]:
        trial("rotation",angle,board(),pose(angle=angle))
    for tilt in (15,30,40,50,55,60,65,70):
        trial("tilt",tilt,board(),pose(tilt=tilt))
    for pitch in (9,12,14,16,18,20,24,28,32,36,44):
        trial("pitch",pitch,board(),pose(side=10*pitch))
    for n,font in [(8,"georgia"),(11,"tahomabd"),(13,"trebuc"),(16,"cambriaB")]:
        trial("held-out",font,board(n,font,708+n),pose(side=520,angle=12))
    trial("lines",1,board(lines=True),pose(angle=17))
    rng = np.random.default_rng(73)
    trial("illumination","gradient",board(),pose(),lambda a:np.uint8(a*np.linspace(.18,1.,1280)[None,:,None]))
    trial("noise","Gaussian",board(),pose(),lambda a:np.uint8(np.clip(a+rng.normal(0,20,a.shape),0,255)))
    def impulse(a):
        u = rng.random(a.shape[:2])
        a[u<.01],a[u>.99] = 0,255
        return a
    trial("noise","impulse",board(),pose(),impulse)
    for size in (5,11,17):
        trial("blur",size,board(),pose(),lambda a:blur(a,size,45))
    table("robustness.csv",rows)


if __name__=="__main__":
    supplied()
    preprocess()
    robustness()