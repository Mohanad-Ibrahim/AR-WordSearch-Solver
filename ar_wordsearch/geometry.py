from dataclasses import dataclass, field
import cv2 as cv
import numpy as np


@dataclass(frozen=True)
class Config:
    cell: int = 48
    detection_width: int = 960
    threshold: str = "normalized"
    smoothing: str = "gaussian"
    enhanced: bool = True
    votes: int = 3
    min_sharpness: float = 35


# Academic reference:
# Lab 2, CV_Lab2_3_Filtering_and_Morphological_Operations.ipynb
#   section 1.2.2, cells 11/12: the four corners need one fixed order
# Assignment: T2 page 4, "Corners and Perspective Warp", fixed order under any rotation
# Purpose: sort by angle around the centre, start at the corner nearest the image origin.
def order(points: np.ndarray) -> np.ndarray:
    """Clockwise in image space. First corner is provisional until reading."""
    q = np.float32(points).reshape(4, 2)
    x, y = (q - q.mean(0)).T
    q = q[np.argsort(np.arctan2(y, x))]
    return np.roll(q, -q.sum(1).argmin(), axis=0)


# Academic reference:
# Lab 2, CV_Lab2_3_Filtering_and_Morphological_Operations.ipynb
#   section 1.2, cell 8: homogeneous coordinates and division by w
# Lab 6, CV_Lab6_Feature_Detection_and_Matching.ipynb
#   section 7, cell 86: perspectiveTransform
# Assignment: T2 page 4 and T5 page 5
# Purpose: move points between the camera image and the flat page.
def transform(points, H):
    return cv.perspectiveTransform(np.float32(points).reshape(-1, 1, 2), H).reshape(-1, 2)


def rectangle(w, h):
    return np.float32([[0, 0], [w-1, 0], [w-1, h-1], [0, h-1]])


# Academic reference:
# Lab 2, CV_Lab2_3_Filtering_and_Morphological_Operations.ipynb
#   section 1.2.2, cells 11/12: getPerspectiveTransform, warpPerspective
# Assignment: T2 page 4, keep the homography and its inverse
# Purpose: one object for the corners, the size, H (camera to page) and its inverse (page to camera).
@dataclass
class Grid:
    q: np.ndarray
    rows: int
    cols: int
    cell: int
    profiles: tuple = ()
    score: float = 0

    def __post_init__(self):
        self.size = self.cols*self.cell, self.rows*self.cell
        self.update(self.q)

    def update(self, q):
        self.q = np.float32(q)
        self.H = cv.getPerspectiveTransform(self.q, rectangle(*self.size))
        self.inverse = np.linalg.inv(self.H)

    def warp(self, frame):
        return cv.warpPerspective(frame, self.H, self.size)

    def rotated(self, k):
        r, c = (self.cols, self.rows) if k % 2 else (self.rows, self.cols)
        return Grid(np.roll(self.q, -k, axis=0), r, c, self.cell,
                    self.profiles[k % 2:] + self.profiles[:k % 2], self.score)


DIRECTIONS = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]


@dataclass
class Cell:
    row: int
    col: int
    rect: tuple
    center: tuple
    camera: tuple
    neighbors: dict = field(default_factory=dict)
    letter: str = "?"
    raw: float = 0
    confidence: float = 0
    top: tuple = ()
    flags: tuple = ()


def update_centers(cells, grid):
    points = transform([c.center for c in cells.values()], grid.inverse)
    for c, p in zip(cells.values(), points):
        c.camera = tuple(map(float, p))


# Academic reference:
# Not in the supplied labs.
# Outside the labs: plain indexing, described by the assignment.
# Assignment: T2 page 4, "Cell Map and Neighbors"
# Purpose: row, column, centre through the inverse matrix and up to eight neighbours per cell.
def cell_map(grid: Grid) -> dict:
    s = grid.cell
    cells = {}
    for i in range(grid.rows):
        for j in range(grid.cols):
            x, y = j*s, i*s
            cells[i, j] = Cell(i, j, (x, y, s, s), (x+s//2, y+s//2), ())
    for (i, j), c in cells.items():
        c.neighbors = {(a,b): (i+a,j+b) for a,b in DIRECTIONS if (i+a,j+b) in cells}
    update_centers(cells, grid)
    return cells