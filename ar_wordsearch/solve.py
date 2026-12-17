from dataclasses import dataclass
import numpy as np
from .reader import observe, decode, matrix
from .geometry import Grid, Config
from .words import search


@dataclass
class Solution:
    grid: Grid
    cells: dict
    matches: dict
    rotation: int
    ambiguous: bool
    quality: float


def vote(samples):
    """Combine the full 26-letter evidence with a small plurality bonus."""
    scores, raw = map(np.array,zip(*samples))
    winners = scores.argmax(2)
    support = (winners[:,:,None]==np.arange(scores.shape[-1])).mean(0)
    return scores.mean(0)-.035*(1-support), raw.mean(0), float(support.max(1).mean())


def orient(g, patch, words, cfg=Config()):
    options = []
    for k in range(4):
        grid = g.rotated(k)
        sample = observe(np.ascontiguousarray(np.rot90(patch,k)),grid,cfg)
        cells = decode(grid,*sample)
        matches = search(cells,words)
        confident = sum(any(not m.uncertain and np.mean([cells[p].raw for p in m.path])>.68
                            for m in paths) for paths in matches.values())
        quality = float(sample[0].max(1).mean())
        options.append((confident,quality,Solution(grid,cells,matches,90*k,False,quality),sample))
    options.sort(key=lambda t:t[:2],reverse=True)
    count,quality,solution,sample = options[0]
    solution.ambiguous = count==options[1][0] and quality-options[1][1]<.025
    return solution,sample


def stabilize(solution, samples, words):
    scores, raw, agreement = vote(samples)
    cells = decode(solution.grid,scores,raw)
    if matrix(cells)!=matrix(solution.cells):
        solution.matches = search(cells,words)
    solution.cells = cells
    solution.quality = float(scores.max(1).mean())
    return agreement
