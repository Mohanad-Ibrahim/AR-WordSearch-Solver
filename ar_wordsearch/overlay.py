"""Premultiplied BGRA, clipped to the camera footprint during projection."""
import cv2 as cv
import numpy as np

OUTLINE = (187,225,86)


def palette(words):
    hsv = np.uint8([[[int(i*68.75)%180,195,245] for i,_ in enumerate(words)]])
    return {word:tuple(map(int,c)) for word,c in zip(words,cv.cvtColor(hsv,cv.COLOR_HSV2BGR)[0])}


def layer(solution):
    w,h = solution.grid.size
    out = np.zeros((h,w,4),np.uint8)
    colors = palette(solution.matches)
    if solution.ambiguous:
        return out
    cv.rectangle(out,(1,1),(w-2,h-2),(*OUTLINE,255),3)
    for word, matches in solution.matches.items():
        for match in matches:
            mask = np.zeros((h,w),np.uint8)
            width = round(solution.grid.cell*.64)
            if match.uncertain:
                for p in match.path:
                    cv.circle(mask,solution.cells[p].center,width//3,106,-1,cv.LINE_AA)
            else:
                cv.line(mask,solution.cells[match.start].center,
                        solution.cells[match.end].center,129,width,cv.LINE_AA)
            active = mask>0
            alpha = mask[active,None].astype(np.float32)/255
            out[active] = out[active]*(1-alpha)+np.float32((*colors[word],255))*alpha
    return out


def project(frame, grid, overlay, blocked=None):
    out = frame.copy()
    x,y,w,h = cv.boundingRect(grid.q)
    x1,y1 = max(0,x),max(0,y)
    x2,y2 = min(x+w,frame.shape[1]),min(y+h,frame.shape[0])
    if x2<=x1 or y2<=y1:
        return out
    if blocked is not None and cv.countNonZero(blocked):
        overlay = overlay.copy()
        overlay[cv.resize(blocked,grid.size,interpolation=cv.INTER_NEAREST)>0] = 0
    shift = np.array([[1,0,-x1],[0,1,-y1],[0,0,1]],float)
    warped = cv.warpPerspective(overlay,shift@grid.inverse,(x2-x1,y2-y1))
    roi = out[y1:y2,x1:x2]
    inv = cv.cvtColor(255-warped[:,:,3],cv.COLOR_GRAY2BGR)
    roi[:] = cv.add(cv.multiply(roi,inv,scale=1/255),warped[:,:,:3])
    return out