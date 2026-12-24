# Where every technique comes from

Classes: **A** taught in a supplied notebook. **B** named or required by the assignment. **C** external classical technique or engineering detail. Many rows are A and B at once.

How to read a reference: `Lab 6 §7, cells 85/86` means section 7 of the Lab 6 notebook, cells number 85 (text) and 86 (code). **The number is the position of the cell in the file, counted from 0. It is not the execution count `In [n]`.** For the most important code cells the execution count is listed below the notebook table.

`python -m unittest tests.test_references` opens the notebooks and checks every reference in this table and in the source comments: the file, the section heading, the cell and the named OpenCV functions.

| Short name | File | Title inside the notebook |
|---|---|---|
| Lecture 1 | lecture1_computer_vision.ipynb (folder CV_Lab2) | Lecture 1: Introduction & Basic Operations |
| Lab 2 | CV_Lab2_3_Filtering_and_Morphological_Operations.ipynb | Lab 2 (Ex: Lectures 2 & 3) |
| Lab 4 | CV_Lab4_Skeleton_and_Frequency_Filters.ipynb | Lab 4: Skeleton and Frequency Filters |
| Lab 5 | CV_Lab5_Interpolation_Pyramids_Contours_and_Hough.ipynb | Lab 5: Interpolation, Inpainting, Pyramids, Contours, Hough |
| Lab 6 | CV_Lab6_Feature_Detection_and_Matching.ipynb | Lab 6: Feature Detection and Matching |
| Lab 7 | CV_Lab7_Segmentation_Background_Subtraction_and_Motion.ipynb | Lab 7: Segmentation, Background Subtraction, Motion |

Execution counts stored in the files: Lecture 1 cell 8 = In [4], cell 18 = In [9]. Lab 2 cell 12 = In [6], the other Lab 2 cells named here have none. Lab 5 cell 20 = In [16], cell 26 = In [43]. Lab 6 cell 43 = In [21], cell 72 = In [36], cell 86 = In [43], cell 100 = In [50]. Lab 7 cell 4 = In [2], cell 10 = In [6], cell 20 = In [15], cell 25 = In [21].

The lecture slides themselves were not supplied. Nothing here claims what the slides contain. Assignment pages refer to `references/CV_Final_Project_AR_WordSearch_Description.pdf`.

## Techniques found in the notebooks

| Technique | Class | Lecture or lab | Exact section and cell | Assignment | Source file | Function | Practical purpose | Verification |
|---|---|---|---|---|---|---|---|---|
| Grayscale conversion | A, B | Lecture 1 | Lecture 1 §1.3, cells 7/8 (cvtColor, COLOR_BGR2GRAY) | T1 p.3 | preprocessing.py | gray | One brightness channel for every later stage | Tests, live |
| Reading images | A, B | Lecture 1 | Lecture 1 §1.1, cells 3/4 (imread) | T1 p.3 | source.py | VideoSource | Image folders as a source | Tests |
| Video capture loop | A, B | Lab 7 | Lab 7 §2, cell 20 (VideoCapture, waitKey) | T1 p.3 | source.py, app.py | VideoSource, run | Camera and video files | Tests, live |
| Resizing with area averaging | A, B | Lecture 1 | Lecture 1 §3.1, cells 17/18 (INTER_AREA), Lab 5 §1, cells 3/4 (INTER_LINEAR) | T1 p.3 | detector.py, reader.py | detect, normalize | Search on a reduced copy, unify letter size | Tests, live |
| Gaussian and median filter | A, B | Lab 2 | Lab 2 §3.1, cells 18/19 (GaussianBlur, medianBlur) | T1 p.3 | preprocessing.py | smooth | Noise reduction, compared by PSNR | results/preprocessing.csv |
| Adaptive threshold | A, B | Lab 7 | Lab 7 §1.1, cells 3/4 (adaptiveThreshold, ADAPTIVE_THRESH_MEAN_C) | T1 p.3 | preprocessing.py | ink | Find the frame under uneven light | results/preprocessing.csv |
| Otsu threshold | A, B | Lab 7 | Lab 7 §1.2, cells 9/10 (THRESH_OTSU) | T1 p.3 | preprocessing.py | ink | Split ink and paper after normalization | results/preprocessing.csv |
| Closing | A, B | Lab 2 | Lab 2 §6.4, cells 44/45 (MORPH_CLOSE) | T4 p.5 background normalization | preprocessing.py, occlusion.py | ink, contrast | Estimate the paper brightness, cancel shadows | Tests, genuine shadow capture |
| Opening | A | Lab 2 | Lab 2 §6.3, cells 41/42 (MORPH_OPEN) | T2 p.4 | preprocessing.py | strip_lines | Keep only long lines, then remove them | Tests |
| Dilation | A | Lab 2 | Lab 2 §6.1, cells 35/36 (dilate) | T2 p.4 | preprocessing.py, occlusion.py | strip_lines, Reference.paint | Widen line and object masks | Tests |
| Erosion | A | Lab 2 | Lab 2 §6.2, cells 38/39 (erode) | T5 p.6 | occlusion.py | Reference.foreign | Tolerate one pixel of offset around stored ink | Tests |
| Contours | A, B | Lab 5 | Lab 5 §4, cells 25/26 (findContours) | T2 p.4 | detector.py | detect | Outline of the printed frame | Tests, live |
| Contour area | A | Lab 7 | Lab 7 §3, cell 25 (contourArea) | T2 p.4 | detector.py | detect | Ignore small shapes | Tests |
| Contour hierarchy | A, B | Lab 5 | Lab 5 §4, cell 25 (RETR_TREE keeps the parent) | T3 p.4 holes | reader.py | features | A hole is a contour inside a letter | Confusion matrix |
| Perspective correction | A, B | Lab 2 | Lab 2 §1.2.2, cells 11/12 (getPerspectiveTransform, warpPerspective) | T2 p.4 | geometry.py | Grid, Grid.warp | Flat page with square cells | Tests, live |
| Homography and homogeneous points | A, B | Lab 2 | Lab 2 §1.2, cell 8 (3 x 3 matrix, division by w), Lab 6 §7, cell 86 (perspectiveTransform) | T2 p.4, T5 p.5 | geometry.py | transform | Move points between page and camera | Tests |
| Rotation by 90 degrees | A, B | Lecture 1 | Lecture 1 §3.4, cells 23/24 (three standard rotations) | T3 p.4 | solve.py | orient | Four reading directions | Robustness table |
| Template matching, NCC | A, B | Lab 6 | Lab 6 §6, cells 71/72 (matchTemplate, TM_CCOEFF_NORMED, minMaxLoc) | T3 p.4 | reader.py | vectors, compare | Compare a letter with stored letters | 1431 / 1431 printed letters |
| Template matching on the whole page | A | Lab 6 | Lab 6 §6, cells 71/72 (matchTemplate, TM_CCOEFF_NORMED) | T4 p.5 | tracker.py, occlusion.py | coarse_shifts, Reference.settle | First guess of a fast movement | Benchmark, live |
| Low-pass and high-pass filtering | A | Lab 4 | Lab 4 §2.2 and 2.3, cells 17/23 (low-pass, high-pass) | T4 p.5 | tracker.py | shrink | Band-pass image, here built in the spatial domain | Benchmark |
| Difference of Gaussians | A | Lab 6 | Lab 6 §3, cell 28 (inside SIFT) | T4 p.5 | tracker.py | shrink | The same idea for the page layout | Benchmark |
| Corners as features | A | Lab 6 | Lab 6 §1, cell 8 (flat, edge, corner), Lab 6 §2, cells 14/15 (cornerHarris) | T4 p.5 | tracker.py | points_in | Background for Shi-Tomasi corners | Tests |
| Image pyramid | A | Lab 5 | Lab 5 §3, cells 19/20 (pyrDown) | T4 p.5 | tracker.py | Tracker.flow | calcOpticalFlowPyrLK works coarse to fine | Benchmark |
| ORB | A, B | Lab 6 | Lab 6 §4, cells 42/43 (ORB_create) | T4 p.5 | memory.py | by_features | Find a page whose outline is hidden | Tests, live |
| Matching descriptors | A | Lab 6 | Lab 6 §7, cells 85/86 (BFMatcher, NORM_HAMMING) | T4 p.5 | memory.py | by_features | Nearest ORB code | Tests |
| RANSAC homography | A, B | Lab 6 | Lab 6 §7, cells 85/86 (findHomography, RANSAC) | T4 p.5 | tracker.py | register, Tracker.flow | One plane for all points, reject outliers | Benchmark, live |
| Sobel gradient | A | Lab 2 | Lab 2 §4.1, cells 25/26 (Sobel) | T4 p.5 | engine.py, memory.py | directional_detail, clearness | Measure blur | Tests |
| Gradient matrix M | A | Lab 6 | Lab 6 §2, cell 14 (matrix of gradient products) | T4 p.5 | engine.py | directional_detail | Blur in one direction lowers one eigenvalue | Tests |
| Own convolution kernel | A | Lab 6 | Lab 6 §5, cell 57 (filter2D) | T1 p.3, T4 p.5 | occlusion.py | streak | Imitate motion blur | Tests |
| Colour without brightness | A | Lecture 1 | Lecture 1 §2.2, cells 15/16 (COLOR_BGR2HSV) | T4 p.5 | occlusion.py | tone | Skin has another colour, a shadow has not | Genuine captures |
| HSV palette | A, B | Lecture 1 | Lecture 1 §2.2, cells 15/16 (COLOR_BGR2HSV) | T5 p.5 | overlay.py | palette | A different colour per word | Render |
| Blending | A, B | Lab 6 | Lab 6 §8, cells 99/100 (addWeighted) | T5 p.5 | overlay.py, view.py | project, status_bar | Half-transparent lines and bar | Tests |
| Masks | A, B | Lab 6 | Lab 6 §9, cells 113/114 (bitwise_and) | T5 p.6 | overlay.py | project | No line over a hand | Tests, genuine captures |
| Inverse homography | A, B | Lab 2 | Lab 2 §1.2.2, cells 11/12 (warpPerspective) | T5 p.5 | overlay.py | project | Draw on the moving page | Corner error in timing.json |
| Flip | A, B | Lecture 1 | Lecture 1 §3.5, cells 25/26 (flip) | T5 p.5 | view.py | dashboard | `--mirror` | Test |

## Techniques that are in no supplied notebook

A text search of all 314 cells found none of the following names. Where the assignment names the technique (B), its use is expected. The rest (C) is classical, has no learned parameters and serves a required step.

| Technique | Class | Where it is named | Source file | Function | Why it is needed | Allowed because | Verification |
|---|---|---|---|---|---|---|---|
| Lucas–Kanade optical flow (`calcOpticalFlowPyrLK`) | B | T4 p.5, item 2 | tracker.py | Tracker.flow, register | Follow the page without new detection | Named by the assignment | Benchmark, live |
| Bilateral filter, PSNR | B | T1 p.3, item 2 | preprocessing.py, experiments/evaluate.py | smooth, preprocess | Required comparison | Named by the assignment | preprocessing.csv |
| Synthetic motion blur | B | T1 p.3, item 2 | experiments/evaluate.py | blur | Required test | Named by the assignment | preprocessing.csv |
| Projection profile | B | T2 p.4, item 3 | detector.py | period, lattice | Count rows and columns | Named by the assignment | 10 / 10 supplied grids |
| Sub-pixel corners (`cornerSubPix`) | B, C | T2 p.4, item 2 asks for the precision | detector.py | refine | Accurate corners | The precision is required, the function is our choice | timing.json |
| Convex quadrilateral (`convexHull`, `approxPolyDP`) | B, C | T2 p.4, item 1 asks for the shape | detector.py | detect | Reduce an outline to four corners | The shape is required, the function is our choice | Tests |
| Connected components (`connectedComponentsWithStats`) | B | T3 p.4, item 1 | reader.py, detector.py | normalize, lattice, centred | Separate one letter | Named by the assignment | 1431 / 1431 letters |
| Background normalization | B | T4 p.5, item 5 | preprocessing.py, occlusion.py | ink, contrast | Shadows | Named by the assignment, built from closing (Lab 2) | Genuine shadow capture |
| Voting over frames | B | T4 p.5, item 3 | solve.py | vote | Stable letters | Named by the assignment | Tests |
| Pose smoothing | B | T5 p.5, item 2 | engine.py | Engine.move | No jitter | Named by the assignment | Replay |
| State machine | B | T4 p.5, item 1 | engine.py | Engine.process | Decide what runs in each frame | Named by the assignment | Tests, live |
| Eight-direction and tolerant search | B | T3 p.4, item 4, and p.5, item 5 | words.py | search | Find words | Specified by the assignment | Tests |
| Shi–Tomasi corners (`goodFeaturesToTrack`) | C | Shi and Tomasi, 1994 | tracker.py | points_in | Points that LK can follow. Close relative of Harris (Lab 6 §2, cell 14) | Not learned, usual companion of LK | Benchmark |
| Forward–backward check | C | Kalal, Mikolajczyk, Matas, 2010 | tracker.py | Tracker.flow | Discard points that do not return | Simple geometry | Benchmark |
| PROSAC (`USAC_PROSAC`) | C | Chum and Matas, 2005 | memory.py | by_features | RANSAC (Lab 6) that tries the best matches first, 8 ms instead of 75 ms | Variant of the named RANSAC | Tests |
| Cross-check of matches | C | OpenCV `BFMatcher` | memory.py | by_features | Letters repeat, so the ratio test of Lab 6 removes good matches | Simple rule | Tests |
| Robust line fit (`fitLine`, Huber) | C | Huber, 1964 | detector.py | snap | Corners from whole frame sides | Least squares | Tests |
| Variance of the Laplacian | C | Common focus measure | engine.py | Engine.read | Do not read blurred frames (T4 p.5, item 3) | Simple statistic | Tests |
| Mean letter removal | C | Own step | occlusion.py | distinctive, agreement | Tell one puzzle from another | Subtraction and correlation | Genuine captures |
| Premultiplied alpha | C | Porter and Duff, 1984 | overlay.py | layer, project | No dark edges after warping | Compositing | Test |

## Course techniques that are not used

| Technique | Where | Why not |
|---|---|---|
| Histogram equalization | Lab 2 §2.2, cells 15/16 (equalizeHist) | It changes the whole image with one curve. A shadow is local, so the division by the closed image works better. |
| Canny | Lab 2 §4.2, cells 27/28 (Canny) | It gives open edge pieces. The detector needs closed outlines. |
| Skeleton | Lab 4 §1, cells 3/6 (repeated erosion and opening) | Letters of different fonts have unstable skeletons. |
| Fourier filtering | Lab 4 §2.1, cells 13/14 (np.fft) | Two small Gaussian filters give the needed band-pass faster. |
| Inpainting | Lab 5 §2, cells 11/12 (inpaint) | It invents pixels. Covered letters must stay unknown. |
| Hough transform | Lab 5 §5, cells 33/34 (HoughCircles) | Paper is slightly bent and the frame is one contour. Contours are simpler and faster. |
| SIFT | Lab 6 §3, cells 28/29 (SIFT_create) | Slower than ORB, and the assignment names ORB. |
| HOG | Lab 6 §5, cells 56/57 (filter2D) | It usually feeds a trained classifier, which is forbidden. |
| K-means | Lab 7 §1.3, cells 14/15 (kmeans) | Ink and paper are separated by a threshold. Clustering is also close to machine learning. |
| Background subtraction | Lab 7 §2, cells 19/20 (createBackgroundSubtractorMOG2) | It needs a fixed camera. Here the page and the phone move. |
| Frame differencing | Lab 7 §3, cells 24/25 (absdiff) | It shows that something moved, not where the page is. |

## Compliance result

* Runtime imports are the Python standard library, `cv2` and `numpy`. `experiments/templates.py`, `experiments/unseen.py` and some tests also use Pillow to render fonts. The application does not, so Pillow is listed only in `requirements-dev.txt`.
* No neural network, no trained classifier (kNN, SVM), no pre-trained model, no OCR engine and no `cv.dnn` or `cv.ml` call.
* `assets/templates/fonts.npz` holds 676 rendered letter images (13 Windows font files, 2 sizes). The assignment asks for exactly that (T3 p.4: templates A–Z in at least four fonts). Nothing is trained on it.
* No puzzle name, answer or key occurs in the package. The answer keys are read only by `experiments/truth.py` and `experiments/snapshots.py`.
* Techniques of class C do not replace a required technique. LK with RANSAC and ORB are both present although the assignment asks for one of them.
* No mandatory compliance problem is open.
