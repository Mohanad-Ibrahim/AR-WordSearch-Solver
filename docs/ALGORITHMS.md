# How the algorithms work

Each section has the same parts: the problem, the idea, the steps, input and output, the mathematics, the OpenCV call with the values we pass, the reason for the choice, the limits and the source. Letters A, B, C mark the origin (see [LECTURE_TRACEABILITY.md](LECTURE_TRACEABILITY.md)): A lab notebook, B assignment, C external.

Open [results/example_2.jpg.debug.png](../results/example_2.jpg.debug.png) while reading. It shows every stage for one image.

Contents: [1 Preprocessing](#1-preprocessing) · [2 Segmentation](#2-segmentation-ink-and-paper) · [3 Contours](#3-contours-and-the-frame) · [4 Lattice](#4-lattice-detection) · [5 Perspective](#5-perspective-correction) · [6 Corners](#6-accurate-corners) · [7 Template matching](#7-template-matching) · [8 Character recognition](#8-character-recognition) · [9 Orientation](#9-orientation) · [10 Word search](#10-word-search) · [11 Voting and sharpness](#11-when-to-read-and-voting) · [12 Optical flow](#12-optical-flow) · [13 Coarse search](#13-coarse-search-before-the-flow) · [14 RANSAC and homography](#14-ransac-and-homography) · [15 ORB](#15-orb) · [16 Same page or not](#16-is-it-still-the-same-page) · [17 Recovery](#17-tracking-recovery) · [18 Occlusion](#18-occlusion) · [19 AR projection](#19-ar-projection)

---

## 1. Preprocessing

**Problem.** Camera pixels contain noise and three colour channels. The frame search needs neither.

**Idea.** Keep one brightness channel and average each pixel a little with its neighbours.

**Steps.** `gray` converts the image. `smooth` applies one filter before the frame search.

**Input and output.** BGR image in, 8-bit gray image of the same size out.

**Mathematics.** Gray = 0.114 B + 0.587 G + 0.299 R. The Gaussian weight of a neighbour at distance d is exp(−d² / 2σ²).

**OpenCV.** `cvtColor(image, COLOR_BGR2GRAY)`. `GaussianBlur(g, (3,3), 0.75)` is the default. The alternatives are `medianBlur(g, 3)` and `bilateralFilter(g, 5, 40, 4)`: diameter 5, 40 gray levels, 4 pixels.

**Why this one.** Measured in [preprocessing.csv](../results/preprocessing.csv). With Gaussian noise all filters kept 100% of the letters, and the Gaussian filter was the fastest (0.04 ms, bilateral 0.72 ms). With impulse noise the Gaussian filter had the lower PSNR (20.2 dB, median 25.1 dB) but read 100%, the median 99%, the bilateral 96%. A higher PSNR does not mean better reading: the median filter can remove the tail of a Q.

**Limits.** Blur is added, never removed. Strong impulse noise needs the median filter (`--filter median`).

**Source.** A: Lecture 1 §1.3, Lab 2 §3.1. B: T1 page 3 (bilateral and PSNR are named only there).

## 2. Segmentation: ink and paper

**Problem.** One global threshold fails when half of the paper lies in shadow: shaded paper can be darker than well-lit ink.

**Idea.** Compare each pixel with the brightness of the paper around it.

**Steps.**
1. For the frame search: adaptive threshold. A pixel is ink if it is more than 10 levels darker than the mean of its 35 × 35 neighbourhood.
2. For reading: a closing (dilation, then erosion) with a kernel of about half a cell removes all dark strokes. What remains is the paper brightness B. The image is divided by B, so shadow and light become equal. Otsu then finds one threshold.
3. `strip_lines` opens the mask with a very long thin kernel (a fifth of the page). Only printed lines survive, and these are deleted.

**Input and output.** Gray image in, mask out: 255 = ink, 0 = paper.

**Mathematics.** Normalized value N = 255 · I / B. Example: ink 40 on lit paper 200 gives 51. The same ink in shadow, 20 on 100, also gives 51. Otsu chooses the threshold t that maximizes w₀ w₁ (μ₀ − μ₁)², the separation of the two groups.

**OpenCV.** `adaptiveThreshold(g, 255, ADAPTIVE_THRESH_MEAN_C, THRESH_BINARY_INV, 35, 10)`. `morphologyEx(g, MORPH_CLOSE, ones(25,25))` for a cell of 48 pixels. `threshold(g, 0, 255, THRESH_BINARY_INV | THRESH_OTSU)`.

**Why this one.** On an uneven light ramp plain Otsu read 60% of the letters. Adaptive thresholds and the normalization read 100%.

**Limits.** A dark object larger than the kernel is taken for dark paper. Very dim images lose contrast.

**Source.** A: Lab 7 §1.1 and §1.2, Lab 2 §6.3 and §6.4. B: T1 page 3, T4 page 5.

## 3. Contours and the frame

**Problem.** Find the printed frame somewhere in the image, at any angle. The sheet of paper is also a quadrilateral, and a larger one.

**Idea.** Every closed outline that can be reduced to four corners is a candidate. The content decides later (section 4), not the size.

**Steps.** Reduce the image to at most 960 pixels width. Threshold. Find contours. Take the convex hull of each. Ignore small ones (under 1.2% of the image). Simplify to a polygon. Keep it if it has four corners, is convex and is not extremely narrow. Order the corners clockwise.

**Input and output.** Gray image in, list of four-corner candidates out.

**Mathematics.** Polygon simplification (Douglas–Peucker) replaces a piece of outline by a straight line if no point is farther away than ε = 1.8% of the perimeter. Corners are ordered by the angle atan2(y, x) around the centre, starting at the corner with the smallest x + y.

**OpenCV.** `findContours(mask, RETR_LIST, CHAIN_APPROX_SIMPLE)`, `convexHull`, `approxPolyDP(contour, 0.018 * perimeter, True)`, `isContourConvex`.

**Why this one.** The frame is one thick closed line, the ideal case for contours. The convex hull was added because the white DroidCam caption cuts notches into the frame.

**Limits.** The whole frame must be visible once. If it is interrupted widely, there is no closed outline.

**Source.** A: Lab 5 §4, Lab 7 §3 (area). B: T2 page 4 (convex quadrilaterals, regular content instead of the largest). C: the functions `convexHull` and `approxPolyDP`.

## 4. Lattice detection

**Problem.** Which candidate contains letters in regular rows and columns, and how many (8 to 16)?

**Idea.** Add up the ink in every pixel row. Letter rows give hills, gaps give valleys. The number of equal hills is the number of rows. The same for columns. This is the projection profile.

**Steps.**
1. Warp the candidate to 512 × 512 and remove printed lines.
2. Build the two profiles and smooth them.
3. Compare each profile with cosine waves of 8, 9, … 16 periods. The best wave gives the count.
4. Reject if a score is below 0.20.
5. Find connected components. At least 74% of the cells must contain one near the centre.

**Input and output.** Gray patch in. Rows, columns, profiles and a score out, or nothing. Nothing means "no grid" (required rejection).

**Mathematics.** score(n) = − Σ p[i] · cos(2π n (i + 0.5) / L) / Σ p[i]. The cosine is −1 at cell centres, so ink in the centres raises the score and ink on cell borders lowers it. Example: 512 pixels and n = 8 give a period of 64 pixels.

**OpenCV.** `warpPerspective`, `connectedComponentsWithStats`. The wave comparison is one NumPy matrix product.

**Why this one.** Counting peaks directly fails because letters such as M or H have two vertical strokes. A wave looks at the whole row.

**Limits.** Cells must have equal size. Patterns that look like letters in a regular grid can pass.

**Source.** B: T2 page 4 (projection profile, rejection, regular candidate). Connected components: T3 page 4.

## 5. Perspective correction

**Problem.** A tilted page looks like a trapezoid. Letters far away are smaller.

**Idea.** Four point pairs fix the mapping from one plane to another. Map the frame to a rectangle with square cells of 48 pixels.

**Steps.** Take the four ordered corners, compute H (camera to page) and its inverse (page to camera), sample the page.

**Input and output.** Full-resolution gray image and four corners in, flat page out, e.g. 480 × 480 for 10 × 10.

**Mathematics.** [x' y' w']ᵀ = H [x y 1]ᵀ and the point is (x'/w', y'/w'). H has nine numbers but the scale is free, so eight unknowns. Each point pair gives two equations, so four pairs are enough.

**OpenCV.** `getPerspectiveTransform(corners, rectangle)`, `warpPerspective(g, H, size)` with bilinear interpolation, `numpy.linalg.inv(H)`.

**Why this one.** It is exact for a flat page and needs only the corners.

**Limits.** A bent page is not a plane. Cells far away have few real pixels. Enlarging does not create detail.

**Source.** A: Lab 2 §1.2 and §1.2.2. B: T2 page 4.

## 6. Accurate corners

**Problem.** Corners from the reduced image can be several pixels off. A wrong corner shifts the cells near it.

**Three checks.**
1. `refine`: `cornerSubPix` with a window radius of about 4 reduced pixels, 25 iterations, tolerance 0.02. It finds the point q where all gradients around it are perpendicular to the direction to q: Σ ∇I(p)·(q − p) = 0. A move larger than the window is rejected.
2. `snap`: each side is sampled at 64 places across its width. The darkest pixel is the printed line. A robust line is fitted (`fitLine`, `DIST_HUBER`), and neighbouring lines are intersected. One finger or caption letter spoils a few samples, not the line. If a side has fewer than 32 good samples, the answer is "unknown".
3. `centred`: the letters must lie in the middle of their cells near each of the four corners. Below 40% the page is not read and the search starts again.

**Why the third check exists.** In the live test of 18 December one corner of a 16 × 16 page was 0.75 cells off. `snap` had answered "unknown" and the page was read anyway. The frame line ran through the cells and was read as J and I: 31 wrong letters. On all 59 genuine grids the check gives at least 0.60 for correct corners and 0.0 for that case.

**Limits.** If several corners are covered at the moment of reading, `centred` has too few letters and does not object.

**Source.** B: T2 page 4 (sub-pixel corners). C: `cornerSubPix`, `fitLine`. A: corner idea in Lab 6 §2.

## 7. Template matching

**Problem.** How similar are two small images, without being fooled by brightness?

**Idea.** Normalized cross-correlation (NCC). Subtract the mean of each image, divide by its length, multiply pixel by pixel and add up. 1 means equal, 0 unrelated, −1 inverted.

**Mathematics.** NCC = Σ (A − Ā)(B − B̄) / (‖A − Ā‖ · ‖B − B̄‖). If the light doubles the contrast of A, numerator and denominator both double, so NCC does not change. The sum of squared differences (SSD) would change.

**In our code.** `vectors` prepares each 28 × 28 letter once. Then all letters of the page times all 676 templates is one matrix product. This is the same formula as `TM_CCOEFF_NORMED` at a single position. The sliding version, `matchTemplate(..., TM_CCOEFF_NORMED)`, is used for the whole page in section 13.

**Why this one.** The assignment asks for template matching, and it needs no training.

**Limits.** Not invariant to rotation or size. Both are removed before: the page is upright and the letter is scaled.

**Source.** A: Lab 6 §6. B: T3 page 4.

## 8. Character recognition

**Problem.** Turn each cell into one of 26 letters, with a confidence and alternatives.

**Steps.**
1. `observe` cuts the mask into cells of 48 × 48 and removes a thin border.
2. `normalize` finds connected components and keeps the one that is large and central. It is scaled so that its longer side is 22 pixels and centred in 28 × 28.
3. `vectors` and `compare` correlate it with 676 templates: 26 letters, 13 font files (7 families), 2 sizes. The best font counts.
4. Shape penalties separate similar letters:

   | Property | Penalty | Separates |
   |---|---|---|
   | number of holes differs | 0.08 | B/P, D/O against C, A/H |
   | width / height differs | 0.08 × difference | I/L, M/N |
   | ink in the lower right corner differs | 0.24 × difference | Q/O, R/P |
   | only one has ink there | 0.07 | E/F, R/P |

5. `decode` returns the best letter, the three best candidates and the confidence.

**Input and output.** Flat page in, a cell map out with letter, confidence, three candidates and neighbours.

**Mathematics.** confidence = clip((best − 0.42) / 0.43, 0, 1) · min(1, (best − second) / 0.10). It is high only if the letter fits well **and** the second one is clearly worse. It is a rule, not a probability. Below 0.25 the letter is `?`.

**OpenCV.** `connectedComponentsWithStats`, `resize(..., INTER_AREA)`, `GaussianBlur((5,5), 0.85)`, `findContours(RETR_CCOMP)` for the holes.

**Result.** 1431 of 1431 letters on the ten supplied grids. Plain NCC without the shape penalties makes 8 errors (R/H, R/P, F/E, O/Q), listed in [errors.json](../results/errors.json) and explained in [TESTING.md](TESTING.md).

**Limits.** A letter broken into two parts loses one part. Blur closes holes. Handwriting and decorative fonts are outside the templates.

**Source.** A: Lab 6 §6, Lab 5 §4 (hierarchy). B: T3 page 4.

## 9. Orientation

**Problem.** The frame is square. After the warp the page may stand on its head. N, S, Z, H, O, X look the same after 180°.

**Steps.** Rotate the flat page by 0, 90, 180, 270 degrees. Read and search each version. Choose the one with the most words, and only for equal counts the one with the better mean score. If two are equal in both, draw nothing.

**Why this one.** Wrong orientations can have good letter scores but do not contain the words. The assignment demands this rule.

**Limits.** If no word of the list is on the page, only the letter score decides.

**Source.** A: Lecture 1 §3.4 (rotation by 90°). B: T3 page 4.

## 10. Word search

**Problem.** Find each word in eight directions, without inventing words.

**Steps.** For each word and each cell with its first letter, walk in each of the eight directions through the neighbour map and compare letter by letter. Stop at the first difference or at the border. If nothing was found, search again and allow a replacement:

* the word has at least 4 letters, with one replacement allowed, or two from 9 letters on,
* the cell has a confidence under 0.55,
* the wanted letter is among the three candidates with a score of at least 0.72, at most 0.055 behind the first,
* the mean score of the path is at least 0.82.

Such a word is drawn with dots and marked `?`.

**Example.** CAT at (2,2), (1,3), (0,4) has direction (−1, +1): up and right.

**Details.** LEVEL reads the same in both directions and is counted once, because a path and its reverse share one key. Words may cross and may occur several times.

**Cost.** Cells × 8 × word length. 16 × 16 cells and ten words took 1 ms. It runs only when the letters change.

**Result.** 114 of 114 present words, 0 false words for 10 absent ones. On all genuine captures there was no false word.

**Source.** B: T3 page 4 (search), page 5 (tolerant search).

## 11. When to read, and voting

**Problem.** A blurred frame gives wrong letters.

**Steps.** Read only if

* the page moved less than 0.18 cells since the last frame,
* the variance of the Laplacian is at least 35. The Laplacian is the second derivative. Sharp edges give large values, blur small ones,
* the smaller eigenvalue of the gradient matrix M is at least 0.027. Motion blur in one direction removes the gradients of that direction only. The Laplacian does not notice this, the smaller eigenvalue does,
* this holds for two frames in a row.

Then three frames vote. The 26 scores of each cell are averaged, minus 0.035 · (1 − share of votes). At least 88% of the votes must agree, otherwise the search starts again. Words are searched again only if a letter changed.

**Source.** B: T4 page 5 (blur, voting, no repeated search). A: Sobel (Lab 2 §4.1), matrix M (Lab 6 §2). C: Laplacian variance.

## 12. Optical flow

**Problem.** The page moves. Reading costs about 80 ms, detection 3 to 12 ms, and both need the whole frame in clear view. Following must be cheap and must work with a hand on the page.

**Idea.** Choose up to 180 strong corners on the page and find each of them in the next frame.

**Mathematics.** A point keeps its brightness: I(x, y, t) = I(x+u, y+v, t+1). For small steps this gives Iₓu + I_y v + I_t = 0. That is one equation with two unknowns, so all pixels of a 21 × 21 window are used together (least squares):

  [ΣIₓ² ΣIₓI_y; ΣIₓI_y ΣI_y²] · [u; v] = −[ΣIₓI_t; ΣI_yI_t]

The matrix is the matrix M of the Harris detector (Lab 6 §2). It can be inverted only at corners. That is why corners are chosen, not edges.

**Steps.**
1. Pyramid: first on an image 8 times smaller, then finer, so larger steps are found.
2. Forward and backward: follow the point to the new frame and back. If it lands more than 1.4 pixels from its start, discard it.
3. One homography for all points with RANSAC (section 14).

**OpenCV.** `goodFeaturesToTrack(part, 180, 0.018, distance)`, `calcOpticalFlowPyrLK(old, new, points, start, winSize=(21,21), maxLevel=3, flags=OPTFLOW_USE_INITIAL_FLOW)`.

**Why this one.** The assignment names it. Together with the coarse search it takes about 9 ms in the live sessions and is exact to less than a pixel.

**Limits.** Fast jumps, strong blur, reflections, and repeating patterns. A letter grid **is** a repeating pattern, therefore section 13.

**Source.** B: T4 page 5. C: Lucas and Kanade 1981, Bouguet 2000, Shi and Tomasi 1994. Related in the labs: Lab 6 §2 (matrix M), Lab 5 §3 (pyramid). Optical flow itself is **not** in the notebooks.

## 13. Coarse search before the flow

**Problem.** If the page jumps by more than half a cell, the flow finds the neighbouring letter. All points then agree on a wrong answer.

**Idea.** One letter occurs many times, but the arrangement of all letters occurs only once. Compare the whole page.

**Steps.** Reduce to a quarter. Subtract a strongly blurred version from a slightly blurred one (σ 3 and σ 9). This band-pass removes thin strokes, which change with zoom, and large areas such as a hand. Slide the old page over the new image (`matchTemplate`, `TM_CCOEFF_NORMED`) up to 224 pixels in each direction. The three best places and "no movement" are the possible starts. The flow takes the start where most points survive.

**Result.** In the synthetic fast-movement test, frames on target rose from 17% to 100%.

**Source.** A: Lab 6 §6 (template matching), Lab 4 §2 (low-pass, high-pass), Lab 6 §3 (difference of Gaussians).

## 14. RANSAC and homography

**Problem.** Some points are wrong: they sit on a hand or slipped. Least squares over all points would be pulled away.

**Idea.** Guess from few points, count the agreement, repeat, keep the best guess.

**Steps.** Choose 4 random pairs. Compute H. Count the points closer than 2.7 pixels to their prediction: the inliers. Repeat. Fit H to all inliers of the best guess.

**Mathematics.** If a share w of the points is right, four random ones are all right with probability w⁴. For w = 0.7 that is 0.24, so after 17 tries the chance of at least one good set is above 99%: 1 − (1 − 0.24)¹⁷.

**Then we check the answer.** At least 12 inliers and 50% agreement, residual at most 1.8 pixels, no folded outline, area change below factor 1.67, points spread over at least a quarter of the visible page. If one fails, the pose is "lost" and nothing is drawn.

**OpenCV.** `findHomography(page_points, image_points, RANSAC, 2.7)`.

**Important detail.** The points live on the **stored page**, not on the last frame. So errors do not add up from frame to frame.

**Source.** A: Lab 6 §7. B: T4 page 5.

## 15. ORB

**Problem.** The page was away and returns with a covered corner. No outline, and no last position for the flow.

**Idea.** Give many points a short code that survives rotation and find the same codes in the new image.

**Steps.** FAST finds corners in 7 pyramid levels. Each gets a direction and a 256-bit code of brightness comparisons. Codes are compared by the number of different bits (Hamming distance). A pair counts only if each is the best partner of the other, and the distance is below 64. The best 400 pairs go to a RANSAC variant that tries the best pairs first (PROSAC).

**OpenCV.** `ORB_create(nfeatures=900, scaleFactor=1.25, nlevels=7, fastThreshold=12)` on the stored page, 1800 features on the frame. `BFMatcher(NORM_HAMMING, crossCheck=True)`. `findHomography(..., USAC_PROSAC, 4.0, maxIters=3000, confidence=0.995)`.

**Why not the ratio test of the lab.** Letters repeat. The second-best partner is often equally good, so the ratio test rejects correct pairs. The cross-check and the geometry decide instead.

**Limits.** About 19 ms in the live sessions, so it runs only when the outline did not help.

**Source.** A: Lab 6 §4 and §7. B: T4 page 5. C: PROSAC.

## 16. Is it still the same page?

**Problem.** A sheet can be replaced at the same place. The flow would continue happily. And the flow can slip by one letter.

**Idea.** Compare the current flat page with the stored one, cell by cell, but only in what distinguishes letters.

**Steps.** Rectify to 24 pixels per cell. Normalize the paper brightness. Subtract the cell mean. Then subtract the **mean letter** of the page: all bold capitals are dark blobs in the middle, so different letters correlate up to 0.9 before this step. Correlate what remains. The average over all uncovered cells is the agreement.

**Decision.**

| Agreement | Meaning |
|---|---|
| ≥ 0.40 (≥ 0.58 if the reference had to be blurred) | same page |
| < 0.15 and at least 40% of the cells clearly legible | another page |
| else | unclear: keep the overlay for at most 4 frames and only if the page hardly moved |

Measured on genuine images: same page at least 0.47, another page at most 0.09, a slip by one letter at most 0.10.

**Blur is explained, not punished.** If the fit is bad, the stored page is blurred too (σ 0.8, 1.3, 2 or a motion streak) and compared again.

**Source.** A: Lab 6 §6 (correlation), Lab 6 §5 (`filter2D`). B: T4 page 5 (page replacement). C: removing the mean letter.

## 17. Tracking recovery

**Problem.** After a loss, continue without reading again.

**Order, cheapest first.**
1. `Engine.rescue`: register the stored page at the three positions of the coarse search. Same frame, a few ms.
2. `by_outline`: each four-corner outline in the image is compared with the stored pages in four rotations.
3. `by_features`: ORB.

A hit is accepted only if section 16 says "same page". Up to three solved pages are remembered. If instead a clear other puzzle is in the old place, three clear frames in total are needed before it is read. Until then nothing is drawn.

**Live result (18 December).** 16 of the 20 losses recovered within two seconds (0.17 to 1.40 s). The other four were longer absences or the end of the session.

**Source.** B: T4 page 5.

## 18. Occlusion

**Problem.** No line may be drawn over a hand or a pen. A shadow must not hide the line.

**Evidence per cell.**

| Evidence | How | Catches |
|---|---|---|
| Colour | share of R, G, B compared with the stored page | skin. A shadow changes brightness, not the shares |
| New dark ink | darker than the stored page by 70 levels after normalization | pen |
| Structure | correlation of the cell clearly below the other cells | any object |

A cell is hidden at once if the evidence is strong, otherwise after two frames. It returns after at most two clear frames. This stops flicker.

**Limits.** In dim light with a hard shadow 19% of the free area was hidden unnecessarily. A thin dark pen exactly on the black frame line cannot be told from the line.

**Source.** A: Lecture 1 §2.2, Lab 2 §6, Lab 6 §9. B: T4 page 5, T5 page 6.

## 19. AR projection

**Problem.** The line must look as if it were printed on the moving paper.

**Steps.**
1. `layer` draws once on a flat canvas: a thick line (0.64 of a cell) with round ends for every word, half transparent (129 of 255).
2. `project` bends this canvas with the **inverse** homography into the camera image, deletes covered cells and blends.
3. `Engine.move` smooths the pose: new corner weight = min(1, 0.3 + 0.35 · movement in pixels). A still page does not shake, a moving page is followed at once.

**Mathematics.** Result = P + (1 − α) · frame, with P = α · colour stored in advance (premultiplied). Example: red 240 over paper 100 with α = 0.5 gives 120 + 50 = 170. Warping P instead of the colour avoids dark edges.

**OpenCV.** `line(..., thickness, LINE_AA)`, `warpPerspective(overlay, inverse, size)`, `multiply`, `add`.

**Cost.** 3 to 6 ms. The canvas is redrawn only when the words change.

**Accuracy.** Mean corner error in the synthetic video 1.7 to 2.9 pixels, measured against the outer edge of the frame line. The corners lie on the middle of the line, which is 9% of a cell wide there. Most of the number is this difference.

**Source.** A: Lab 2 §1.2.2, Lab 6 §8 and §9. B: T5 pages 5 and 6.
