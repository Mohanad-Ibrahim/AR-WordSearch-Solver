# Final project status

State of 24 December 2026. The program is frozen at commit `b2c35ac`. Checked against the eight-page assignment (`references/CV_Final_Project_AR_WordSearch_Description.pdf`), the source, the tests and the saved results.

**Software: complete.** Every mandatory requirement of T1–T5 is implemented and tested automatically. No mandatory software task is open.
**Open: a camera session without the debug window, the video and the team information.** These need people (section 4).

Status words: **Verified** = implemented and shown with evidence that fits the requirement. **Needs physical check** = implemented and tested on files, not yet confirmed with the camera in this version. **Partial**, **Missing**, **Optional**.

## 1. Requirement audit

### General rules

| ID | Page, section | Required | Implementation | Evidence | Status | Remaining |
|---|---|---|---|---|---|---|
| G1 | p.2 warning, p.3 General Rules | Classical vision only. No deep or machine learning, no trained classifier, no OCR | Imports: standard library, `cv2`, `numpy` | Import and keyword search, [compliance result](LECTURE_TRACEABILITY.md#compliance-result) | Verified | – |
| G2 | p.3 | Capital letters in a black frame, 8×8 to 16×16, size unknown, title and list ignored | `detector.detect`, `lattice`, `period` | 8, 9, 10, 11, 12, 14 and 16 cells read live, 13 and 15 on files | Verified | – |
| G3 | p.3 | Word file, one per line, 5–10 words, one may be absent, eight directions | `source.load_words`, `words.search` | `test_directions`, 10 of 10 absent words rejected | Verified | – |
| G4 | p.3 | No library that reads letters or finds grids. No copied project | Own code on OpenCV primitives | Source review | Verified | – |
| G5 | p.3 | One command, camera or video at 1280×720, median ≥ 15 FPS | `__main__`, `app.run` | Live with the debug window: 27.9, 23.3, 18.4, 17.8, **13.9**, 19.4 and 19.0 FPS (the last two while tracking). Video file: 36.5 FPS without a window, 20.2 to 21.4 with it | **Partial.** One of seven live sessions was too slow, cause unknown | Measure live without the debug window |
| G6 | p.3 | AI assistants documented and understood | [AI_LOG.md](../AI_LOG.md), study guides | File present | Verified (document) | Every member studies the project |

### T1 Video pipeline and preprocessing (page 3)

| ID | Required | Implementation | Evidence | Status | Remaining |
|---|---|---|---|---|---|
| T1.1a | One class for camera, video file, image folder | `source.VideoSource` | `test_inputs`, live sessions | Verified | – |
| T1.1b | Loop with FPS counter **and the time of every stage** | `view.status_bar`, `view.footer` | `test_state_and_rate_are_shown`, `test_time_of_every_stage_is_shown`. Seen on the stored screen of 21 December | Verified | – |
| T1.1c | Keys for exit, pause, snapshot | `app.run` | `test_ui_events_and_snapshot_scoring`, `test_paused_video_and_release` | Verified | – |
| T1.1d | Detection on a reduced copy, reading on the full frame | `detect`, `Grid.warp` | Source, `test_supplied` | Verified | – |
| T1.2a | Compare Gaussian, median, bilateral: PSNR, time, effect on letters | `preprocessing.smooth`, `experiments.evaluate` | `results/preprocessing.csv` | Verified | – |
| T1.2b | Otsu against adaptive under uneven light | `preprocessing.ink` | 60% against 100% of the letters | Verified | – |
| T1.2c | Synthetic motion blur | `experiments.evaluate.blur` | 12 cases in `preprocessing.csv` | Verified | – |
| T1.3 | Printed page in front of the camera, different rotation, distance, light. About 10 snapshots, reading accuracy | `--live`, key S, `experiments.snapshots` | 67 live photographs, 63 of 78 pages read, 97.8% of their letters, [snapshots.csv](../results/snapshots.csv) | Verified | – |

### T2 Grid detection and perspective (page 4)

| ID | Required | Implementation | Evidence | Status | Remaining |
|---|---|---|---|---|---|
| T2.1 | Contours, convex quadrilaterals only, choose by regular content, not by size | `detector.detect`, `lattice` | 10 of 10 supplied grids | Verified | – |
| T2.2a | Fixed corner order under any rotation | `geometry.order`, `solve.orient` | `test_order_and_inverse`, 11 of 11 rotations | Verified | – |
| T2.2b | Sub-pixel corners | `detector.refine`, `snap`, `centred` | `test_a_wrong_corner_is_never_read`, timing.json. Live: Quartz read three times on 19 and 21 December, 256 of 256 | Verified | – |
| T2.2c | `getPerspectiveTransform`, `warpPerspective`, keep matrix and inverse | `geometry.Grid` | `test_order_and_inverse` | Verified | – |
| T2.3 | Rows and columns from the projection profile, square cells | `period`, `lattice` | All 63 live pages that were read have the right size | Verified | – |
| T2.4 | Row, column, centre through the inverse matrix, eight neighbours | `cell_map`, `update_centers` | `test_neighbors` | Verified | – |
| T2.5 | Answer "no grid" for a text page or an empty surface | `lattice` returns nothing | `test_negative`, `assets/validation/text_page.png` | Needs physical check | Show a text page to the camera |

### T3 Letters and search (pages 4–5)

| ID | Required | Implementation | Evidence | Status | Remaining |
|---|---|---|---|---|---|
| T3.1 | Template matching, connected components, equal size and position, at least 4 fonts, confidence, three candidates | `reader` | 676 templates from 13 font files of 7 families, 1431 of 1431 letters | Verified | – |
| T3.2 | Confusion matrix, at least five errors analysed, confused pairs, second feature | `reader.features`, `experiments.evaluate` | `*_confusion.csv`, 8 errors explained, 174 live errors grouped in [TESTING.md](TESTING.md) | Verified | – |
| T3.3 | Four rotations, decided by the number of words | `solve.orient` | `test_supplied`, robustness table | Verified | – |
| T3.4 | Eight directions, start, direction, cells. Repeated, crossing, palindromic words | `words.search`, `Match` | `test_directions`, `test_overlap_palindrome` | Verified | – |
| T3.5 (p.5) | One or two replacements in doubtful cells, marked as doubtful, no false word | `words.search`, dotted line and `?` | `test_conservative`, no false word in 63 live pages | Verified | – |

### T4 Tracking and robustness (page 5)

| ID | Required | Implementation | Evidence | Status | Remaining |
|---|---|---|---|---|---|
| T4.1 | Five states, current state on the screen | `Engine.process`, `status_bar` | Tests, live logs | Verified | – |
| T4.2a | Lucas–Kanade with `findHomography` and RANSAC, or ORB | `tracker.Tracker`, `memory.by_features` (both) | Live sessions | Verified | – |
| T4.2b | Full detection in at most 20% of the frames of a still scene. New detection after too few points or a high error | `Tracker.step`, `Engine.relocate` | Live: 0 of 2341 still frames in seven sessions | Verified | – |
| T4.3a | No reading of blurred or moving frames, voting | `Engine.read`, `solve.vote` | `test_blur_gate`, `test_voting` | Verified | – |
| T4.3b | Search again only after a change. Notice another page | `stabilize`, `memory.contradicts` | Tests. Live on 21 December: Quartz, Atlas, Quartz, all read correctly | Verified | – |
| T4.4 | Any rotation, tilt, distance. Smallest cell and largest tilt measured | `experiments.evaluate.robustness` | 28 px, 60°. Live: cells of 17–160 px tracked | Needs physical check | One full turn of the page |
| T4.5 | Tracking continues with about 25% covered. Uneven light and shadow | `occlusion.Reference`, `contrast` | Live: at least 138 frames tracked with ≥ 25% covered. Shadow on live photographs | Verified for a hand. Needs physical check for a pen and light | Pen, shadow |

### T5 Projection and integration (pages 5–6)

| ID | Required | Implementation | Evidence | Status | Remaining |
|---|---|---|---|---|---|
| T5.1 | Canvas of the grid size, thick half-transparent rounded line per word, own colour, redrawn only after a change | `overlay.layer` | `test_layer_and_alpha` | Verified | – |
| T5.2a | Inverse homography, everything on the video itself | `overlay.project` | Tests, live sessions | Verified | – |
| T5.2b | `--mirror` | `view.dashboard` | `test_mirrored_video_keeps_readable_text` | Verified | – |
| T5.2c | Pose smoothing | `Engine.move` | Replay | Verified | – |
| T5.3 | **Status bar on the frame itself**: found words in their line colours, missing words in another colour, state, FPS | `view.status_bar` | Four tests in `StatusBar`. Was beside the frame, corrected on 18 December. Seen on the stored screen of 21 December | Verified | – |
| T5.4 (p.6) | No line over covered cells. Reprojection error at the corners | `Reference.view`, `experiments.video` | 0 leaking pixels, 1.7–2.9 px (synthetic). Hand live | Verified for a hand | Pen together with T4.5 |
| T5.5 (p.6) | One command, debug mode, reset key | `app.main`, `debug_view`, key R | Tests, live sessions | Verified | – |

### Deliverables (page 8)

| ID | Required | State | Status | Remaining |
|---|---|---|---|---|
| D1 | Organised Python package, README, requirements.txt, unit tests | Present, 73 tests. The tests also need Pillow, see `requirements-dev.txt` | Verified | – |
| D2 | PDF report, 3–5 pages, with each member's contribution | [report/report.pdf](report/report.pdf), 4 pages | **Partial** | Names, numbers, contributions, date |
| D3 | Screen recording, 2–4 minutes, live camera | Script and checklist in [SUBMISSION.md](SUBMISSION.md) | **Missing** | Record it |
| D4 | The snapshots taken, and results as JSON or CSV | 67 photographs on this computer, results in `results/` | **Partial** | Choose about ten photographs without private content and add them |
| D5 | AI_LOG.md per task: assisted, accepted, rejected | Present | Verified | Members confirm it |

### Optional work

| ID | Page | Task | Status |
|---|---|---|---|
| T6 | 6–7 | Core algorithms from scratch in NumPy | Optional, not done. No effect on the project grade |
| B1 | 7 | Arabic letters | Optional, not done |
| B2 | 8 | Bent words | Optional, not done |

## 2. What the final phase (18 December) changed in the software

| Change | Reason |
|---|---|
| Status bar moved from a side panel onto the frame | T5 page 5 says "on the frame itself" |
| Time of every stage shown on the frame | T1 page 3 |
| `detector.centred`: no reading if a corner is wrong | 31 wrong letters in the live session of 18 December |
| `experiments.snapshots` scores all live photographs and live readings | T1.3 |
| `experiments.unseen`, `assets/validation` | Unseen puzzle for the physical check |
| Course references in the source, checked by a test | Traceability |

Each behaviour change was preceded by a failing test.

## 3. Test results

* 73 of 73 automatic tests pass.
* Not every measurement reached its goal: 13.9 FPS in one live session, 15 of 78 photographed pages not read, 174 wrong letters in single photographs, a thin outline over a pen on the frame.
* All measurements: [TESTING.md](TESTING.md).

## 4. Remaining mandatory tasks (people needed)

1. **Physical session** without the debug window, about 15 minutes: [PHYSICAL_TEST_CHECKLIST.md](PHYSICAL_TEST_CHECKLIST.md).
2. **Demo video**, 2–4 minutes: [SUBMISSION.md](SUBMISSION.md), part B.
3. **Team data** for the report: names, student numbers, what each member did (3 to 5 members).
4. **Snapshots** for the submission: about ten, chosen by you.
5. **Every member can explain the project.** Start: [STUDY_BOOK_AR.html](STUDY_BOOK_AR.html).

## 5. Optional improvements

Not needed for the submission: thin serif letters in blurred frames, a second template size for very small cells, T6, B1, B2.

## 6. Final submission checklist

- [x] Source code, README, requirements.txt, requirements-dev.txt, tests
- [x] Results in CSV and JSON
- [x] AI_LOG.md
- [x] Lecture and assignment references
- [ ] Physical session completed, results added to TESTING.md section 8
- [ ] Names, numbers and contributions in the report, PDF created again
- [ ] 2–4 minute recording
- [ ] About ten snapshots without private content
- [ ] Trial run on a new puzzle with a new word list
- [ ] `results/live_camera/`, `lectures/` and `.claude/` are **not** in the submitted archive
