# How the solver works

Use [the perspective debug sheet](../results/example_2.jpg.debug.png) while reading. The six lecture notebooks cover image operations, filtering and morphology, skeletons and frequency, interpolation and contours, feature matching, and motion. The project uses their OpenCV primitives and adds a periodic lattice score, character-specific measurements and a state machine.

## 1. Sampling, noise and thresholding

`preprocessing.gray` converts BGR to approximate luminance 0.114B+0.587G+0.299R. `smooth` offers four choices. No filter preserves all strokes and all noise. The default 3×3 Gaussian with σ=0.75 averages neighbors with weights proportional to exp(−distance²/(2σ²)). It reduces small random variations cheaply but spreads edges. A median chooses the middle ordered sample, so [12,13,255] yields 13. It rejects impulse noise but can erase a one-pixel tail. The bilateral filter multiplies the spatial Gaussian by exp(−intensity difference²/(2σColor²)), here diameter 5, σColor 40 and σSpace 4. It preserves contrasting edges at greater cost. An extreme impulse can look like an edge and survive.

`ink` returns white foreground ink on black. Otsu chooses t maximizing w₀w₁(μ₀−μ₁)² for the two histogram classes. A global t fails if shaded paper is darker than a well-lit stroke. Adaptive mean tests against neighborhood mean minus 10. Adaptive Gaussian weights the center more. For mean 150 a pixel at 120 becomes foreground. The detector uses a 35-pixel neighborhood on the reduced view. Small windows can lose the middle of thick strokes.

The default reader uses grayscale closing, dilation then erosion, to fill dark strokes and estimate local background B. It thresholds 255·I/max(B,1) with Otsu. A gray value of 80 on background 160 becomes about 128. A shadow boundary or a dark object wider than the kernel breaks this model. `strip_lines` opens the binary mask with long horizontal and vertical kernels, each one fifth of the corresponding dimension. Erosion keeps locations where the kernel fits, dilation restores extent. A small expansion of this line mask removes antialiased edges. Removing lines through the letters themselves can destroy ink. The reader avoids opening the letters indiscriminately.

For noise experiments MSE is the mean squared pixel error and PSNR = 10 log₁₀(255²/MSE). MSE 100 gives 28.13 dB. High PSNR need not preserve a distinguishing stroke. The impulse experiment gave median 25.11 dB and 99% letters versus Gaussian 20.20 dB and 100%. `experiments.evaluate.blur` rotates a normalized line kernel before convolution to simulate exposure during constant motion.

## 2. Finding a lattice

`detector.detect` reduces the longest side to at most 960 with area interpolation. `findContours(RETR_LIST, CHAIN_APPROX_SIMPLE)` includes inner frames even if the sheet has a stronger boundary. Douglas–Peucker approximation replaces a polyline segment with its chord if deviations are below 1.8% of the perimeter. Retain four corners, convexity, adequate area and side ratios. A convex quadrilateral has consistent turn signs. Very oblique or incomplete frames can fail these bounds.

`geometry.order` sorts by polar angle around the centroid. `refine` uses `cornerSubPix` on full-resolution grayscale. Locally a gradient is normal to an edge. At sample p the true corner q approximately satisfies ∇I(p)·(q−p)=0. The iterative least-squares intersection uses a scale-dependent window, at most 25 iterations and 0.02 px tolerance. Avoid borders and reject large adjustments. Parallel edges alone cannot constrain both coordinates.

For a planar grid, [u,v,1]ᵀ is proportional to H[x,y,1]ᵀ. With h₃₃ fixed to 1, u=(h₁₁x+h₁₂y+h₁₃)/(h₃₁x+h₃₂y+1), similarly for v. Four corner pairs supply eight equations for eight parameters. `getPerspectiveTransform` estimates H. `warpPerspective` samples the source through the inverse mapping to avoid holes. Bilinear interpolation at fractional position (a,b) weights four neighbors by (1−a)(1−b), a(1−b), (1−a)b and ab. Halfway between values 0,40,80,120 gives 60. A bent page violates planarity. Magnifying a 12-pixel cell does not add detail.

`lattice` probes a 512² patch, removes lines and trims a margin. Sum ink over columns to get one value per row and over rows for the column profile. `period` smooths the profile p with a Gaussian and evaluates n=8…16.

```text
score(n) = −Σ p[i] cos(2πn(i+0.5)/length) / Σ p[i]
```

For n=10 the expected first peak is near 25.6 and first internal valley near 51.2. The cosine rewards broad central peaks and penalizes boundaries. Two narrow strokes of M can contribute to one period. Both scores must reach 0.20. Plausible connected components must occupy 74% of distinct expected bins with centroids within 0.23 pitch of the center. Some size variation is required to reject repeated identical marks. Highly uniform type or a wide margin can fail. The final warp uses square cells. `cell_map` stores the eight offsets except (0,0) and omits any destination outside the map.

## 3. Reading letters and deciding orientation

`reader.observe` masks the grid, removes rules and trims a shallow cell margin. `normalize` labels connected components and ranks by area discounted by centroid distance from the cell center. The largest useful component is cropped, scaled proportionally to fit 22×22, then centered in 28×28. A 4×20 stem becomes approximately 4×22. Broken strokes and touching neighbors remain difficult. `experiments.templates` renders 26 glyphs each for 13 local faces across seven families and two sizes, then uses the same normalization. The archive has 676 references. See `variants` in the NPZ. These are fixed rendered images.

`vectors` applies mild Gaussian smoothing to soften pixel misregistration. Subtract the mean from each flattened glyph and divide by its L2 length. The dot product is normalized cross-correlation, Σ(A−Ā)(B−B̄)/(‖A−Ā‖‖B−B̄‖). A positive linear brightness change preserves the correlation absent clipping. Centering absorbs translation. Substantial rotations need actual rotated pixels. A batched matrix product replaced a slower cv.gemm call on this host.

`features` counts holes larger than six pixels with RETR_CCOMP hierarchy, measures width/height and occupancy t of the lower-right 8×8 sample. `compare` subtracts 0.08 for differing hole counts, 0.08 times absolute aspect-ratio difference, 0.24 times |Δt| and 0.07 if only one t exceeds 0.055. Holes distinguish B from P, the tail helps distinguish Q from O and R from P. Low resolution can close holes or shift a tail. This is a soft penalty. For each letter keep the best adjusted score over all faces and sizes. The top three represent distinct letters. `raw` is the maximum unadjusted NCC for the selected letter.

`decode` forms a heuristic confidence from clip((best−0.42)/0.43,0,1) times min(1,gap/0.10). A best score 0.85 and runner-up 0.83 give confidence 0.2. This is an ambiguity indicator, never a calibrated probability. Scores below 0.68 or gaps below 0.045 raise flags. A score at most 0.25 yields '?'.

`solve.orient` rotates pixels through four quarter turns. Rank by the number of targets with exact occurrences whose mean raw cell score exceeds 0.68, then mean adjusted winning score. With equal counts a quality gap below 0.025 is ambiguous. Symmetric characters can look valid upside down. No overlay is drawn on a tie.

## 4. Searching

`words.search` follows a fixed neighbor offset from each possible start. For CAT at (2,2),(1,3),(0,4) the direction is (−1,+1). A missing neighbor terminates that path. The smaller of a path tuple and its reverse is a geometric key, so ABA is counted once per line. All distinct paths survive, including crossings. Worst-case work is O(8·rows·cols·sum of word lengths).

Exact paths take priority. For a tentative path require length ≥4, at most one mismatch or two for length ≥9, confidence below 0.55 at changed positions, a stored alternative score ≥0.72 within 0.055 of the leader, and mean path score ≥0.82. COLD with uncertain L and strong R could yield a dotted CORD. The grid remains COLD. Exact reads can still be wrong if the primary letters are wrong.

## 5. Video and tracking

`Engine.read` checks mean corner displacement against 0.18 cell pitch, Laplacian variance against 35 and weakest directional detail against 0.027. The Laplacian approximates Ixx+Iyy. Strong edges raise its variance, and noise may do so too. `directional_detail` computes the smaller eigenvalue of the mean Sobel gradient outer product divided by intensity variance at fixed pitch. A horizontal smear can preserve strong changes along y and erase changes along x. The smaller eigenvalue reveals this asymmetry.

`solve.vote` averages the per-letter scores and subtracts 0.035(1−support), where support is the fraction of frames with this winner. Two votes out of three incur 0.0117 penalty. The mean plurality fraction gates stability. Persistent errors can win unanimously.

`Tracker.step` starts with Shi–Tomasi corners, whose local gradient matrix has two substantial eigenvalues. The minimum spacing scales with grid area. Lucas–Kanade assumes nearby pixels share displacement and brightness is locally constant. Taylor expansion gives Ix·u+Iy·v≈−It. Solve least squares over 21×21 windows from coarse to fine across pyramid levels 3…0. Track backward too. Round-trip distance must stay under 1.4 pixels. Fast motion, low texture and specular reflections break the assumptions.

RANSAC repeatedly fits four-point homographies and counts correspondences within 2.7 pixels. Require 12 inliers, at least 64% of round-trip survivors, broad convex hull coverage, RMS ≤1.8 px and plausible area, corners and displacement. For four residual lengths 1,1,1,3 RMS is √3. This statistic is internal. The benchmark separately compares all four corners to the synthetic generator's geometry.

Once a puzzle is solved, its points live on the stored rectified page, so they never age and never need a new corner search. Every new pose is corrected by `Puzzle.refine`: a small LK registration of the stored page to the current view, limited to 10 of 24 pixels, so it cannot move to the next letter. Smoothing gives the new pose weight min(1, 0.3+0.35·motion in pixels). A still page is steadied, a moving page is followed without lag. The measured pose is kept apart from the smoothed one that is drawn.

## 6. Occlusion and projection

`Reference.view` compares the current rectified page with the stored one at 24 pixels per cell and answers three separate questions, because each needs different evidence.

* **Is the view merely poor?** The paper brightness is estimated by a 19×19 morphological closing (Lab 3) and divided out, so a shadow edge disappears instead of looking like ink. Blur is explained, not counted against the page: the reference is blurred with σ 0.8, 1.3 and 2, or smeared along the measured motion, and the best fit is kept. One common shift of the whole page, at most 3 pixels, absorbs a small pose error (`settle`).
* **Is something lying on the page?** Colour without brightness, after cancelling the white balance, changes under skin (0.08–0.19) and hardly under a shadow (≤0.02). New dark ink on paper marks a pen. A cell whose structure fails while most cells fit is covered too. Single letters may move up to 2 pixels for bent paper (`wander`), only for this decision.
* **Which puzzle is it?** Each cell's normalized pattern minus the average letter of its own page. Bold capitals all look like a dark blob, so plain correlation between different letters reaches 0.9. What is left after removing the average letter is specific to the letter. Both sides lose their own average, so an unrelated page scores about 0 whether sharp or blurred. Covered cells do not vote.

The verdict is *same* when the mean agreement reaches 0.40, or 0.58 when a blurred reference was needed. It is *different* only when at least 40% of the cells show clear letters and the agreement stays below 0.15. Everything else is *unclear*. A covered cell is hidden at once when the evidence is strong, otherwise after two looks, and shown again after at most two clear looks. That prevents flicker without hiding real objects late.

`overlay.layer` draws rounded strokes of width about 0.64 pitch with alpha 129/255. Overlap uses source-over composition. Store premultiplied color P=αC and α together. For a second stroke, Pnew=α₂C₂+(1−α₂)Pold. `project` zeroes covered pixels in a copy, warps all four channels through the inverse grid homography into the camera bounding box and adds P+(1−α)·frame. Red 240 over gray 100 at half opacity gives red 170. Premultiplication avoids dark fringes during interpolation. The legend uses the same palette as the line layer.

## Stabilization revision, 18 December 2026

**Problem.** The physical test of 17 December showed that a pose error of only 3–5 pixels made the old check hide letters or declare "content changed", one blurred sighting was taken for a new puzzle and read again, the stored page was captured while the phone moved, and losses caused spikes of up to 274 ms.

| Step | Code | Why this method |
|---|---|---|
| Identity apart from occlusion | `occlusion.Reference.view` | See section 6. A wrong page or a slip by one cell scores ≤0.10 on genuine pixels, the right page ≥0.47 even blurred or 7 px off. |
| Evidence over frames | `Engine.judge`, `unfamiliar`, `recognise` | One unclear frame keeps the overlay only if the flow is sound and the page moved less than half a cell since the last confirmed pose, at most four frames. A new puzzle needs one clear contradiction where the old page was and two more in LOCK. A sharp page that shares letters with the old one by chance gives only weak evidence: eight sightings, then sixteen more in LOCK. |
| Rescue before search | `Engine.rescue` | When flow fails, the stored page is registered at the coarse-search positions first. That costs a few milliseconds instead of a full detection. |
| Better reference | `detector.snap`, `Engine.improve` | Straight lines fitted (Huber) to the darkest pixels across each printed side give the corners. A clearly sharper view (+10%) or one where the stored corners are 5% of a cell off replaces the stored page, but only if it agrees with the old one. Corners come from the printed frame, not from the old reference, so errors cannot add up. When the view is sharper, its letters are read once more and kept if the template scores are higher. |
| Identical frames | `Engine.seen_before`, `app.run` | A sample of every 36th row is compared first. A repeat returns the last result and the panel is not drawn again. |
| Loss records | `live.LossRecorder` | One JPEG strip (three tracked images, the failed one and the recovered one) and one JSON line with the reason and the evidence. At most 40 strips per session, about 100 kB each (4 MB). `--no-loss-images` keeps only the text. |

## Tracking revision

**Problem.** A letter grid is a repeating texture. When the page moves more than about half a cell between two frames, Lucas–Kanade finds a similar stroke in the neighbouring letter. The points then disagree, or all slip by one cell and still fit one homography. DroidCam makes the jumps larger. The driver returns 30 frames per second, yet 39–48% of them repeat the previous image.

| Step | Code | Why this method |
|---|---|---|
| Repeated frame | `Engine.process` | Identical pixels carry no movement. Return the last output. |
| Coarse jump | `tracker.shrink`, `coarse_shifts` | `matchTemplate` (Lab 6) on a quarter-size frame. One letter repeats, the arrangement of all letters does not. A difference of two Gaussians removes thin strokes, which stop matching after a small zoom, and large blobs such as a hand. |
| Alternatives | `Tracker.step` | Zoom and rotation weaken the peak. Three peaks and "no movement" are tried until half of the points agree. |
| Fine motion | `Tracker.flow` | Pyramidal LK starts from the coarse jump, so only a small remainder is left. Round trip under 1.4 px, then RANSAC for one plane. |
| Verification | `Reference.view` | Subtract the average letter from each cell. What is left is specific to the letter, so a slip by one cell or another puzzle scores near zero. Expected motion blur is applied to the reference first. |
| Recovery | `memory.by_outline`, `by_features` | Four corners give the pose directly. ORB (Lab 6) works if a corner is hidden. `USAC_PROSAC` is RANSAC that samples the best matches first. It took 8 ms instead of 75 ms and found the page as often. |

**Detection under the caption.** White DroidCam text cuts notches into the printed frame, so its contour is no longer a quadrilateral. `convexHull` closes the notches. The size-variation limit that rejects printed dots dropped from .025 to .015 because capitals of similar size were rejected too.
