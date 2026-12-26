# Architecture

One Python process, one loop, no threads of our own. A frame goes in, the same frame with the drawing comes out.

## 1. The whole program

```text
                         words.txt
                             |
 camera / video / images     v
        |               +---------+      state, words, stage times
        v               | Engine  |--------------------------------+
  +-------------+ frame |         | frame + drawing                v
  | VideoSource |------>| process |------------------------> view.dashboard --> window
  +-------------+       +---------+                                |           snapshots
                             |                                     v
                             |                                 log (JSON lines)
     +-----------------------+------------------------+
     |                       |                        |
 find the page          read the page           follow the page
 detector, geometry     reader, solve, words    tracker, occlusion, memory
 preprocessing          (once per puzzle)       (every frame)
 (only when needed)                                   |
                                                      v
                                              overlay.project
```

## 2. Modules

| Module | Responsibility | Knows nothing about |
|---|---|---|
| `app` | Command line, loop, keys, files | how anything is recognized |
| `source` | Frames from camera, video or images. Word file | the engine |
| `engine` | Five states. Decides which stage runs in this frame | pixels of letters |
| `preprocessing` | Gray, filters, thresholds, line removal | grids |
| `detector` | Frame, rows, columns, corners | letters |
| `geometry` | Corners, homography, cells, neighbours | images |
| `reader` | Cell image to letter, confidence, candidates | words |
| `solve` | Four orientations, voting | movement |
| `words` | Search in eight directions | images |
| `tracker` | Movement from frame to frame | letters |
| `occlusion` | Same page? What covers it? | how the page was found |
| `memory` | Solved puzzles, finding them again | the current state |
| `overlay` | Drawing and projection | states |
| `view` | Status bar, stage times, debug picture | the algorithms |
| `live` | Evidence of a camera session | the result. It may fail without stopping the program |

The package never imports `experiments`, `tests`, or anything from `references`.

## 3. From start to end of the program

1. `run.cmd` or `droidcam.cmd` activates `ocr311` and starts `python -m ar_wordsearch`.
2. `app.main` reads the options. `load_words` reads the word file. `Engine` is created and starts OpenCL once, so that this delay does not happen later.
3. `VideoSource` opens the camera (1280 × 720 requested). With `--live` a `LiveSession` folder is created.
4. Loop for every frame: `Engine.process` → `view.dashboard` → log → `imshow` → `waitKey` → react to the key.
5. Q, Esc or closing the window leaves the loop. `ExitStack` closes the log, writes an open loss record and releases the camera, also after an error.

## 4. One frame, in each state

```text
                      first page found          2 calm, sharp frames
        +--------+ ----------------------> +------+ -------------> +------+
 start->| SEARCH |                         | LOCK |                | READ |
        +--------+ <--+                    +------+                +------+
          ^   |       |                       |  |                  |   |
          |   |       |       follow failed,  |  | known page       |   | 3 frames agree
          |   |       |       > 65 frames     |  | recognized       |   |
          |   |   +------+ <------------------+  |                  |   |
          |   |   | LOST | <---------------------|------------------+   |
          |   |   +------+ <------------+        |                      |
          |   |       |                 |        v                      v
          +---|-------+                 |     +-------------------------------+
              |  next frame             +-----|            TRACK              |
              +------------------------------>|  pose verified in every frame |
                 stored page found again      +-------------------------------+
```

| State | What runs | What is drawn | Leaves when |
|---|---|---|---|
| SEARCH | Detection. If puzzles are stored: outline comparison, then ORB | nothing | a grid is found → LOCK. A stored page is found → TRACK |
| LOCK | Optical flow, sharpness and rest check | nothing | two good frames → READ. Too long or page lost → LOST |
| READ | Corner check, four orientations, then two more readings | nothing | three votes agree → TRACK. Doubt → LOST |
| TRACK | Coarse search, flow, RANSAC, comparison with the stored page, projection | the words | pose not trusted and rescue failed → LOST |
| LOST | Lasts one frame. The pose is deleted, the solution is kept | nothing | → SEARCH |

Single images (`still=True`) skip the state machine: detect, read once, draw. The state shown is READ.

## 5. The life of a solved puzzle

```text
READ ----> Solution ----------> layer() ----> overlay canvas ---+
  |        letters, words       drawn once                      |
  |                                                             v
  +------> flat page image ---> Puzzle = solution + canvas + reference + ORB codes
                                  |            ^
                                  |            | a clearly sharper view replaces the image
        every TRACK frame:        |            | (Engine.improve), letters are read once more
        inspect -> view ----------+------------+
                                  |
        LOST: pose deleted, Puzzle kept in Engine.known (newest 3)
                                  |
        found again -> resume ----+        R or N: everything forgotten
```

Reading happens once per puzzle, not once per frame. In the two live sessions of 18 December the pages were read once and once after one rejected attempt, for 1547 and 855 tracked frames.

## 6. Coordinate systems

| System | Unit | Used by |
|---|---|---|
| Camera image | pixel (x right, y down), 1280 × 720 | frames, corners `Grid.q`, drawing |
| Reduced image | camera × scale, at most 960 wide | only inside `detect`. Back with (p + 0.5) / scale − 0.5 |
| Flat page | 48 pixels per cell | reading, the canvas |
| Comparison page | 24 pixels per cell (`PITCH`) | `occlusion`, page points of the tracker |
| Coarse image | camera / 4 | `coarse_shifts` |
| Cells | (row, column), from 0 | search, matches, JSON |

```text
   camera corners q0..q3                       flat page
        q0 ______ q1          H               (0,0) ________ (w-1,0)
         /       \      ------------->             |        |
        /         \     <-------------             |        |
    q3 /___________\ q2    inverse           (0,h-1)|________| (w-1,h-1)
```

`q0` is the corner at the top left **of the text**, not of the image. After the orientation is known, `Grid.rotated` renumbers the corners. Example: cell (1, 2) has its centre at (2·48 + 24, 1·48 + 24) = (120, 72) on the flat page. `Grid.inverse` gives its position in the camera image.

Mirroring (`--mirror`) happens at the very end, so all calculations use the unmirrored image.

## 7. Main data structures

| Class | Fields | Created by | Changes |
|---|---|---|---|
| `Config` | cell, detection_width, threshold, smoothing, votes, min_sharpness | `app.run` | never |
| `Grid` | q, rows, cols, cell, H, inverse | `detect` | corners in every frame |
| `Cell` | row, col, center, camera, neighbors, letter, confidence, top, flags | `cell_map`, `decode` | camera position in every frame |
| `Match` | path, direction, uncertain | `search` | never |
| `Solution` | grid, cells, matches, rotation, ambiguous, quality | `orient` | letters after voting or a sharper view |
| `Puzzle` | solution, overlay, reference, anchor, pattern, keyframe, features | `Puzzle.learn` | replaced by a better one |
| `Reference` | normalized page, cell signatures | `Puzzle.learn` | never |
| `View` | mask, covered, agreement, legible, verdict | `Reference.view` | new in every frame |
| `Tracker` | page points, last image, pose, inlier ratio, error | `begin`, `store`, `resume` | every frame |

## 8. Files

```text
ar_wordsearch/      the application (15 modules)
assets/templates/   676 rendered letter images
assets/word_lists/  word files of the supplied puzzles
assets/examples/    the two official examples
assets/print/       printable pages
assets/validation/  unseen puzzle and text page for the physical session
experiments/        measurements, never imported by the application
tests/              unit and integration tests
results/            measured results (CSV, JSON, images). live_camera/ is private
docs/               documentation
references/         assignment, official examples, puzzle pages and answer key
```

## 9. Errors and recovery

| Event | Reaction |
|---|---|
| Camera, video or word file cannot be opened | Short message, exit code 2 |
| Camera stops during the run | Message "Capture or decoding failed", files are closed |
| No grid in the image | SEARCH, text "No regular letter grid", nothing is drawn |
| Corners not confirmed by the letters | Back to SEARCH, "Corners unclear" |
| Two orientations equally good | "Orientation unclear", nothing is drawn |
| Unclear view while tracking | At most 4 frames with the old answer, only if the page hardly moved |
| Pose fails a check | Rescue in the same frame, else LOST. The drawing disappears at once |
| Another page in the old place | Drawing disappears at once. Read after three clear frames |
| Writing the log fails | One message, the program continues |

The main rule: **better no drawing than a wrong one.**

## 10. Where the time goes

Median per stage in the three camera sessions of 17 and 18 December (Intel i5-10500H, debug window open):

| Stage | Runs | ms (median / 95%) |
|---|---|---|
| gray | every new frame | 1.1 / 2.2 |
| flow (coarse search, LK, RANSAC) | every tracked frame | 8.6 / 11.7 |
| verify (comparison with the stored page) | every tracked frame | 5.4 / 15.6 |
| project | every tracked frame | 4.8 / 9.2 |
| detect | only without a pose | 2.8 / 11.5 |
| features (ORB) | only if the outline did not help | 19.0 / 22.4 |
| read (first time: four orientations) | once per puzzle | 79 / 343 |
| repeated camera image | about a quarter of the frames | 1.0 / 2.3 |
