# AR Word Search Solver — technical handoff for Claude

**Workspace audit, 17 December 2026.** Work from `C:\Users\mohnd\Desktop\lectures\AR-WordSearch-Solver`. Source and saved evidence take precedence over the existing pre-live documentation. `git rev-parse` and `git log` found no repository or history here. The original archives and timestamped results are the available provenance. This audit changed only this document.

## 1. Assignment and current status

The eight-page Damascus University Faculty of Informatics Engineering, Department of AI assignment asks teams of 3–5 to demonstrate a solver on a new printed puzzle, with individual questioning. Inputs are a black-framed uppercase grid of unknown size in the 8–16 range and a file of 5–10 target words, potentially including an absent word. Ignore printed titles and lists. Find all straight occurrences in eight directions and draw stable, transparent highlights directly onto a moving, rotating or tilted page. The performance target is at least 15 median FPS at 1280×720. Full detection should run on at most 20% of frames in a stable scene. See the [original assignment, pp. 2–8](references/CV_Final_Project_AR_WordSearch_Description.pdf).

Mandatory T1–T5 cover capture and filtering, grid geometry, reading and searching, tracking and robustness, and AR projection and integration. Use classical Python, OpenCV and NumPy processing. Ready-made grid detectors or OCR engines, learned classifiers including kNN and SVM, deep learning and pretrained models are prohibited. AI assistance requires disclosure and individual understanding. The optional T6 from-scratch NumPy algorithms, B1 Arabic glyphs and B2 curved paths are separate work.

The main solver works for stills, saved video and the owner's iPhone XR via DroidCam. On this audit the ten supplied images gave 10/10 dimensions, 1,431/1,431 letters and 114 exact target hits with **original archived lists**. Current `unittest` has three failed assertions because the benchmark treats two edited target lists as ground truth. Real camera evidence includes successful 8×8 through 16×16 reads, movement interruptions and a failed approximately quarter-cover trial. The report PDF, continuous live demo recording and independently sourced physical puzzle assessment remain open.

## 2. Environment and execution

| Component | Observed setup |
|---|---|
| OS and Python | Windows, NT build 26300, 64-bit Conda Python 3.11.15 in `ocr311`. |
| Runtime | Python standard library, NumPy 2.4.6 and `opencv-python==5.0.0.93`, whose `cv2.__version__` is 5.0.0. Use the GUI build for HighGUI. |
| Offline tools | Pillow 13.0.0 and local Windows fonts for `experiments.templates` and synthetic generation. `unittest` is standard library. The PowerShell PDF script uses Windows.Data.Pdf. |
| Other installed packages | Matplotlib 3.11.2, SciPy 1.17.1, scikit-learn 1.9.1, pandas 3.1.0 and Jupyter components are present and outside the solver import graph. |

From Anaconda Prompt or Miniconda Prompt:

```bat
cd /d C:\Users\mohnd\Desktop\lectures\AR-WordSearch-Solver
conda activate ocr311
python -m ar_wordsearch --help
python -m ar_wordsearch --source assets/examples/example_1.png --words words.txt
python -m ar_wordsearch --source assets/examples/example_2.jpg --words words.txt --debug --headless --output results/handoff_preview
python -m ar_wordsearch --source assets/print/page1.png --grid 2 --words assets/word_lists/full/puzzle_a_atlas.txt
python -m ar_wordsearch --source assets/print --words words.txt
python -m ar_wordsearch --source results/motion.avi --words assets/motion_words.txt
python -m ar_wordsearch --source 0 --words words.txt
python -m ar_wordsearch --source 0 --backend msmf --width 1280 --height 720 --fps 30 --live --debug --words assets/word_lists/full/puzzle_a_atlas.txt
```

- In PowerShell, `.\run.cmd` activates `ocr311`, changes to the root and displays example 1. Supply arguments to override that launch. For noninteractive work use `& "$HOME\miniconda3\envs\ocr311\python.exe" -B -m unittest discover -v`. Use the existing environment with no installs.
- The generic camera command uses the default capture backend. Index 0 on this host is **DroidCam**, and an integrated webcam was neither enumerated nor captured in the saved probes. For a laptop with an integrated webcam, run `python -m experiments.cameras`, then `python -m experiments.cameras --probe 0 --backend MSMF --count 120` substituting the candidate index. Run `python -m ar_wordsearch --source 0 --backend msmf --words words.txt` with the verified index and backend. OpenCV backend indices can differ.
- Start the DroidCam iPhone feed in the Windows client. The verified route is `--source 0 --backend msmf` at delivered 1280×720. `.\droidcam.cmd --words assets/word_lists/full/puzzle_a_atlas.txt` supplies that route, logging and diagnostics. Without this override the batch selects the **edited** Atlas challenge file. Use the full list for the original eight positives. To include VOLCANO, extract the original `challenge/puzzle_a_atlas.txt` member from `references/Word_Search_Word_Lists_v2.zip` to a separate file and pass it with `--words`. `experiments.cameras` records enumeration and timestamped probes locally. Confirm changing, textured image content and release the probe before opening the solver. A green or black frame or the “Start DroidCam” slate indicates an unusable stream even if `isOpened()` succeeds.
- For an unseen printed puzzle, create `my_words.txt` with one English A–Z target per line, optionally including a verified absent word. The parser accepts UTF-8 with BOM, skips blanks, uppercases and deduplicates. No dimension or pose arguments are needed. Run `python -m ar_wordsearch --source 0 --backend msmf --live --debug --words my_words.txt` for the verified phone setup, or pass its image path. Center one complete black frame with letters at consistent spacing and keep it flat in good light. Start near 28 original pixels per cell as a practical heuristic. Observe LOCK/READ/TRACK on video. Use R after loss or refocus and S to save. Keep independent labels outside the runtime. Directory mode treats each image independently with the same target list.

| CLI option | Default and behavior |
|---|---|
| `-h`, `--help` | Print help and exit. |
| `--source` | `0`. Decimal string means a camera index. An image path or a directory of supported suffixes yields independent stills. Other existing paths go to video decoding. Stills support PNG, JPG, JPEG, BMP, WebP, TIF and TIFF. |
| `--words` | `words.txt`. Any valid text file path at startup. The assignment's 5–10-word count is a usage convention. Longer lists are supported. |
| `--cell` | `48`, valid 24–128. Canonical pixels per cell, independent of actual camera resolution. |
| `--grid` | `1`. 1-based choice from valid candidates ordered by distance to image center, with modulo wrap. |
| `--backend` | `auto`, with `msmf` and `dshow` on Windows. The explicit selection applies to camera input. |
| `--width`, `--height`, `--fps` | `1280`, `720`, `30`. Camera requests. Metrics record actual frame size as [height,width]. |
| `--filter` | `gaussian`, or `none`, `median`, `bilateral`. Applies to reduced detection view. |
| `--threshold` | `normalized`, or `otsu`, `mean`, `adaptive`. Applies to glyph reading. Detection uses adaptive mean. |
| `--mirror` | Flip displayed video region after projection. Raw capture, recognition and image overlay files retain camera coordinates. A driver that supplies mirrored pixels needs correction before recognition. |
| `--debug` | Twelve diagnostic panels. GUI live mode limits refresh to every fifth frame after initial display. |
| `--headless` | Skip HighGUI and key handling. Output and metrics still work. |
| `--output DIR` | Stills produce overlay, dashboard, solution JSON and optional debug PNG. Video/camera inputs produce one dashboard JPEG per processed frame. Use a fresh directory. |
| `--metrics FILE` | Writes JSONL with state, frame counters, intervals, stages, capture/engine times and tracking metrics. `--live` overrides this path. |
| `--live` | Numeric source required. Adds `results/live_camera/<timestamp-ns>/` with `source.json`, `frames.jsonl`, `latest.json` and capture folders. Initial automatic snapshot after six consecutive TRACK frames or manual save. |

Keys are lowercase `q` or Esc to exit, Space to pause/resume video or advance stills, `s` to save, `r` to reset to nearest grid, `d` to toggle diagnostics, and `n` to reset and select the next validated grid. `n` uses the newly detected center-sorted candidate list. The active target list stays fixed across grids. In ordinary mode S stores raw PNG in `snapshots/` and dashboard in `results/captures/`. In live mode S stores raw, composited, display, debug, available rectification/mask and JSON in one capture folder.

`LiveSession.poll` accepts an optional `command.json` in the session directory. A changed document can carry `phase` (alphanumeric/underscores), `auto`, `key` in `s/r/n/q/d` and `words` (existing `.txt` beneath `assets/word_lists`). Changing `words` resets the engine and candidate index. For a custom list outside that tree, provide it at startup. Example key event `{"phase":"paired","auto":true,"key":"n"}`. In the GUI a real key takes precedence. Headless consumes phase/list changes but skips the key-handling block.

## 3. Directory map and module contracts

Generated captures, Python caches and lab image filenames are represented by patterns.

```text
AR-WordSearch-Solver/
  .gitignore  AGENTS.md  AI_LOG.md  README.md  PROJECT_HANDOFF.md
  requirements.txt  words.txt  run.cmd  droidcam.cmd
  ar_wordsearch/
    __init__.py  __main__.py  app.py  source.py  live.py  engine.py
    geometry.py  preprocessing.py  detector.py  reader.py  solve.py
    words.py  tracker.py  occlusion.py  overlay.py  view.py
  assets/
    examples/{example_1.png,example_1_solution.png,example_2.jpg,example_2_solution.jpg,words.txt}
    print/page{1,2,3,4}.png
    templates/fonts.npz
    word_lists/{README.txt,course/,challenge/,full/}
    motion_words.txt
  experiments/
    __init__.py  cameras.py  evaluate.py  render.ps1  snapshots.py
    synthetic.py  templates.py  truth.py  video.py
  tests/{__init__.py,test_core.py,test_system.py}
  docs/{ALGORITHMS,ARCHITECTURE,DISCUSSION_GUIDE_AR,REQUIREMENTS_TRACEABILITY,SUBMISSION,TESTING}.md
  lectures/
    CV_Lab2/
    CV_Lab2_3_Filtering_and_Morphological_Operations (3)/
    CV_Lab4_Skeleton_and_Frequency_Filters/
    CV_Lab5_Interpolation_Pyramids_Contours_and_Hough/
    CV_Lab6_Feature_Detection_and_Matching/
    Lab7_Segmentation_Background_Subtraction_and_Motion/
  references/
    CV_Final_Project_AR_WordSearch_Description.pdf
    Examples.zip  Word_Search_Word_Lists_v2.zip
    Word_Search_Print_A4_v2 (1).pdf  Word_Search_Answer_Key_v2 (1).html
  results/
    example_{1,2}*  page1.png.*  puzzle_*.jpg  comparison.png
    supplied.csv  ncc_confusion.csv  enhanced_confusion.csv  errors.json
    preprocessing.csv  robustness.csv  motion.avi  timing.json
    turn.json  recovery.json  tracked.jpg  playback.jsonl  example.jsonl
    {finger,hand,pen,shadow,light}.jpg
    live_camera/{devices.json,DSHOW_0.json,MSMF_0*.json,<ten timestamped sessions>/}
  tmp/
    pdfs/brief{1..8}.png
    local camera diagnostics, temporary plots and initial template bank
```

| Module | Main entry points and responsibilities |
|---|---|
| `__main__.py`, `app.py` | `main` parses flags, `run` manages source/GUI/keys/logs, `report` serializes solutions, `save` writes artifacts. `__init__.py` identifies the package. |
| `source.py`, `live.py` | `VideoSource` yields `(name,BGR image)` and owns capture life cycle. `load_words` validates text. `LiveSession` polls controls and saves evidence. `write_json` replaces the newest summary with a temp file. |
| `geometry.py` | `Config`, `Grid`, `Cell`, `order`, `rectangle`, `transform`, `cell_map`, `update_centers`. Canonical geometry and eight-neighbor graph. |
| `preprocessing.py`, `detector.py` | `gray/smooth/ink/strip_lines`, `period/lattice/refine/detect` convert and filter, form validated grid candidates and rank them. |
| `reader.py`, `solve.py` | `normalize/features/vectors/templates/compare/observe/decode/matrix` and `Solution/orient/vote/stabilize` cover character scores, orientation and temporal integration. |
| `words.py` | `Match` stores direction and the cell path with start/end properties. `search` maps each target to exact, tentative or empty matches. |
| `engine.py`, `tracker.py` | `Engine.process/read/reset/lost/mark` and `directional_detail` implement state, cache and timing. `Tracker.step/reanchor/replenish` and `points_in` map the reference grid into camera coordinates. |
| `occlusion.py` | `aligned/tiles/contrast/signature` and `Reference.compare` map a camera image to canonical verification space and return a mask plus an identity-change flag. |
| `overlay.py`, `view.py` | `palette/layer/project` create transparent AR paths and composite them. `dashboard/debug_view/text` render state, matches, timings and diagnostics. |
| `experiments/*` | `cameras` Windows COM enumeration and OpenCV probe. `templates` offline font bank. `truth` labels supplied cases from transcriptions and the HTML key. `evaluate` corpus, filters and robustness. `snapshots` scores still files with evaluation fixtures. `synthetic` builds seeded scenes with known pose. `video` creates synthetic AVI and measures timing and recovery. `render.ps1` rasterizes source PDFs. |
| `tests/*` | `test_core` covers geometry, profiles, normalization, A–Z, vote, word rules and alpha. `test_system` covers all supplied cases, no-grid scenes, lines/rotation, blur rejection, states/occlusion/replacement and simulated CLI workflows. |

Frame flow is `VideoSource → app.run → Engine.process → detect → Grid → observe/decode → orient/vote/search → overlay → dashboard`. Tracking uses previous grayscale frame and saved point anchors to update the selected `Grid`. All letter recognition and word-search data are attached to a `Solution` for that grid. The current mask is applied at composition time to the cached layer. Evaluation modules depend on the solver. There is no runtime dependency on evaluation modules.

Six lecture notebooks and supporting images were reviewed. Lab 2's `lecture1_computer_vision.ipynb` covers I/O, channels, transforms and thresholding. Lab 2/3 covers Gaussian/median filters, morphology, edge operators and warps. Lab 4 covers skeletons and frequency filtering. Lab 5 covers interpolation, image pyramids, contours and Hough. Lab 6 covers corners, template matching, SIFT/ORB and homography. Lab 7 covers segmentation, adaptive thresholding, subtraction and movement. For the maintained pipeline prioritize Labs 2/3, 5, 6 and 7. The notebooks are references and must remain unchanged.

## 4. Computer vision pipeline in current code

| Stage and location | Inputs → outputs and purpose | Implementation and parameters | Limits |
|---|---|---|---|
| Capture, `source.VideoSource` | Index, path or directory → BGR frames. | `cv.VideoCapture`, with optional DSHOW/MSMF. Request 1280×720/30. `read()` timed separately. Stills use `imread`. Release in context exit. | Synchronous loop, missing freeze/placeholder detection, no explicit device timestamps. |
| Preprocess, `preprocessing` | Original BGR → grayscale and processed search image. | Longest side ≤960 for detection using `INTER_AREA`. Default Gaussian 3×3 σ=.75. Median 3 and bilateral (5,40,4) alternatives. Detection binary inversion via adaptive mean, block 35, C=10. | Thin/overexposed borders or watermarks may break at reduced scale. |
| Threshold and remove lines, `ink/strip_lines` | Warped gray → white-ink binary. | Normalize by grayscale closing estimate with denominator ≥1 then inverse Otsu. Reader block is the next odd integer at or above half the cell pitch. Alternatives global Otsu or local mean/Gaussian with C=10. Open horizontally/vertically using one-fifth side length, dilate 3×3 and delete detected line ink. | Hard shadows, bowed lines and attached strokes can defeat cleanup. |
| Candidates, `detector.detect/refine` | Reduced mask, original gray → candidate quads. | `RETR_LIST` contours, `approxPolyDP` at .018 perimeter, convex 4 vertices, area ≥max(3600,1.2% pixels), min side >.26 max, area >.28 max side². Angle sort about centroid and provisional min x+y first corner. Map with (q+.5)/scale-.5. `cornerSubPix` max 25 iterations, .02 epsilon, radius max(3,round(4/scale)). Skip near borders or for excessive moves. Deduplicate close centers. | Expect a connected enclosing rectangle. Watermark cut an Atlas border in a real shot. Nearby candidates can be reordered or dropped. |
| Lattice, `detector.period/lattice` | 512² provisional warped patch → row count, column count, profiles and score. | Remove lines and outer margins, smooth axis sums with 13-sample Gaussian, σ2. Correlate with negative cosine over counts 8–16 to favor ink at centers and valleys at boundaries. Each score ≥.20. Plausible component size/area, centroids within .23 pitch, ≥74% occupancy and size variation ≥.025. Select candidate nearest center by default. | Designed for centered, regular grids. Layout gaps, deduplication, glare, small far fields and unmodeled curvature hurt. Real tested dimensions are square. |
| Homography and cell map, `geometry` | Camera corners and counts → `Grid.H`, `Grid.inverse`, cells. | `getPerspectiveTransform` maps original camera pixels to rectangle `(cols*cell, rows*cell)` with endpoints 0 to size−1. `warpPerspective` uses interpolation. `Cell` holds zero-based (row,col), centroid in canonical/camera space and neighbors. Canonical points use (x,y). | Assumes planar scene. Resampling cannot make up for a tiny input glyph. Tracking homography is a distinct reference-to-current map. |
| Glyph extraction, `reader.observe/normalize` | Canonical grayscale → normalized cell masks. | Crop each tile by max(2,round(.04×pitch)). Weight connected components by area and near-center preference. Multiply weight of tile-spanning components by .03. Min area 4. Crop and preserve aspect in 22×22 inside 28×28. | Curved frame fragments short of full span, touching and disconnected strokes, and out-of-focus holes remain errors. |
| Template recognition, `reader.compare/decode` | Masks plus cached `fonts.npz` → raw/adjusted (cells,26) arrays and `Cell` results. | 13 faces from seven families, two font sizes, 676 masks. Blur (5×5,σ=.85), mean-center, unit-length, dot-product NCC. Subtract penalties for holes (.08), aspect (.08×difference), lower-right ink (.24×difference), and tail presence mismatch (.07 at .055). Max per letter across references, top 3 letters. Score ≤.25 returns `?`. Confidence combines lead strength and gap. Flags weak lead <.68 or gap <.045. | Heuristics are uncalibrated. A serif reference with a clipped component previously looked like a different letter. |
| Orientation and voting, `solve` | Rectified patch and targets → oriented `Solution` and stable letter grid. | Rotate actual pixels 0/90/180/270 CCW. Prefer exact words with mean raw >.68, then mean adjusted quality. If count ties and quality gap <.025, ambiguous. Roll corners and swap dimensions for odd turns. Vote on 3 observations with mean adjusted score minus .035×(1−plurality support). Require mean agreement ≥.88 and mean winning score ≥.78. | Zero-hit orientations may still lock on quality. Repeated blurry frames can agree incorrectly. `stabilize` refreshes matches only if the winning matrix differs, so changes to alternatives alone may leave a stale tentative path. |
| Search, `words.search` | Cells and targets → match sets. | Traverse eight neighbor directions, include start/end/direction/path. Canonicalize a path with its reverse to deduplicate palindromes. Only show tentative paths when no exact ones exist. For length ≥4 allow one alt substitution, two when length ≥9. Each differing cell confidence <.55, alternative ≥.72 within .055 of the first, mean path score ≥.82. | Relaxed matches can yield false positives. There is no CLI switch for exact-only. |
| Frame tracking, `tracker.Tracker` | Previous/current gray plus reference anchors → camera quad and flow metrics. | Shi–Tomasi ≤180 points, quality .018, spacing max(5,√area/16). Forward/backward pyramidal LK, 21² window, max level 3, 20 iterations/.02. FB error <1.4 px, ≥12 or ≥38% of points. RANSAC reprojection threshold 2.7 px, ≥64% inliers, RMS ≤1.8 px, hull covers ≥29% of area. Area ≥5000, area ratio .66–1.48, corners in view and max movement ≤.22√area. | Large displacement, blur, cropping, lighting change and lost feature distribution trigger reacquisition. Fitted RMS measures inlier fit. |
| Drift control, `Tracker.reanchor/replenish`, `Engine.process` | Current pose plus immutable reference → corrected pose. | Pose uses new-quad weight .48 for movement <1.5 px, else .93. Reanchor every 12 steps, RMS >.85 or <65 points, using small aligned patch LK (13², level 1), FB <.7 px, movement <4 px, ≥60% retained, RANSAC threshold 1.3, ≥78% inlier fraction and hull ≥38% of reference patch. Correction bounded to 4 rectified px. Replenish below 75 points when mask covers <3%. | Reanchor depends on the clean reference. Drift error on live paper lacks independent truth. |
| Occlusion and identity, `occlusion.Reference` | Aligned BGR at 24 px/cell plus clean reference → binary mask and changed flag. | Gray divided by 17² dilation, blur 5², normalized per-cell inner 18² NCC. Mask normalized diff >90 or saturation increase >37 after median signed saturation shift, requiring gray >55 for color. Open 2², close 5², block cells with correlation <.72 or average mask >42, dilate 7². Identity changed if >43% of cells correlate <.76 or median <.75. | Shadows and auto-exposure can look like occluders. A large hand may trigger identity reset. No pixel-annotated physical leak metric or reliable pen/quarter-cover pass. |
| AR and UI, `overlay/view` | Solution, mask and current pose → camera composited image, dashboard/debug. | Word HSV palette, .64-pitch solid strokes with rounded OpenCV thick-line caps and 129/255 alpha, lower-alpha dots for tentative matches. Cached premultiplied BGRA, zero blocked areas, inverse-warp to clamped original ROI and source-over compose. Screen mirror after projection. | No separate hand segmentation. Overlap, dilation and interpolation influence apparent highlight width. |

Live states are SEARCH → LOCK → READ → TRACK. Failure transitions to LOST and clears cached geometry, solution, reference and overlay. The next frame re-enters SEARCH. LOCK needs two low-motion observations. READ rejects displacement >.18 estimated pitch, Laplacian variance <35 and weakest normalized direction energy <.027 at a fixed 48 px pitch. Read retries time out after 65 tracked updates. Reference is initialized in READ and compared on later observations, but initialization does not validate that the first sample was fully unoccluded. Subsequent READ samples reject changed content or >12% suppression. Still mode goes from detect to four-way read without motion gating, voting or tracking.




## 5. Completed work and observed changes

- The initial implementation integrated T1–T5 with the Python package, native GUI, static and video fixtures, automated tests, reports and a reproducible synthetic suite. `AI_LOG.md` documents initial design decisions, including selecting by lattice instead of area alone and evaluating recognition with independent fixtures. The 190-frame synthetic full turn originally exposed drift. Reference-based reanchoring corrected it in the retained run.
- For the iPhone XR, `experiments/cameras.py` added DirectShow enumeration and OpenCV probing. `VideoSource` and `app.py` acquired a backend selector, camera dimension/FPS requests and separate read timing. `droidcam.cmd` uses the working MSMF backend and calls the existing launcher through its full batch-relative path. OpenCV DSHOW failed to open index 0. Early MSMF runs produced a DroidCam startup slate and flat green/blank frames, including blank raw payloads during diagnosis. A subsequent probe received changing imagery with the client active. The exact reason the virtual feed initially failed is unverified.
- `LiveSession` introduced real-camera session telemetry, keyed/automatic evidence capture, local phase and list changes, and solution serialization. Debug refresh is throttled in live GUI. Phase names denote operator intent and can lag the actual paper. For example, an early “Harbor” phase still showed Cedar.
- A curved Nova border survived straight-line removal and was selected as a thin I in edge tiles. `reader.normalize` now downweights full-span components and adjusts centrality weights. On the stored pre-fix Nova full-list rectification, the pre-change extraction and current extraction gave respectively 96/100 and 99/100 on single-frame offline replay. The live snapshot in that session recorded 97/100 after temporal voting. These comparisons describe one frame and one live read, respectively.
- Times Bold 26 px templates could lose entire components when the antialias threshold disconnected M, U and V, with Times regular C also affected. `experiments/templates.py` now tries thresholds 120/90/60/30 until there is one foreground component, then normalizes. The resulting `assets/templates/fonts.npz` is present. The earlier saved bank is `tmp/initial_bank.npz`. This addressed a plausible source of I/M confusion, with some Harbor errors still visible in historical artifacts.
- Whole-sheet white-balance shifts during occlusion caused near-total suppression. `occlusion.Reference.compare` now subtracts a robust median signed saturation delta before the local saturation trigger. In offline replay of three saved physical finger patches, the revised mask covered approximately 20.1%, 18.0% and 17.8% with the stored clean image as reference, versus logged 13.4%, 99.4% and 100% in those captures. That replay demonstrates removal of the all-grid saturation response on those samples. It does not measure overlap with a manually annotated obstruction. A later real roughly quarter-cover trial still lost the solution.
- Two working word lists differ from their archive copies. Atlas's `challenge` list was replaced by nine letter sequences present in the grid, with VOLCANO absent from the file. Quartz's `full` list has eight added targets, seven present and LELO absent. The actual row starts `LEOL…`. A read-only independent eight-direction character walk verified the targets against the HTML matrices. Authorship and intent of those edits are unverified.

## 6. Tests, evaluation and evidence

### Current tests and static images

Ran `python -B -m unittest discover -v` in `ocr311`. All 18 test methods executed in 5.834 s. The suite reported **three failed assertions across two methods**, with 16 methods passing completely. `test_supplied` fails for Atlas and Quartz. `test_ui_events_and_snapshot_scoring` expected TP=8/FP=0, but its evaluation labels treat nine real Atlas paths as positives outside the expected set. The test sees `(1.0,8,9)`. `experiments.truth.cases` assumes `challenge − full` is absent and every full-list entry is present. The edits violate those assumptions. `experiments.evaluate` and `experiments.snapshots` use those same cases. Preserve the existing failure evidence. Neither the old 18/18 statement nor these three assertions establish a present solver recognition regression.

The audit reran all ten supplied inputs with the original archived target strings in memory and compared against the manual example transcriptions and the v2 HTML key. Results were 10/10 correct dimensions and matrices, 1,431/1,431 letters, 114/114 exact targets, 0 false positives and 10/10 true negatives. Both example lists reject ROBOT. The archived [supplied CSV](results/supplied.csv) has the same enhanced counts. Its 1,423/1,431 raw NCC accuracy and eight confusion cases are historic, with cell coordinates and scores in [errors.json](results/errors.json), [NCC confusion](results/ncc_confusion.csv) and [enhanced confusion](results/enhanced_confusion.csv). They predate the final live-era reader changes.

The audit also generated a fresh 13×13 Tahoma Bold scene in memory with RNG seed 59183, 108° roll and 22° tilt. The solver received only the rendered frame and METEOR, ORCHID, COBALT, ZENITH, XYZZYQ. It recovered 169/169 letters, all four planted paths with correct endpoints and no match for XYZZYQ. This is a new synthetic puzzle and a runtime-independence check. The institutional physical test still needs a previously unseen printed puzzle.

### Archived synthetic metrics

| Evidence | Actual result and conditions |
|---|---|
| `timing.json`, 120-frame generated 1280×720 MJPEG | 42.73 median processing FPS, 37.87 aggregate FPS including decode and dashboard generation, p50/p95 23.40/31.15 ms. One full detection, 0.83%. 116 TRACK frames. 0.314 px mean fitted flow RMS. Independent ordered mean corner distances 0.451/0.327/0.221/0.381 px. |
| `playback.jsonl` | 21.67 median GUI playback FPS with window, waits and logging. |
| `robustness.csv` | 39/41 detected with matching dimensions, 38/41 correct orientations under the experiment's criterion. 11/11 planar rolls perfect. 60° tilt perfect, 65° 90%, 70° undetected. A 14 px pitch sample was perfect, 16 px was 94%, and tested 28–44 px were all perfect. Held-out Cambria Bold achieved 95.31%. |
| `preprocessing.csv`, `comparison.png` | PSNR, filter time and accuracy for Gaussian and impulse noise. Example impulse PSNR 15.35 raw vs 25.11 median. Under the historical uneven ramp, global Otsu scored 60% letters, each adaptive method and normalization 100%. Blur sweep at 0/45/90° and 3/7/11/15 px. |
| `turn.json`, `recovery.json` | 186 TRACK frames out of 190 with one full detection, mean independent corner error 0.706 px. Synthetic finger, quarter-area rectangle and pen had zero overlay pixels on known masks in saved test frames. A sharp shadow left about 80% of original highlighting. Synthetic replacement invalidated the cache then solved on frame 6 of the replacement sequence. |

These files contain historical measurements from the initial solver. Re-run affected experiments to update benchmark claims after changing algorithms. `experiments.evaluate` regenerates files under `results/` and currently takes its labels from mutable lists. Fix the fixture boundary or use versioned evaluation inputs before refreshing official numbers.

### Genuine iPhone/DroidCam sessions

Ten sessions contain **53,654 logged rows and 61 raw capture files** under [results/live_camera](results/live_camera). Some rows reprocess a frame after reset, and some snapshots show transitions, wrong target-list selection, blank feed or covered scenes. The counts measure artifacts. `source.json` records the initial list path, backend and reported settings. `frames.jsonl` adds actual size, per-frame state, selected shape, corners, points, timings and recognized content in TRACK. For historical scoring use **word keys embedded in each saved solution** because a list may have been edited in place later. Use `raw.png`, `rectified.png`, `ar.png`, `debug.png`, `mask.png` when present and `solution.json` for single captures. Raw scenes include personal background imagery. Use rectified crops for shared report figures or redact with owner approval. Do not upload the captures.

**Video acquisition.** The DirectShow inventory lists DroidCam Video first, then five 3uAirPlayer virtual devices. The 121-frame working MSMF probe measured **29.90 returned frames/s** at 1280×720, with 47 identical adjacent 160×90 downsampled pairs. The 61-frame working probe measured 30.02 returns/s, and the earlier 91-frame unusable probe 29.84 with 89 identical pairs. Returned frames are not necessarily unique phone exposures. Orientation was validated for readable upright and rotated papers. Independent phone exposure rate, end-to-end glass-to-glass latency and driver-mirroring behavior remain unmeasured. See [working probe](results/live_camera/MSMF_0_1797436767403382100.json) and [startup probe](results/live_camera/MSMF_0.json).

**Puzzle reads.** Selected saved runs scored against the independent matrices with the target strings actually present in each capture. Exact found counts exclude tentative matches. There were zero false positive targets on these selected captures. This sample selection does not imply the same recall throughout either session.

| Physical puzzle | Challenge or course-size evidence | Full-list or custom evidence |
|---|---|---|
| Atlas 8×8 | Session `1797436358083195500` frame 1912, **64/64**, 8/8 exact, VOLCANO absent. Earlier frame 884 gave 61/64, 6 exact and 2 tentative. | Same session frame 2249, 64/64 and 8/8. Session `1797438735201986500` frame 141, 64/64 and 9/9 on the subsequently edited list, all nine independently present. |
| Nova 10×10 | Session `1797436358083195500` frame 3727, **96/100**, 7/9 exact, ASTEROID absent. | Frame 4348, **97/100**, 8/10 exact. ECLIPSE and SATURN missing in both. |
| Cedar 12×12 | Session `1797436770246876600` frame 5930, **144/144**, 9/9 and DESERT absent after selecting Cedar from two grids. Earlier challenge runs in the first session had 131/144 and 140/144 with 6/9 and 8/9 exact. | Session `1797436358083195500` frame 7867, **144/144**, 12/12. At the end of the later movement trial Cedar still detected at 12×12 but frame 7798 was 117/144 and 4/9 exact. |
| Harbor 14×14 | Session `1797436770246876600` frame 22, **195/196**, 9/9 exact, SUBMARINE absent. | Frame 277, **193/196**, 12/14 exact plus tentative DOLPHIN and LIGHTHOUSE. |
| Quartz 16×16 | Session `1797436770246876600` frame 1548, **256/256**, 9/9 exact, DATABASE absent. | Frame 1706, **256/256**, 18/18 original. Later session `1797451119331244100` frame 433, **256/256**, 25/25 present plus absent LELO on the 26-target extended list. |

Some other frames show Orion and Maple, e.g. first session captures 6254 and 6882, with Cedar's words active. Those runs are not own-list accuracy tests. Summit has supplied-image evidence. An independently sourced physical puzzle and full-suite consistent conditions remain unverified.

**Timing on logged 720p streams.** The app's interval samples are measured around processing loop iterations, with GUI/debug and I/O from adjacent iterations, and can fluctuate below the camera inter-frame period due to buffering. `1000/median(interval_ms)` is the median-interval FPS. Aggregate rate is frames divided by total sampled time. `engine_ms` excludes acquisition, window work and evidence serialization.

| Sample window | Rate and timing | Tracking |
|---|---|---|
| Cedar stable, `1797436770246876600` frames 5930–6222 | 33.17 median-interval FPS, 24.91 aggregate FPS. Engine p50/p95 10.57/14.64 ms. Full-loop 30.14/72.46 ms. Read call 4.38/21.91 ms. Flow 5.30/7.30 ms, projection 2.50/4.20 ms. | 293/293 TRACK with 0 full detections. Fitted RMS p50/p95 0.17/0.43 px. Ordered corner frame steps p50/p95 0.51/3.73 px, a displacement proxy that includes paper motion. |
| Cedar motion, same session frames 6223–7792 | 31.83 median-interval FPS, 24.13 aggregate FPS. Engine 10.23/19.85 ms. Conditional stage p50/p95 in ms were detection 3.88/7.17, read 43.82/188.01, flow 5.39/7.79, projection 3.29/6.04. | 815/1,570 TRACK. 577/1,570 full detections (36.75%) while moving and reacquiring. 27 LOST entries including setup failures. Eight interrupted TRACK runs recovered in 1.00–7.83 s with median about 2.97 s. Includes owner movement and repositioning. |
| Quartz, `1797439350224383900` entire 968 rows | 28.80 median-interval FPS, 21.92 aggregate FPS. Engine p50/p95 15.47/20.22 ms. First logged frame to first TRACK 1.134 s, or .894 s from successful LOCK frame 5. First read stage 406.57 ms. Includes a failed initial lock. | 957 TRACK rows, five full detections (0.52%). Fitted RMS p50/p95 0.11/0.12 px. |

The stable windows exceed 15 median FPS and stay below 20% full detections. Median RANSAC inlier ratio was 1.0 in the indicated stable and motion windows, among points surviving forward/backward filtering.

**Real robustness events.**

- **Two grids.** `1797436770246876600` shows candidate count 2 and a change of active grid via N. Around frame 5577 it records Atlas 64/64 with eight exact matches, then frame 5616 Cedar 144/144 with the Atlas list and zero matches. After changing to Cedar's list and cycling again, frame 5930 reports 144/144 and nine exact. Visual diagnostics show a single projected grid at a time. Earlier frames with a DroidCam watermark crossing a border lost one candidate despite both sheets being visible.
- **Movement and blur.** The owner performed pan, vertical shifts, roll, tilt and distance changes. The annotated motion phase includes intermittent loss and a poor read after moving farther away or refocusing. The audit cannot isolate a physical failure threshold for each component or attribute all errors exclusively to blur. A programmed severe-blur gate was tested with synthetic frames.
- **Occlusion.** Older 10%-intent finger trial ranged from a useful local mask to near/total suppression (frames 9285, 9462 and 9701 of session `1797436770246876600`). In `1797437272637383900`, the 15%-intent retry had tracking losses, with the owner also reporting that visible portions stayed drawn in one attempt. A later approximately 25%-intent cover caused widespread masking and `Content changed` LOST at frame 3735, with a successful return on uncovering. Some saved quarter-phase shots show partial masking or no obstruction. The percentage is operator intent. The suppressed-area metric includes dilation and false masks. There is no independent hand silhouette, repeatable 25% pass, or confirmed physical pen result. Reference immutability during a TRACK run follows from code. The cache can be reinitialized after a loss while a partial occluder is still in view.
- **Lighting.** `1797437272637383900` frames 5758 and 6380 show a dark Atlas and visible overlay. Dim hold 7228–7520 retained TRACK for 293 frames with 64/64 and 8/8 on the saved matrix, and zero detection. Earlier dim acquisition was intermittent. Lighting ratios, auto-exposure configuration and clean half-shadow control are unverified.
- **Removal and replacement.** In `1797437272637383900`, the removal phase first logged LOST/Content changed at 8351, then 2,622 SEARCH rows through 10973. The engine's LOST path returns the original frame and clears the old overlay. Several inter-puzzle transitions and list switches solved a different matrix, with examples above. A controlled immediate physical swap tracked frame by frame without manual list intervention and a dedicated ordinary-text-page physical rejection are still needed.

Older `README.md`, `AI_LOG.md` and `docs/TESTING.md` retain pre-live status and/or pre-edit word results. This handoff supersedes those points. Direct evidence includes [Atlas](results/live_camera/1797436358083195500/0001912_atlas_stable_1797436426491927700/solution.json), [Cedar diagnostic](results/live_camera/1797436770246876600/0005930_pair_cedar_selected_1797437031333134500/debug.png), [Nova](results/live_camera/1797436358083195500/0004348_nova_full_1797436519075569900/solution.json), [Harbor](results/live_camera/1797436770246876600/0000277_harbor_full_1797436784215421500/solution.json), [Quartz extended](results/live_camera/1797451119331244100/0000433_baseline_1797451146641130500/solution.json) and [live phase logs](results/live_camera/1797437272637383900/frames.jsonl).




## 7. Requirement traceability against the original PDF

The statuses apply to the stated scope of each requirement. Verified measurements are tied to the named fixtures or runs. Requirements with missing proof under field conditions retain an open status.

| Scope and original requirement | Status | Implementation and evidence |
|---|---|---|
| General, pp. 2–3. Classical methods, uppercase black-framed 8×8–16×16, ignore surrounding text, input 5–10 targets including possible negatives | Completed and verified | Runtime import audit, dynamic dimensions and recognition on ten supplied cases and fresh rendered 13×13. |
| General, p. 3. At least 15 median FPS at 1280×720 on live camera or file | Completed and verified | Synthetic file GUI 21.67 FPS. Real 720p Cedar 33.17 median-interval/24.91 aggregate in a stable window, Quartz 28.80/21.92 across the cited run. |
| General and p. 8. Live on new puzzle and list with team understanding | Implemented but not fully verified | Runtime accepts independent pixels and targets. New synthetic passed. Owner's test-day puzzle and individual examination remain open. |
| T1. Shared source for webcam, video and image folder with status, frame/stage timing, quit, pause and snapshot | Completed and verified | Native DroidCam frames, real saves, synthetic AVI and mocked control/cleanup tests. Independent laptop webcam index remains unknown on this host. |
| T1. Reduced detection input with full-quality reading | Completed and verified | Detector scales to longest side ≤960. Grid.warp reads original gray. Code and supplied tests. |
| T1. Gaussian/median/bilateral PSNR, speed and accuracy comparison | Completed and verified | `preprocessing.csv` and `comparison.png`, archived controlled noise experiments. |
| T1. Otsu vs adaptive under uneven light and artificial motion blur | Completed and verified | Reproducible `experiments.evaluate.preprocess` with saved comparisons and three blur directions. |
| T1. Live variation and around ten captured images with readability evaluation | Partially implemented | 61 genuine acquisition files, several scored, with motion, scale, tilt, dark/lighting evidence. Curate a labeled ten-image subset with comparable conditions and score it systematically. |
| T2. Grid frame contours, convex quadrilaterals, content to distinguish frame from paper | Completed and verified | `detector.detect/lattice`, ten supplied grids including two per printed page. Live candidate cycling examples. |
| T2. Consistent corner order, subpixel refinement, warp and inverse | Completed and verified | Round-trip unit test, saved overlays and independent corner measurements on synthetic video. |
| T2. Unknown row/column counts from ink profiles and/or internal lines, square cell rectification | Completed and verified | Projection counts and component evidence. Unit profiles 8–16, lined grid integration, both dimensions inferred. |
| T2. Cell row/column indices, current image-space center and eight-neighbor map | Completed and verified | `geometry.Cell/cell_map/update_centers`, unit tests and solution JSON. |
| T2. Reject scenes without grids, including blank/text pages | Implemented but not fully verified | Blank, unrelated text and rectangle tests pass in automated scenes. Physical removal logged SEARCH. Dedicated ordinary printed text run still needed. |
| T3. Connected-component isolation, consistent templates from at least four fonts, confidences and three alternatives | Completed and verified | 676 static glyph masks, same normalization, `test_templates`. |
| T3. Similar-letter feature experiment, confusion matrix and at least five errors | Completed and verified | Hole count, aspect and lower-right shape penalties. Historic NCC O/Q, Maple R/H and R/P, Summit F/E failures analyzed in `docs/TESTING.md`. |
| T3. Four orientations, decision prioritized by number of credible words | Completed and verified | Actual pixel rotations, count priority and quality tie-break. Supplied and rotated tests. |
| T3. Search exact words in eight directions, return starts/directions/path, multiple/crossing matches and palindromes | Completed and verified | `Match` and `search`, tests including overlaps, signatures and four palindrome paths. |
| T3. Tolerant 1–2 replacements on uncertain cells and mark tentative distinctly, reject absent words | Completed and verified | Confidence/margin thresholds, dotted overlays, unit tests and archived negatives. Current test harness's negative-label drift is a separate open issue. |
| T4. Explicit five states, state shown and recovery when grid is lost | Completed and verified | `Engine`, UI, full state progression in live logs and reacquisition records. |
| T4. LK and RANSAC homography or feature method, re-detect on low points/high error, ≤20% detection in stable scenes | Completed and verified | `Tracker`, synthetic 1/120, live Cedar 0/293 and Quartz 5/968. Unstable windows can exceed 20%. |
| T4. Stability/blur gate, multi-frame voting, cached search and puzzle-change detection | Implemented but not fully verified | Synthetic severe blur and replacement tests pass. Live disappearance clears overlay. A reproducible direct physical swap and frame-level blur measurements are missing. |
| T4. Rotation, tilt and distance robustness, measure minimum cell pitch and maximum tilt | Implemented but not fully verified | Synthetic angle/pitch sweep and continuous-turn run. Full controlled physical sweep and minimum usable pitch/angle remain unmeasured. |
| T4. Continue tracking with up to roughly 25% occlusion, handle shadows and lighting | Partially implemented | Synthetic quarter pass and some real partial masks. A real approximately quarter-cover trial lost TRACK, and shadows or camera auto-exposure can suppress legitimate paths. |
| T5. Cached colored, translucent rounded highlights, visibly different tentative marks | Completed and verified | `overlay.layer`, alpha unit test, saved output with exact and tentative overlays. |
| T5. Projection via inverse warp onto source, temporal smoothing and mirror option | Completed and verified | `overlay.project`, pose smoothing, supplied comparisons, synthetic mirror playback and physical overlays in normal mode. Mirrored driver input remains an unverified setup. |
| T5. Status of found/missing, current state, colors and FPS | Completed and verified | `view.dashboard` and real screenshots. |
| T5. Occlusion suppresses highlights on a hand; measure corner reprojection errors | Partially implemented | Ground-truth synthetic corner and object-mask evidence. Control physical hand/pen cases and independent corner measurements remain open. |
| T5. One module command, debug and reset | Completed and verified | `python -m ar_wordsearch --source 0 --words words.txt` entry, debug/reset/cycle tests and live saved evidence. |
| Deliverables, p. 8. Organized Python package, README, requirements, unit tests | Partially implemented | All files present. README is behind live behavior and mutable lists currently break three assertions. |
| Deliverables, p. 8. Real snapshots and measurements in CSV/JSON | Partially implemented | JSON/JSONL and PNG evidence exist. A curated reproducible physical evidence set and summary for submission are outstanding. |
| Deliverables, p. 8. AI log with per-task accepted/rejected assistance | Partially implemented | Initial decision log present. Add live-era changes, current audit findings, limitations and actual contributor attribution. |
| Deliverables, p. 8. Final 3–5-page report PDF with contributions, methods and experiments | Not implemented | `docs/SUBMISSION.md` gives an outline. No final submission report found. |
| Deliverables, p. 8. Continuous 2–4-minute live screen recording | Not implemented | Plan exists. `motion.avi` is a generated benchmark. No live submission video found. |
| T6, pp. 6–7. Optional manual NumPy homography/warp/NCC/morphology exercises | Not implemented | `docs/SUBMISSION.md` identifies future work. |
| B1, p. 7. Bonus Arabic isolated glyph body-plus-dots reading, matching and evaluation | Not implemented | A–Z restriction in `load_words` and ASCII template bank. |
| B2, p. 8. Bonus bent-path search with no repeated cells, pruning, navigation, drawing and performance | Not implemented | Current search maintains one straight direction and N switches grids. |

## 8. Runtime independence and academic restrictions

The runtime modules import only the standard library, NumPy, OpenCV and other `ar_wordsearch` modules. They derive dimensions, corners, orientation and glyphs from the actual image. Paths are generated by traversing the computed letters, and target words influence orientation. Target words are an allowed input, including in the example and DroidCam launchers. Constants are thresholds, size ranges, kernel sizes and camera request defaults. No runtime import or data access reaches the answer HTML, solution PNG/JPG, original PDFs, fixed matrices, known word locations, test transcriptions, notebook outputs, archives or generated results. `live.py` writes runtime observations and optionally accepts a local control file that can point to a word list.

`assets/templates/fonts.npz` is the only constant visual recognition reference loaded by `reader.templates`. It contains rendered A–Z examples in variations of Arial, Times New Roman, Courier New, Verdana, Calibri, Consolas and Segoe UI. The template generator uses Windows font files with fixed sizes, binarization and the same normalization as the runtime. There is no model training procedure, learned weights, ML classifier, external OCR package, online lookup or network runtime call. A preinstalled scikit-learn does not enter the execution path. The sampled held-out fonts and new generated 13×13 test show generalization within the assumptions of a regular framed, printed grid.

Labels in `experiments.truth`, the HTML, supplied solutions, archive word lists, generated synthetic boards, expected coordinate paths and saved `solution.json` are evaluation materials. Keep those behind the evaluation boundary. Historical examples with a modified list do not encode answers into runtime. They do show why the benchmark must compute expected presence independently.

## 9. Remaining work in priority order

| Priority and problem | Relevant files and recommended work | Acceptance criteria |
|---|---|---|
| **P0. Repair test-label provenance** | `experiments/truth.py`, `tests/test_system.py`, `experiments/evaluate.py`, `experiments/snapshots.py`. Version evaluation fixtures from the original archives or derive expected presence with an independent path scan of the reference matrix. Preserve both edited operator lists and historical results. Record literal target strings or a version/hash in new runs. Avoid using `words.search` for its own ground-truth labels. | `python -m unittest discover -v` passes without discarding either failure case. Original challenge explicitly tests VOLCANO absent. Edited Atlas positives and extended Quartz's `LELO` negative receive correct labels. Report exact versus tentative matches separately. |
| **P1. Improve physical occlusion and cache safety** | `occlusion.py`, `tracker.py`, `engine.py`. Replay archived cover attempts. Distinguish exposure changes, local occlusion and globally changed identity using unaffected-cell consensus. Check point distribution around an occluder. Gate clean reference creation until sufficient stable unoccluded evidence. Preserve immediate stale-overlay removal when identity actually shifts. | Repeat physical finger, hand and pen at roughly 10%, 15%, 25%. Annotate object silhouettes and count leaked overlay pixels plus visible-path recall. Document continuity and recovery. Major removal/replacement recovers with no old colored paths. |
| **P1. Reduce movement and small/low-quality read failures** | `detector.py`, `reader.py`, `engine.py` and `tracker.py`. Replay Nova's bent edge, Cedar's far/blurred error frames and DroidCam watermark boundary crossings. Strengthen quality gating and border handling based on those pixels and preserve existing good paths. Evaluate whether short-term motion recovery needs a bounded correction before declaring LOST. | Improve wrong letters, failed tracks or stale alignment on reproducible affected frames. Maintain the supplied 1,431/1,431 baseline and correct absent diagnoses. Collect independently labeled angles and original cell pitch on real paper. |
| **P1. Harden camera and candidate selection** | `source.py`, `app.py`, `live.py`, `detector.py`. Add diagnostics for driver slates/frozen frames, actually delivered settings, and explicit visible source identity. Preserve candidate by spatial similarity across successive detections when two pages move. Handle malformed `command.json`, failed summary writes, and paused live list changes without pairing a stale display with new metadata. Several sessions leave `latest.tmp`. The reason is unverified, so reproduce Windows sharing/replace behavior before assigning cause. | Startup visibly identifies a feed stall and supports clean recovery, verified camera release, both grids cycle predictably with correct lists, and session logging survives malformed commands or a transient sharing failure. |
| **P1. Finish physical acceptance and reproducibility** | `results/live_camera`, `experiments/cameras.py` and `snapshots.py`. Use an unseen print with independently authored truth. Test direct replacement and ordinary text, representative hard shadows, size and tilt ramps, stable tracking, and annotate independent image-space corners. Save structured run versions and curated snapshots. | At least ~10 scored, genuine, documented captures. Reproduce ≥15 median FPS and ≤20% stable full detections with stage timings. Quantify alignment and capture-to-display latency separately if sensor timestamps or a visible time reference become available. |
| **P2. Finish submission and update documentation** | `README.md`, `docs/TESTING.md`, `docs/REQUIREMENTS_TRACEABILITY.md`, `docs/SUBMISSION.md`, `AI_LOG.md`. Reconcile launcher defaults and live evidence, clearly record current regressions and AI changes, write final report with actual member contributions and record the real interface. | 3–5-page final PDF, 2–4-minute uncut live recording, reproducible CSV/JSON metrics and screenshots with privacy-safe framing, team ready for individual defense. |
| **P3. Optional extensions** | `docs/SUBMISSION.md`, keep T6 NumPy coursework, B1 Arabic and B2 free paths isolated. Profile/simplify telemetry only after measured need. | Optional extensions have independent tests and satisfy their own rubric without degrading T1–T5 or changing the required command. |

## 10. Starting instructions for Claude

1. Read `AGENTS.md`, this handoff, the official PDF (especially pp. 3–6 and 8) and `docs/SUBMISSION.md`. Read `engine.py`, `geometry.py`, `tracker.py`, `occlusion.py`, `reader.py` and `app.py` before modifying behavior. Treat older timing and completion claims as dated observations.
2. Use the existing `ocr311` interpreter from the workspace. Keep original references/lectures, all live evidence, both edited word lists and the current bank intact until you have a verified migration or backup with owner intent. Preserve `H` as camera-to-canonical, `inverse` as canonical-to-camera, row/column conventions and the original CLI. Keep scoring fixtures out of runtime.
3. Reproduce the current three assertions first and fix benchmark provenance in a small change. Keep pre-change results for comparison and confirm the ten original-list image cases against the archive. Run the required suite and regenerate only the affected experiments after algorithm edits, using a distinct output or backed-up results directory.
4. Work next from one observed camera failure at a time. Start with the quarter-cover sequence and the Nova/Cedar failure captures. Use saved camera images for deterministic replay, then verify fixes with the owner on the actual iPhone feed. Keep code, synthetic proofs, live results, and physical actions unambiguously attributed.
5. Finish the evaluation/report/showcase without rebuilding the application. Carry the remaining requirements and their measured evidence into the final submission and AI disclosure.

## ملخص بالعربية

يعمل المشروع بالرؤية الحاسوبية التقليدية على الصور والفيديو وبثّ الآيفون عبر DroidCam ‏(MSMF، الفهرس 0، ‏1280×720). نجح التعرّف على الألغاز العشرة المرفقة عند استخدام القوائم الأصلية، ونجح العرض الحي على عدة أحجام. بقيت انقطاعات عند الحركة والحجب الكبير. تقرير التسليم النهائي وفيديو العرض المستمر واختبار لغز مطبوع جديد ما زالت مطلوبة.

على Claude البدء بإصلاح مرجعية الاختبارات، لأن تغيير قائمتَي Atlas وQuartz سبّب ثلاثة إخفاقات في التقييم. بعدها يحلّل اللقطات الحقيقية لتحسين الحجب والاستعادة، ثم يعيد الاختبار على الكاميرا ويوثّق النتائج الفعلية مع الحفاظ على الكود والمواد الأصلية.
