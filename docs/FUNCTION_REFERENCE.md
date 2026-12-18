# Function reference

Every function that matters for understanding the program, in the order of the pipeline. Small helpers such as `write_json`, `tiles` or `text` are left out. Signatures and callers were taken from the source by a script, and `tests/test_references.py` fails if a function listed here no longer exists.

"Reference" names the notebook cell (position counted from 0) or says that the technique is not in the labs. Full table: [LECTURE_TRACEABILITY.md](LECTURE_TRACEABILITY.md). Explanations: [ALGORITHMS.md](ALGORITHMS.md).

## Program and loop (app.py)

### `app.py` · `main()`

Reads the command line and starts `run`. An unusable source or word file ends with a short message.

- **Parameters:** command line options
- **Returns:** nothing
- **Called by:** `__main__`
- **Why:** One command starts everything (T5 p.6).

### `app.py` · `run(args)`

The main loop: take a frame, call the engine, draw the display, write the log, react to keys.

- **Parameters:** `args`: parsed options
- **Returns:** nothing
- **Called by:** `app.main`
- **Why:** T1 p.3 asks for one loop with rate, stage times, pause, exit and snapshot.
- **Algorithm and reference:** Lab 7 §2, cell 20
- **OpenCV:** `namedWindow(WINDOW_NORMAL)`, `imshow`, `waitKey(1)` for a camera

### `app.py` · `report(e)`

Collects state, matrix, words, cells and corners for the JSON file.

- **Parameters:** `e`: engine
- **Returns:** dictionary
- **Called by:** `app.run`
- **Why:** Deliverable: results as JSON or CSV (p.8).

## Frames and words (source.py)

### `source.py` · `load_words(path)`

Reads one word per line, removes blanks and duplicates, makes capitals.

- **Parameters:** `path`: text file
- **Returns:** list of words
- **Called by:** `app.run`, `live.LiveSession.execute`
- **Why:** Words come only from the file. Anything except A–Z is an error.

### `source.py` · `VideoSource(source: str, backend='auto', width=1280, height=720, fps=30)`

Same interface for a camera index, a video file, an image or a folder. Iterating gives `(name, frame)`.

- **Parameters:** source, backend, size, rate
- **Returns:** iterator and context manager
- **Called by:** `app.run`, `experiments`
- **Why:** T1 p.3: one class for all sources.
- **Algorithm and reference:** Lab 7 §2, cell 20. Lecture 1 §1.1, cell 4
- **OpenCV:** `VideoCapture(index, CAP_MSMF)`, `set(CAP_PROP_FRAME_WIDTH, 1280)`, `imread`

## Coordinates and cells (geometry.py)

### `geometry.py` · `Config`

Fixed settings of one run.

- **Parameters:** cell 48, detection_width 960, votes 3, min_sharpness 35
- **Returns:** frozen dataclass
- **Called by:** `app.run`, `detector.detect`, `engine.Engine.__init__`, `reader.observe`, `solve.orient`
- **Why:** All limits of the reader in one place.

### `geometry.py` · `order(points: np.ndarray)`

Sorts four corners clockwise, starting at the one nearest the image origin.

- **Parameters:** `points`: 4 × 2
- **Returns:** 4 × 2 array
- **Called by:** `detector.detect`
- **Why:** A fixed order is required for the warp (T2 p.4).
- **Algorithm and reference:** Angles around the centre

### `geometry.py` · `transform(points, H)`

Moves points with a homography.

- **Parameters:** points, 3 × 3 matrix
- **Returns:** n × 2 array
- **Called by:** `engine.Engine.smear`, `geometry.update_centers`, `memory.Puzzle.refine`, `memory.by_features`, `occlusion.cells_in_view`, `tracker.Tracker.place`
- **Why:** Connects page and camera coordinates.
- **Algorithm and reference:** Lab 2 §1.2, cell 8. Lab 6 §7, cell 86
- **OpenCV:** `perspectiveTransform`

### `geometry.py` · `rectangle(w, h)`

Corners of an upright rectangle.

- **Parameters:** width, height
- **Returns:** 4 × 2 array
- **Called by:** `detector.centred`, `detector.detect`, `geometry.Grid.update`, `memory.Puzzle.learn`, `memory.Puzzle.refine`, `memory.by_features`
- **Why:** Target of every warp.

### `geometry.py` · `Grid`

One grid: corners, rows, columns, `H` and `inverse`.

- **Parameters:** q, rows, cols, cell, profiles, score
- **Returns:** dataclass
- **Called by:** `detector.detect`, `geometry.Grid.rotated`
- **Why:** T2 p.4 asks to keep the homography and its inverse.
- **Algorithm and reference:** Lab 2 §1.2.2, cells 11/12
- **OpenCV:** `getPerspectiveTransform`

### `geometry.py` · `Grid.update(q)`

Sets new corners and recomputes both matrices.

- **Parameters:** `q`: corners
- **Returns:** nothing
- **Called by:** `geometry.Grid.__post_init__`, `engine.Engine.move`, `engine.Engine.read`, `engine.Engine.store`, `engine.Engine.resume`
- **Why:** Called in every tracked frame.
- **Algorithm and reference:** Lab 2 §1.2.2, cell 12
- **OpenCV:** `getPerspectiveTransform`

### `geometry.py` · `Grid.warp(frame)`

Cuts the flat page out of an image.

- **Parameters:** image
- **Returns:** image of `cols·cell` × `rows·cell`
- **Called by:** `engine.Engine.read_still`, `engine.Engine.improve`, `engine.Engine.read`, `live.LiveSession.save_evidence`, `view.debug_view`
- **Why:** Letters are read on the flat page.
- **Algorithm and reference:** Lab 2 §1.2.2, cell 12
- **OpenCV:** `warpPerspective`, bilinear

### `geometry.py` · `Grid.rotated(k)`

The same grid read from another side.

- **Parameters:** `k`: quarter turns
- **Returns:** Grid
- **Called by:** `solve.orient`
- **Why:** Needed for the orientation.

### `geometry.py` · `Cell`

One cell: position, centres, neighbours, letter, confidence, candidates.

- **Parameters:** fields
- **Returns:** dataclass
- **Called by:** `geometry.cell_map`
- **Why:** The neighbour map of T2 p.4.

### `geometry.py` · `cell_map(grid: Grid)`

Creates all cells with centres and up to eight neighbours.

- **Parameters:** Grid
- **Returns:** dictionary `(row, col) → Cell`
- **Called by:** `reader.decode`
- **Why:** Search and drawing use it (T2 p.4).
- **Algorithm and reference:** Plain indexing

### `geometry.py` · `update_centers(cells, grid)`

Recomputes the camera position of every centre.

- **Parameters:** cells, grid
- **Returns:** nothing
- **Called by:** `engine.Engine.accept`, `engine.Engine.correct`, `engine.Engine.resume`, `geometry.cell_map`
- **Why:** The page moved.
- **Algorithm and reference:** Inverse homography

## Pixels (preprocessing.py)

### `preprocessing.py` · `gray(image)`

Colour to brightness.

- **Parameters:** image
- **Returns:** gray image
- **Called by:** `detector.detect`, `engine.Engine.process`, `memory.Puzzle.learn`, `memory.Puzzle.refine`, `occlusion.contrast`, `occlusion.Reference.foreign`
- **Why:** First step of every stage.
- **Algorithm and reference:** Lecture 1 §1.3, cells 7/8
- **OpenCV:** `cvtColor(COLOR_BGR2GRAY)`

### `preprocessing.py` · `smooth(g, kind)`

One of four noise filters.

- **Parameters:** gray image, name
- **Returns:** gray image
- **Called by:** `detector.detect`
- **Why:** T1 p.3 asks for the comparison.
- **Algorithm and reference:** Lab 2 §3.1, cells 18/19. Bilateral: assignment
- **OpenCV:** `GaussianBlur((3,3), .75)`, `medianBlur(3)`, `bilateralFilter(5, 40, 4)`

### `preprocessing.py` · `ink(g, kind='normalized', block=35)`

Separates ink (255) and paper (0).

- **Parameters:** gray image, method, block 35
- **Returns:** mask
- **Called by:** `detector.lattice`, `detector.centred`, `detector.detect`, `reader.observe`
- **Why:** Works in shadow.
- **Algorithm and reference:** Lab 7 §1.1 and §1.2. Closing: Lab 2 §6.4
- **OpenCV:** `morphologyEx(MORPH_CLOSE)`, `divide(scale=255)`, `threshold(THRESH_OTSU)`, `adaptiveThreshold(block, 10)`

### `preprocessing.py` · `strip_lines(mask)`

Deletes long straight lines.

- **Parameters:** mask
- **Returns:** mask
- **Called by:** `detector.lattice`, `detector.centred`, `reader.observe`
- **Why:** Cell lines and the frame are not letters.
- **Algorithm and reference:** Opening, Lab 2 §6.3, cells 41/42
- **OpenCV:** `morphologyEx(MORPH_OPEN)` with a fifth of the page, `dilate(3×3)`

## Finding the grid (detector.py)

### `detector.py` · `detect(frame, cfg=Config(), debug=None)`

Finds every frame that contains a regular letter grid.

- **Parameters:** image, config, debug dictionary
- **Returns:** list of Grid, nearest to the centre first
- **Called by:** `engine.Engine.search`
- **Why:** T2 p.4. An empty list means "no grid".
- **Algorithm and reference:** Lab 5 §4, Lab 7 §1.1. Projection profile: assignment
- **OpenCV:** `resize(INTER_AREA)`, `findContours(RETR_LIST)`, `convexHull`, `approxPolyDP(1.8%)`

### `detector.py` · `lattice(patch)`

Checks one flat candidate for regular rows and columns.

- **Parameters:** 512 × 512 patch
- **Returns:** rows, cols, profiles, score, or None
- **Called by:** `detector.detect`
- **Why:** Rejects text pages, sheets and empty frames.
- **Algorithm and reference:** Projection profile, connected components (assignment)
- **OpenCV:** `connectedComponentsWithStats`

### `detector.py` · `period(profile)`

Number of equal cells in a profile.

- **Parameters:** profile
- **Returns:** count, score, smoothed profile
- **Called by:** `detector.lattice`
- **Why:** The grid size is unknown.
- **Algorithm and reference:** Comparison with cosine waves of 8 to 16 periods
- **OpenCV:** `GaussianBlur((13,1), 2)`

### `detector.py` · `refine(g, q, scale)`

Moves corners to sub-pixel positions.

- **Parameters:** gray, corners, scale
- **Returns:** corners
- **Called by:** `detector.detect`
- **Why:** Required precision (T2 p.4).
- **Algorithm and reference:** Not in the labs. Corner idea: Lab 6 §2
- **OpenCV:** `cornerSubPix(25 iterations, 0.02)`

### `detector.py` · `snap(g, q, cell)`

Corners as intersections of lines fitted to the printed sides.

- **Parameters:** gray, corners, cell size
- **Returns:** corners or None
- **Called by:** `engine.Engine.improve`, `engine.Engine.read`
- **Why:** One covered corner does not matter. None means "cannot confirm".
- **Algorithm and reference:** Not in the labs
- **OpenCV:** `remap`, `fitLine(DIST_HUBER)`

### `detector.py` · `centred(g, q, rows, cols)`

Share of letters in the middle of their cells at the worst corner.

- **Parameters:** gray, corners, rows, cols
- **Returns:** 0 to 1
- **Called by:** `engine.Engine.read`
- **Why:** Stops a reading with a wrong corner (live failure of 18 December).
- **Algorithm and reference:** Connected components (assignment)
- **OpenCV:** `warpPerspective`, `connectedComponentsWithStats`

## Reading letters (reader.py)

### `reader.py` · `normalize(tile)`

One clean letter, 22 pixels long, centred in 28 × 28.

- **Parameters:** mask of one cell
- **Returns:** 28 × 28 image
- **Called by:** `reader.observe`
- **Why:** Same size and place for every letter (T3 p.4).
- **Algorithm and reference:** Connected components (assignment)
- **OpenCV:** `connectedComponentsWithStats`, `resize(INTER_AREA)`

### `reader.py` · `features(glyph)`

Holes, aspect ratio, ink in the lower right corner.

- **Parameters:** 28 × 28 letter
- **Returns:** three numbers
- **Called by:** `reader.templates`, `reader.compare`
- **Why:** The required second feature (T3 p.4).
- **Algorithm and reference:** Hierarchy: Lab 5 §4, cell 25
- **OpenCV:** `findContours(RETR_CCOMP)`

### `reader.py` · `vectors(images)`

Letters as vectors with mean 0 and length 1.

- **Parameters:** list of letters
- **Returns:** matrix n × 784
- **Called by:** `reader.templates`, `reader.compare`
- **Why:** A dot product is then the NCC.
- **Algorithm and reference:** Lab 6 §6, cell 71
- **OpenCV:** `GaussianBlur((5,5), .85)`

### `reader.py` · `templates()`

Loads the 676 stored letters once.

- **Parameters:** –
- **Returns:** vectors, features
- **Called by:** `reader.compare`
- **Why:** Templates A–Z in 13 font files (T3 p.4).
- **Algorithm and reference:** Lab 6 §6

### `reader.py` · `compare(glyphs, enhanced=True)`

Scores every letter against every template.

- **Parameters:** letters, with or without features
- **Returns:** scores n × 26, plain NCC n × 26
- **Called by:** `reader.observe`
- **Why:** Heart of the reader.
- **Algorithm and reference:** Lab 6 §6, cells 71/72

### `reader.py` · `observe(patch, grid: Grid, cfg=Config())`

From the flat page to the scores of all cells.

- **Parameters:** flat gray page, grid, config
- **Returns:** scores, plain NCC
- **Called by:** `engine.Engine.correct`, `engine.Engine.read`, `solve.orient`
- **Why:** One observation for the vote.
- **Algorithm and reference:** Template matching

### `reader.py` · `decode(grid, scores, raw)`

Scores to letters, confidence and three candidates.

- **Parameters:** grid, scores, NCC
- **Returns:** cell map
- **Called by:** `solve.orient`, `solve.stabilize`
- **Why:** T3 p.4 asks for all three.
- **Algorithm and reference:** Own rule: score and lead

### `reader.py` · `matrix(cells)`

Letters as text rows.

- **Parameters:** cells
- **Returns:** list of strings
- **Called by:** `app.report`, `app.run`, `engine.Engine.correct`, `engine.Engine.store`, `live.LiveSession.observe`, `solve.stabilize`
- **Why:** Comparison and reports.

## Word search (words.py)

### `words.py` · `search(cells: dict, words, tolerant=True)`

All exact paths, else paths with one or two doubtful letters.

- **Parameters:** cells, words, tolerant
- **Returns:** dictionary word → list of Match
- **Called by:** `solve.orient`, `solve.stabilize`
- **Why:** T3 p.4 and p.5 (tolerant search).
- **Algorithm and reference:** Walk over the neighbour map

### `words.py` · `Match`

Path, direction, uncertain or not.

- **Parameters:** fields
- **Returns:** dataclass
- **Called by:** `words.search`
- **Why:** Start, end and cells of a found word.

## Orientation and voting (solve.py)

### `solve.py` · `Solution`

The solved page: grid, cells, matches, rotation, ambiguous, quality.

- **Parameters:** fields
- **Returns:** dataclass
- **Called by:** `solve.orient`
- **Why:** Everything that stays valid while the page moves.

### `solve.py` · `orient(g, patch, words, cfg=Config())`

Reads four rotations and chooses the one with most words.

- **Parameters:** grid, flat page, words, config
- **Returns:** Solution, scores
- **Called by:** `engine.Engine.read_still`, `engine.Engine.read`
- **Why:** T3 p.4.
- **Algorithm and reference:** Lecture 1 §3.4

### `solve.py` · `vote(samples)`

Averages the scores of several frames.

- **Parameters:** list of scores
- **Returns:** scores, NCC, agreement
- **Called by:** `solve.stabilize`
- **Why:** T4 p.5.
- **Algorithm and reference:** Mean plus a bonus for the majority

### `solve.py` · `stabilize(solution, samples, words)`

Final letters. Searches again only after a change.

- **Parameters:** solution, samples, words
- **Returns:** agreement
- **Called by:** `engine.Engine.correct`, `engine.Engine.read`
- **Why:** T4 p.5.

## Following the page (tracker.py)

### `tracker.py` · `points_in(g, q, limit=180)`

Strong corners inside a quadrilateral.

- **Parameters:** gray, corners, limit 180
- **Returns:** points
- **Called by:** `memory.Puzzle.learn`, `tracker.register`, `tracker.Tracker.__init__`
- **Why:** Points that optical flow can follow.
- **Algorithm and reference:** Shi–Tomasi, not in the labs. Related: Lab 6 §2
- **OpenCV:** `goodFeaturesToTrack(180, .018, distance)`

### `tracker.py` · `shrink(g)`

Quarter-size band-pass image.

- **Parameters:** gray
- **Returns:** float image
- **Called by:** `tracker.Tracker.__init__`, `tracker.Tracker.advance`, `tracker.Tracker.step`
- **Why:** Keeps the layout of letters only.
- **Algorithm and reference:** Lab 4 §2, Lab 6 §3, cell 28
- **OpenCV:** `GaussianBlur(σ 3)` − `GaussianBlur(σ 9)`

### `tracker.py` · `coarse_shifts(before, after, q)`

Likely movements of the whole page.

- **Parameters:** old and new small image, corners
- **Returns:** shifts, score
- **Called by:** `tracker.Tracker.step`
- **Why:** Letters repeat, the page does not.
- **Algorithm and reference:** Lab 6 §6, cells 71/72
- **OpenCV:** `matchTemplate(TM_CCOEFF_NORMED)`, `minMaxLoc`

### `tracker.py` · `visible_area(q, shape)`

Area of the page inside the image.

- **Parameters:** corners, image shape
- **Returns:** number
- **Called by:** `memory.by_features`, `tracker.Tracker.step`
- **Why:** Decides whether the page left.
- **OpenCV:** `intersectConvexConvex`

### `tracker.py` · `register(reference, current, old=None, reach=10)`

Small correction between the stored page and the current one.

- **Parameters:** two flat pages, points, reach 10
- **Returns:** homography or None
- **Called by:** `memory.Puzzle.refine`
- **Why:** Stops drift. The reach is under half a cell of 24.
- **Algorithm and reference:** LK (assignment), RANSAC (Lab 6 §7)
- **OpenCV:** `calcOpticalFlowPyrLK(21×21, 2 levels)`, `findHomography(RANSAC, 1.5)`

### `tracker.py` · `Tracker(g, q, pattern=None, size=None)`

Remembers page points, the last image and the last pose.

- **Parameters:** gray, corners, points of the stored page, size
- **Returns:** object
- **Called by:** `engine.Engine.begin`, `engine.Engine.improve`, `engine.Engine.resume`, `engine.Engine.read`, `engine.Engine.store`
- **Why:** T4 p.5.
- **Algorithm and reference:** LK, RANSAC

### `tracker.py` · `Tracker.place(q, blocked=None)`

Puts the stored points at a pose, not under an object.

- **Parameters:** corners, mask
- **Returns:** nothing
- **Called by:** `engine.Engine.resume`, `tracker.Tracker.__init__`, `tracker.Tracker.advance`
- **Why:** Points on a hand would move with the hand.
- **OpenCV:** `getPerspectiveTransform`

### `tracker.py` · `Tracker.advance(g, q, blocked=None)`

Takes over a verified pose.

- **Parameters:** gray, corners, mask
- **Returns:** nothing
- **Called by:** `engine.Engine.accept`
- **Why:** Start for the next frame.

### `tracker.py` · `Tracker.step(g)`

New corners in the next frame, or a reason for failure.

- **Parameters:** gray
- **Returns:** corners or None
- **Called by:** `engine.Engine.follow`, `engine.Engine.prepare`
- **Why:** One call per frame.
- **Algorithm and reference:** Coarse search, LK, RANSAC, six plausibility checks
- **OpenCV:** `contourArea`, `convexHull`

### `tracker.py` · `Tracker.flow(g, shift, pick=slice(None))`

Optical flow there and back, then one homography.

- **Parameters:** gray, start shift, selection
- **Returns:** new points, kept, H, inliers
- **Called by:** `tracker.Tracker.step`
- **Why:** Precise movement.
- **Algorithm and reference:** LK (assignment), forward-backward check, RANSAC (Lab 6 §7)
- **OpenCV:** `calcOpticalFlowPyrLK(21×21, 3 levels, USE_INITIAL_FLOW)`, `findHomography(RANSAC, 2.7)`

## Remembering and finding again (memory.py)

### `memory.py` · `Puzzle`

A solved page without its position: solution, drawing, reference, ORB codes.

- **Parameters:** fields
- **Returns:** dataclass
- **Called by:** `memory.Puzzle.learn`
- **Why:** The page can leave and return.

### `memory.py` · `Puzzle.learn(solution, overlay, patch, keyframe)`

Builds the memory from one flat image.

- **Parameters:** solution, drawing, two patches
- **Returns:** Puzzle
- **Called by:** `engine.Engine.improve`, `engine.Engine.store`
- **Why:** Once per reading or better view.
- **Algorithm and reference:** ORB, Lab 6 §4
- **OpenCV:** `ORB_create(900, 1.25, 7)`

### `memory.py` · `Puzzle.view(frame, q, motion=None)`

How the stored page looks at a pose.

- **Parameters:** frame, corners, motion
- **Returns:** View
- **Called by:** `memory.Puzzle.inspect`, `engine.Engine.improve`
- **Why:** Evidence for "same page".
- **Algorithm and reference:** See `Reference.view`

### `memory.py` · `Puzzle.refine(frame, q)`

Corrects a pose with `register`.

- **Parameters:** frame, corners
- **Returns:** corners
- **Called by:** `engine.Engine.store`, `memory.Puzzle.inspect`
- **Why:** Accuracy without drift.

### `memory.py` · `Puzzle.inspect(frame, q, motion=None)`

`refine`, then `view`. Takes the uncorrected pose if it fits better.

- **Parameters:** frame, corners, motion
- **Returns:** corners, View
- **Called by:** `engine.Engine.follow`, `engine.Engine.rescue`, `engine.Engine.relocate`, `memory.by_outline`
- **Why:** One call for the engine.

### `memory.py` · `clearness(patch)`

Sharpness of a flat page.

- **Parameters:** patch
- **Returns:** number
- **Called by:** `engine.Engine.improve`, `memory.Puzzle.learn`
- **Why:** Is the new view better than the stored one?
- **Algorithm and reference:** Sobel, Lab 2 §4.1
- **OpenCV:** `Sobel`

### `memory.py` · `outlines(grids, debug, scale)`

Candidate outlines of one frame.

- **Parameters:** grids, debug data, scale
- **Returns:** up to four quadrilaterals
- **Called by:** `engine.Engine.relocate`
- **Why:** A page may return too blurred for `lattice`.

### `memory.py` · `glances(frame, q, puzzle)`

Quick comparison in four rotations.

- **Parameters:** frame, corners, puzzle
- **Returns:** sorted scores
- **Called by:** `memory.by_outline`, `memory.contradicts`
- **Why:** The returning page may be turned.

### `memory.py` · `by_outline(frame, quads, puzzles)`

Finds a stored page by its frame.

- **Parameters:** frame, outlines, puzzles
- **Returns:** puzzle, corners, view, or None
- **Called by:** `engine.Engine.relocate`, `engine.Engine.recognise`
- **Why:** Cheapest recovery.

### `memory.py` · `contradicts(frame, q, puzzles)`

How clearly an outline shows an unknown puzzle.

- **Parameters:** frame, corners, puzzles
- **Returns:** 8 clear, 1 weak, 0 none
- **Called by:** `engine.Engine.replaced`, `engine.Engine.recognise`
- **Why:** Replacement of the page (T4 p.5).

### `memory.py` · `by_features(g, puzzle)`

Finds a stored page by ORB.

- **Parameters:** gray, puzzle
- **Returns:** corners or None
- **Called by:** `engine.Engine.relocate`
- **Why:** The outline is covered.
- **Algorithm and reference:** Lab 6 §4 and §7, cells 42/43 and 85/86
- **OpenCV:** `ORB_create(1800)`, `BFMatcher(NORM_HAMMING, crossCheck)`, `findHomography(USAC_PROSAC, 4)`

## Comparing with the stored page (occlusion.py)

### `occlusion.py` · `aligned(frame, grid)`

Flat page with 24 pixels per cell.

- **Parameters:** frame, grid
- **Returns:** image
- **Called by:** `engine.Engine.improve`, `engine.Engine.read`, `memory.Puzzle.view`, `memory.Puzzle.refine`, `memory.glances`
- **Why:** Common format for all comparisons.
- **Algorithm and reference:** Lab 2 §1.2.2
- **OpenCV:** `warpPerspective`

### `occlusion.py` · `contrast(patch)`

Ink on even white paper.

- **Parameters:** patch
- **Returns:** gray image
- **Called by:** `memory.clearness`, `memory.glances`, `occlusion.Reference.__init__`, `occlusion.Reference.variant`, `occlusion.Reference.view`
- **Why:** Shadows vanish.
- **Algorithm and reference:** Closing, Lab 2 §6.4
- **OpenCV:** `morphologyEx(MORPH_CLOSE, 19×19)`, `divide`

### `occlusion.py` · `signature(normalized)`

One normalized vector per cell.

- **Parameters:** normalized page
- **Returns:** array
- **Called by:** `occlusion.Reference.__init__`, `occlusion.Reference.variant`, `occlusion.Reference.match`
- **Why:** Correlation per cell.
- **Algorithm and reference:** Lab 6 §6

### `occlusion.py` · `distinctive(structure, common)`

The cell without the mean letter.

- **Parameters:** signatures, mean
- **Returns:** array
- **Called by:** `occlusion.agreement`
- **Why:** All letters are dark blobs. This removes what they share.
- **Algorithm and reference:** Own step

### `occlusion.py` · `agreement(structure, found, usable)`

Correlation of the distinctive parts.

- **Parameters:** two signatures, usable cells
- **Returns:** value per cell
- **Called by:** `occlusion.Reference.glance`, `occlusion.Reference.view`
- **Why:** Same puzzle or not.

### `occlusion.py` · `tone(patch)`

Colour shares without brightness.

- **Parameters:** patch
- **Returns:** float image
- **Called by:** `occlusion.Reference.foreign`
- **Why:** Skin differs, a shadow does not.
- **Algorithm and reference:** Idea of Lecture 1 §2.2
- **OpenCV:** `GaussianBlur((3,3))`

### `occlusion.py` · `cells_in_view(grid, shape)`

Cells completely inside the image.

- **Parameters:** grid, shape
- **Returns:** mask
- **Called by:** `engine.Engine.read`, `memory.Puzzle.view`, `memory.glances`
- **Why:** Cells outside are no evidence.

### `occlusion.py` · `streak(size, vector)`

Motion blur kernel along a vector.

- **Parameters:** size, vector
- **Returns:** kernel
- **Called by:** `occlusion.Reference.explain`
- **Why:** Blur the reference like the camera.
- **Algorithm and reference:** `filter2D`, Lab 6 §5, cell 57
- **OpenCV:** `line`

### `occlusion.py` · `View`

Result of one comparison.

- **Parameters:** fields
- **Returns:** dataclass
- **Called by:** `occlusion.Reference.view`
- **Why:** Contains mask, covered cells, agreement.

### `occlusion.py` · `View.verdict()`

"same", "different", "unclear" or "outside".

- **Parameters:** –
- **Returns:** text
- **Called by:** `engine.Engine.judge`, `memory.Puzzle.inspect`, `memory.by_outline`
- **Why:** One decision rule in one place.

### `occlusion.py` · `Reference(patch)`

The stored appearance of a page.

- **Parameters:** patch
- **Returns:** object
- **Called by:** `engine.Engine.read`, `memory.Puzzle.learn`
- **Why:** T4 p.5, T5 p.6.

### `occlusion.py` · `Reference.explain(found, visible, motion)`

Finds the blur that explains the view best.

- **Parameters:** signatures, visible cells, motion
- **Returns:** variant, correlation
- **Called by:** `occlusion.Reference.match`
- **Why:** Blur is not a contradiction.
- **OpenCV:** `GaussianBlur(σ .8, 1.3, 2)`, `filter2D`

### `occlusion.py` · `Reference.settle(normal, norm)`

One common shift of up to 3 pixels.

- **Parameters:** two pages
- **Returns:** shifted page
- **Called by:** `occlusion.Reference.match`
- **Why:** Forgives a small pose error.
- **Algorithm and reference:** Lab 6 §6
- **OpenCV:** `matchTemplate`

### `occlusion.py` · `Reference.foreign(patch, normal, norm, clean)`

Pixels with another colour or new dark ink.

- **Parameters:** patches, clean area
- **Returns:** mask
- **Called by:** `occlusion.Reference.view`
- **Why:** Hand and pen.
- **Algorithm and reference:** Lab 2 §6
- **OpenCV:** `erode(5×5)`, `morphologyEx`

### `occlusion.py` · `Reference.glance(norm, visible)`

Identity only, without object search.

- **Parameters:** page, visible cells
- **Returns:** agreement, legible share, sharpness
- **Called by:** `memory.glances`
- **Why:** Fast check of candidates.

### `occlusion.py` · `Reference.view(patch, visible=None, motion=None)`

Complete comparison: identity and covered cells.

- **Parameters:** patch, visible cells, motion
- **Returns:** View
- **Called by:** `memory.Puzzle.view`, `engine.Engine.read`
- **Why:** Called in every tracked frame.

### `occlusion.py` · `Reference.paint(foreign, covered)`

Mask of everything that must not be drawn on.

- **Parameters:** object pixels, covered cells
- **Returns:** mask
- **Called by:** `engine.Engine.suppress`, `occlusion.Reference.view`
- **Why:** No line over a hand (T5 p.6).
- **OpenCV:** `dilate(5×5)`

## State machine (engine.py)

### `engine.py` · `directional_detail(patch)`

Gradient strength in the weakest direction.

- **Parameters:** flat page
- **Returns:** number
- **Called by:** `engine.Engine.read`
- **Why:** Detects motion blur.
- **Algorithm and reference:** Sobel: Lab 2 §4.1. Matrix M: Lab 6 §2, cell 14
- **OpenCV:** `Sobel(ksize=3)`

### `engine.py` · `Engine(words, config=Config())`

State machine and memory of the program.

- **Parameters:** words, config
- **Returns:** object
- **Called by:** `app.run`
- **Why:** T4 p.5.

### `engine.py` · `Engine.process(frame, still=False)`

Handles one frame and returns it with the drawing.

- **Parameters:** frame, still or not
- **Returns:** image
- **Called by:** `app.run`
- **Why:** The only entrance for `app.run`.
- **Algorithm and reference:** State machine

### `engine.py` · `Engine.reset()`

Forgets every puzzle.

- **Parameters:** –
- **Returns:** nothing
- **Called by:** `app.run`, `engine.Engine.__init__`, `engine.Engine.process`, `live.LiveSession.execute`
- **Why:** Key R.

### `engine.py` · `Engine.lost(reason)`

Deletes the pose and the drawing, keeps solved puzzles.

- **Parameters:** reason
- **Returns:** nothing
- **Called by:** `engine.Engine.strangers_after`, `engine.Engine.prepare`, `engine.Engine.read`
- **Why:** Never show an old drawing.

### `engine.py` · `Engine.seen_before(frame)`

Is this the same image as the last one?

- **Parameters:** frame
- **Returns:** yes or no
- **Called by:** `engine.Engine.process`
- **Why:** DroidCam repeats images.
- **Algorithm and reference:** Pixel comparison

### `engine.py` · `Engine.search(g)`

One full detection.

- **Parameters:** gray
- **Returns:** nothing, fills `grids`
- **Called by:** `engine.Engine.process`, `engine.Engine.read_still`, `engine.Engine.relocate`
- **Why:** State SEARCH. Counts detections.

### `engine.py` · `Engine.begin(g)`

Starts to follow a found grid.

- **Parameters:** gray
- **Returns:** nothing
- **Called by:** `engine.Engine.process`
- **Why:** SEARCH → LOCK.

### `engine.py` · `Engine.prepare(frame, g)`

LOCK and READ for one frame.

- **Parameters:** frame, gray
- **Returns:** solved or not
- **Called by:** `engine.Engine.process`
- **Why:** Follows the page until it can be read.

### `engine.py` · `Engine.read(frame, g, motion)`

Checks rest, sharpness and corners, reads, collects votes.

- **Parameters:** frame, gray, motion
- **Returns:** solved or not
- **Called by:** `engine.Engine.prepare`
- **Why:** T4 p.5.
- **Algorithm and reference:** Section 11 of ALGORITHMS
- **OpenCV:** `Laplacian(CV_32F).var()`

### `engine.py` · `Engine.store(frame, g)`

Saves the solved page and starts tracking.

- **Parameters:** frame, gray
- **Returns:** nothing
- **Called by:** `engine.Engine.read`
- **Why:** READ → TRACK.

### `engine.py` · `Engine.follow(frame, g)`

Tracks, verifies and accepts one frame.

- **Parameters:** frame, gray
- **Returns:** reason of a loss, or nothing
- **Called by:** `engine.Engine.process`
- **Why:** State TRACK.

### `engine.py` · `Engine.judge(view, q)`

May the drawing be shown?

- **Parameters:** View, corners
- **Returns:** empty text or reason
- **Called by:** `engine.Engine.follow`
- **Why:** Doubt is allowed for 4 frames, contradiction never.

### `engine.py` · `Engine.rescue(frame, before)`

Tries the positions of the coarse search with the stored page.

- **Parameters:** frame, old corners
- **Returns:** corners, View
- **Called by:** `engine.Engine.follow`
- **Why:** Saves a full detection.

### `engine.py` · `Engine.accept(g, q, view)`

Takes a good pose into all parts.

- **Parameters:** gray, corners, View
- **Returns:** nothing
- **Called by:** `engine.Engine.follow`
- **Why:** End of a successful frame.

### `engine.py` · `Engine.move(q)`

Smooths the pose, depending on the movement.

- **Parameters:** corners
- **Returns:** movement in pixels
- **Called by:** `engine.Engine.accept`, `engine.Engine.prepare`
- **Why:** T5 p.5.
- **Algorithm and reference:** Weighted mean

### `engine.py` · `Engine.suppress(view)`

Covered cells with a short memory.

- **Parameters:** View
- **Returns:** mask
- **Called by:** `engine.Engine.accept`, `engine.Engine.resume`
- **Why:** No flicker.

### `engine.py` · `Engine.improve(g, view, motion)`

Replaces the stored page by a sharper view.

- **Parameters:** gray, View, motion
- **Returns:** nothing
- **Called by:** `engine.Engine.accept`
- **Why:** The first view can be poor.
- **Algorithm and reference:** `snap`, `clearness`

### `engine.py` · `Engine.correct(patch)`

Reads a sharper view once more.

- **Parameters:** flat page
- **Returns:** nothing
- **Called by:** `engine.Engine.improve`
- **Why:** Corrects letters of the first reading.

### `engine.py` · `Engine.relocate(frame, g)`

Looks for stored pages in the whole image.

- **Parameters:** frame, gray
- **Returns:** found or not
- **Called by:** `engine.Engine.process`
- **Why:** LOST → TRACK without reading.
- **Algorithm and reference:** Outline, then ORB

### `engine.py` · `Engine.resume(puzzle, q, view, g)`

Continues with a stored page at its new pose.

- **Parameters:** puzzle, corners, View, gray
- **Returns:** nothing
- **Called by:** `engine.Engine.relocate`, `engine.Engine.recognise`
- **Why:** The answer is still known.

### `engine.py` · `Engine.unfamiliar(frame, g)`

Collects proof for a new puzzle.

- **Parameters:** frame, gray
- **Returns:** yes or no
- **Called by:** `engine.Engine.process`
- **Why:** One look is not enough.

## Drawing (overlay.py)

### `overlay.py` · `palette(words)`

One colour per word.

- **Parameters:** words
- **Returns:** dictionary
- **Called by:** `overlay.layer`, `view.status_bar`
- **Why:** T5 p.5. The status bar uses the same colours.
- **Algorithm and reference:** HSV, Lecture 1 §2.2
- **OpenCV:** `cvtColor(COLOR_HSV2BGR)`

### `overlay.py` · `layer(solution)`

Draws all words on a flat transparent canvas.

- **Parameters:** Solution
- **Returns:** BGRA image
- **Called by:** `engine.Engine.read_still`, `engine.Engine.correct`, `engine.Engine.store`
- **Why:** T5 p.5. Once per solution.
- **Algorithm and reference:** Premultiplied alpha
- **OpenCV:** `line(LINE_AA, 0.64 cell)`, `circle`

### `overlay.py` · `project(frame, grid, overlay, blocked=None)`

Puts the canvas on the camera image.

- **Parameters:** frame, grid, canvas, mask
- **Returns:** image
- **Called by:** `engine.Engine.process`, `engine.Engine.read_still`
- **Why:** T5 p.5 and p.6.
- **Algorithm and reference:** Inverse homography, Lab 2 §1.2.2. Blending, Lab 6 §8
- **OpenCV:** `warpPerspective`, `multiply`, `add`

## Display (view.py)

### `view.py` · `status_bar(view, e, fps, paused=False)`

State, rate and word list on the frame.

- **Parameters:** image, engine, rate, paused
- **Returns:** nothing, draws
- **Called by:** `view.dashboard`
- **Why:** T5 p.5 asks for it on the frame itself.
- **Algorithm and reference:** Blending, Lab 6 §8
- **OpenCV:** `addWeighted(.22, .78)`, `putText`

### `view.py` · `footer(view, e)`

Time of every stage and the keys.

- **Parameters:** image, engine
- **Returns:** nothing, draws
- **Called by:** `view.dashboard`
- **Why:** T1 p.3.
- **Algorithm and reference:** Blending, Lab 6 §8
- **OpenCV:** `addWeighted`, `putText`

### `view.py` · `dashboard(image, e, fps, mirror=False, paused=False)`

Scales, mirrors, then writes the bars.

- **Parameters:** image, engine, rate, mirror, paused
- **Returns:** image
- **Called by:** `app.run`
- **Why:** The picture that is shown and saved.
- **Algorithm and reference:** Flip, Lecture 1 §3.5
- **OpenCV:** `resize(INTER_AREA)`, `flip(1)`

### `view.py` · `debug_view(frame, e, out)`

Twelve pictures of the inner stages.

- **Parameters:** frame, engine, output
- **Returns:** image
- **Called by:** `app.run`, `live.LiveSession.save_evidence`
- **Why:** Debug mode (T5 p.6).

## Live evidence (live.py)

### `live.py` · `LossRecorder(folder, images=True)`

Writes one line and one small image strip per loss.

- **Parameters:** folder, images or not
- **Returns:** object
- **Called by:** `live.LiveSession.__init__`
- **Why:** Evidence for later analysis. At most 40 strips.

### `live.py` · `LiveSession(root, words, source, index, images=True)`

Log and snapshots of one camera session.

- **Parameters:** folder, words, source
- **Returns:** object
- **Called by:** `app.run`
- **Why:** Physical evidence. Private, not in Git.

### `live.py` · `LiveSession.attempt(action, *args, **options)`

Runs a write. An error is reported once and never stops the camera.

- **Parameters:** function, arguments
- **Returns:** result or nothing
- **Called by:** `live.LiveSession.__init__`, `live.LiveSession.observe`, `live.LiveSession.finish`, `live.LiveSession.log`, `live.LiveSession.snapshot`
- **Why:** A full disk must not end the demo.
