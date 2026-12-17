"""Normalize glyphs, then compare zero-mean unit vectors by dot product."""
from functools import lru_cache
from pathlib import Path
from string import ascii_uppercase as ABC
import cv2 as cv
import numpy as np
from .preprocessing import ink, strip_lines
from .geometry import Grid, cell_map, Config

BANK = Path(__file__).resolve().parents[1]/"assets/templates/fonts.npz"


def normalize(tile):
    _, labels, stats, centers = cv.connectedComponentsWithStats(tile)
    canvas = np.zeros((28,28),np.uint8)
    if len(stats) < 2:
        return canvas
    # Prefer central connected ink over isolated fragments of the frame.
    distance = np.linalg.norm(centers[1:]/tile.shape[::-1]-.5,axis=1)
    # Curved borders can survive line removal and cross an entire edge tile.
    # A full-span strip is unlikely to be the letter if a separate glyph fits.
    spans = (stats[1:,2:4] >= tile.shape[::-1]).any(axis=1)
    weights = stats[1:,4] * np.maximum(.12, 1-1.6*distance)
    weights[spans] *= .03
    label = 1 + np.argmax(weights)
    x,y,w,h,area = stats[label]
    if area < 4:
        return canvas
    part = np.uint8(labels[y:y+h,x:x+w]==label)*255
    scale = 22/max(w,h)
    a,b = max(1,round(w*scale)), max(1,round(h*scale))
    i,j = (28-b)//2,(28-a)//2
    canvas[i:i+b,j:j+a] = cv.resize(part,(a,b),interpolation=cv.INTER_AREA)
    return canvas


def features(glyph):
    binary = np.uint8(glyph > 127)
    x,y,w,h = cv.boundingRect(binary)
    contours, hierarchy = cv.findContours(binary,cv.RETR_CCOMP,cv.CHAIN_APPROX_SIMPLE)
    holes = sum(1 for i,c in enumerate(contours)
                if hierarchy.reshape(-1,4)[i,3]>=0 and cv.contourArea(c)>6)
    return holes, w/max(1,h), binary[18:26,18:26].mean()


def vectors(images):
    a = np.array([cv.GaussianBlur(im,(5,5),.85) for im in images],np.float32).reshape(len(images),-1)
    a -= a.mean(1,keepdims=True)
    return a / np.maximum(1,np.linalg.norm(a,axis=1,keepdims=True))


@lru_cache(maxsize=1)
def templates():
    data = np.load(BANK)["glyphs"].reshape(-1,28,28)
    return vectors(data), np.float32([features(t) for t in data])


def compare(glyphs, enhanced=True):
    bank, shapes = templates()
    raw = vectors(glyphs) @ bank.T
    scores = raw
    if enhanced:
        props = np.float32([features(t) for t in glyphs])
        holes, ratio, tail = np.abs(props[:,None,:]-shapes).transpose(2,0,1)
        scores = raw - .08*np.minimum(holes,1) - .08*ratio - .24*tail
        # A missing lower-right stroke separates F/E and P/R even in serif fonts.
        scores -= .07*((props[:,None,2] > .055) != (shapes[None,:,2] > .055))
    # Each font contributes one row of A-Z. Keep the best font per letter.
    reduced = scores.reshape(len(glyphs),-1,26).max(1)
    return reduced, raw.reshape(len(glyphs),-1,26).max(1)


def observe(patch, grid: Grid, cfg=Config()):
    s = grid.cell
    mask = strip_lines(ink(patch,cfg.threshold,(s//2)|1))
    pad = max(2,round(s*.04))
    tiles = mask.reshape(grid.rows,s,grid.cols,s).transpose(0,2,1,3)
    glyphs = [normalize(t[pad:-pad,pad:-pad]) for t in tiles.reshape(-1,s,s)]
    return compare(glyphs,cfg.enhanced)


def decode(grid, scores, raw):
    cells = cell_map(grid)
    for cell, row, correlations in zip(cells.values(),scores,raw):
        best = np.argsort(-row)[:3]
        cell.top = tuple((ABC[i],float(row[i])) for i in best)
        cell.raw = float(correlations[best[0]])
        lead = cell.top[0][1]
        gap = lead-cell.top[1][1]
        cell.letter = cell.top[0][0] if lead>.25 else "?"
        cell.confidence = max(0.,min(1.,(lead-.42)/.43))*min(1.,gap/.10)
        cell.flags = tuple(name for name,flag in (("weak",lead<.68),("close",gap<.045)) if flag)
    return cells


def matrix(cells):
    rows = {}
    for c in cells.values():
        rows[c.row] = rows.get(c.row,"")+c.letter
    return list(rows.values())


