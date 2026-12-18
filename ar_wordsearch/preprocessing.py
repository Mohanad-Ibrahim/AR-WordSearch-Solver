import cv2 as cv
import numpy as np


# Academic reference:
# Lecture 1, lecture1_computer_vision.ipynb
#   section 1.3, cells 7/8: cvtColor, COLOR_BGR2GRAY
# Assignment: T1 page 3, preprocessing
# Purpose: one brightness channel for every later stage.
def gray(image):
    return cv.cvtColor(image, cv.COLOR_BGR2GRAY) if image.ndim == 3 else image


# Academic reference:
# Lab 2, CV_Lab2_3_Filtering_and_Morphological_Operations.ipynb
#   section 3.1, cells 18/19: GaussianBlur, medianBlur
# Outside the labs: the bilateral filter is named by the assignment, not taught in a notebook.
# Assignment: T1 page 3, "Noise and Blur" asks to compare Gaussian, median and bilateral
# Purpose: reduce sensor noise before thresholding.
def smooth(g, kind):
    return {"none": lambda: g, "gaussian": lambda: cv.GaussianBlur(g, (3,3), .75),
            "median": lambda: cv.medianBlur(g, 3),
            "bilateral": lambda: cv.bilateralFilter(g, 5, 40, 4)}[kind]()


# Academic reference:
# Lab 2, CV_Lab2_3_Filtering_and_Morphological_Operations.ipynb
#   section 6.4, cells 44/45: closing, MORPH_CLOSE
# Lab 7, CV_Lab7_Segmentation_Background_Subtraction_and_Motion.ipynb
#   section 1.1, cells 3/4: adaptiveThreshold, mean and Gaussian
# Lab 7, CV_Lab7_Segmentation_Background_Subtraction_and_Motion.ipynb
#   section 1.2, cells 9/10: Otsu threshold, THRESH_OTSU
# Assignment: T1 page 3 (Otsu and adaptive), T4 page 5 (background normalization)
# Purpose: separate ink from paper under uneven light. The closing removes the dark strokes,
#   what remains is the local paper brightness, and the division cancels the shadow.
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


# Academic reference:
# Lab 2, CV_Lab2_3_Filtering_and_Morphological_Operations.ipynb
#   section 6.3, cells 41/42: opening, MORPH_OPEN
# Lab 2, CV_Lab2_3_Filtering_and_Morphological_Operations.ipynb
#   section 6.1, cells 35/36: dilate
# Assignment: T2 page 4 (rows and columns), T3 page 4 (separate the letter)
# Purpose: a long thin kernel keeps only printed lines, which are then removed from the ink.
def strip_lines(mask):
    result = mask.copy()
    for h, w in [(1, mask.shape[1]//5), (mask.shape[0]//5, 1)]:
        line = cv.morphologyEx(mask, cv.MORPH_OPEN, np.ones((h,w),np.uint8))
        result[cv.dilate(line, np.ones((3,3), np.uint8)) > 0] = 0
    return result