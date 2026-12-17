import cv2 as cv
import numpy as np


def gray(image):
    return cv.cvtColor(image, cv.COLOR_BGR2GRAY) if image.ndim == 3 else image


def smooth(g, kind):
    return {"none": lambda: g, "gaussian": lambda: cv.GaussianBlur(g, (3,3), .75),
            "median": lambda: cv.medianBlur(g, 3),
            "bilateral": lambda: cv.bilateralFilter(g, 5, 40, 4)}[kind]()


def ink(g, kind="normalized", block=35):
    if kind == "normalized":
        # Close dark strokes to estimate the local white page.
        kernel = np.ones((block, block), np.uint8)
        background = cv.morphologyEx(g, cv.MORPH_CLOSE, kernel)
        g = cv.divide(g, np.maximum(background, 1), scale=255)
        kind = "otsu"
    if kind == "otsu":
        return cv.threshold(g, 0, 255, cv.THRESH_BINARY_INV | cv.THRESH_OTSU)[1]
    method = {"mean": cv.ADAPTIVE_THRESH_MEAN_C, "adaptive": cv.ADAPTIVE_THRESH_GAUSSIAN_C}[kind]
    return cv.adaptiveThreshold(g, 255, method, cv.THRESH_BINARY_INV, block, 10)


def strip_lines(mask):
    result = mask.copy()
    for h, w in [(1, mask.shape[1]//5), (mask.shape[0]//5, 1)]:
        line = cv.morphologyEx(mask, cv.MORPH_OPEN, np.ones((h,w),np.uint8))
        result[cv.dilate(line, np.ones((3,3), np.uint8)) > 0] = 0
    return result