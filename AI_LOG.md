# AI Log

The assignment (page 8) asks this file to document **for every task: what help was used, what was accepted and what was rejected**. Page 3 allows AI coding assistants if they are documented and if the team understands everything it submits.

## 1. Summary

| Question | Answer |
|---|---|
| Which assistants? | **Codex** (OpenAI) for the first version. **Claude Code** (Anthropic, Claude Opus 5.5 and 5.6) from 17 December 2026 on |
| How much was made with AI? | Nearly all code, tests and documents. We do not claim that a student wrote a certain part of the code |
| Is there AI inside the program? | **No.** The program uses only Python, OpenCV and NumPy. No machine learning, no trained model, no OCR |
| What did the student do? | Chose the priorities, approved or refused proposals, printed the puzzles, supplied the word lists, recorded the camera sessions from 16 to 21 December, reported what failed |
| What did the other members do? | **To be written by each member** in section 6 of the report |

In the tables, **Accepted** means: it is in the final project. **Rejected** means: it was proposed or tried and then dropped, changed or left out. Most rejections come from a test or a measurement. Decisions of the student are marked as such.

## 2. Plan and decisions

| When | Plan | Decision of the student |
|---|---|---|
| Before 17 Dec | Build T1 to T5 with Codex | T6, B1 and B2 are optional and are left out |
| 17 Dec | Claude Code reads and checks the existing project | Improve it, do not rebuild it. Keep the word lists. Use local Git, without private camera pictures |
| 17 Dec | Next step after the check | **Stable tracking comes first.** In real use a small movement made the drawing disappear |
| 17 Dec, evening | First tracking revision, then a camera session | Continue with stabilization. Do not simply lower the limits: a wrong drawing is unacceptable |
| 18 Dec | Compare every requirement with the assignment text and fill the gaps | No endless optimization, no additional features |
| 24 Dec | Final audit | **Program frozen** (commit `b2c35ac`). Keep the six additional classical techniques. Correct the documents, then study |

## 3. Log for every task

### T1 Video pipeline and preprocessing

| Help used | Accepted | Rejected or changed |
|---|---|---|
| **Codex:** one class for camera, video and images, main loop, keys, filters, comparison experiments | `VideoSource`, the loop with frame rate and keys, Gaussian filter, adaptive threshold for the frame, Otsu after background normalization for letters | Running all filters one after another. The bilateral filter as default: 0.7 ms against 0.04 ms and no better reading. Otsu alone: only 60% of the letters under uneven light |
| **Claude Code:** time of every stage, DroidCam, session log, scoring of the photographs | Stage times on the picture. A repeated camera image is recognized and not calculated again. A failed log entry never stops the program | First version of the frame counter: it also counted refreshes of a still image |

### T2 Grid detection and perspective

| Help used | Accepted | Rejected or changed |
|---|---|---|
| **Codex:** contours, quadrilaterals, projection profiles, homography, cell map | Choosing the frame by its regular letter pattern, sub-pixel corners, matrix and inverse | Taking the largest rectangle: it can be the paper itself. A strict area limit: it failed on tilted pages |
| **Claude Code:** convex hull, robust line through each frame side, corner check | The frame is found even if the DroidCam caption touches it. `centred` refuses a grid with one wrong corner. Added after 31 of 256 letters were wrong in a camera session on 18 December | A size limit of 0.010: it accepted a page of dots. Refusing every page whose sides could not be measured: correct pages would be lost too |

### T3 Letters and word search

| Help used | Accepted | Rejected or changed |
|---|---|---|
| **Codex:** templates from 13 font files, normalized cross-correlation, shape features, four rotations, eight directions, tolerant search, voting | All of these. Holes and lower right ink correct the eight errors that plain template matching made in 1431 letters | OCR and trained classifiers: forbidden. A tight cell crop: it cut the tail of Q. `cv.gemm`: NumPy was faster here. A fixed number of votes: a test failed |
| **Claude Code:** scoring of the camera photographs, error analysis, a new puzzle for validation | Single photographs: 7620 of 7794 letters right (97.8%), no false word. A new 13 × 13 puzzle in a font outside the templates | Calling some older photographs "wrongly detected Cedar pages": Claude was wrong, they were other puzzles and were read correctly. Checking against the editable word lists: replaced by the original course archives |

### T4 Tracking and robustness

| Help used | Accepted | Rejected or changed |
|---|---|---|
| **Codex:** Lucas–Kanade, RANSAC, five states, sharpness check | All of these, and small corrections against the stored page | Variance of the Laplacian as the only sharpness check: it let motion blur pass. A second value for the weakest direction was added. The first version of the tracker lost the page during a full turn |
| **Claude Code, first revision:** coarse search before Lucas–Kanade, page identity by letter shape, memory of solved puzzles, ORB | All of these. The solution returns without a new reading | **First coarse search: worse than before** under zoom and rotation (256 instead of 459 of 765 frames tracked). Repaired with a band-pass filter and several candidates. Normal RANSAC after ORB: PROSAC gave the answer faster. Ratio test of the lab: letters repeat, so it removed right matches |
| **Claude Code, stabilization:** evidence over several frames, better stored page, loss records | "Other page", "covered" and "unclear" are three different answers. One bad frame no longer deletes the solution | A free shift for every cell: 4 of 60 blurred wrong pages looked right. Holding the drawing on any unclear frame: it was drawn in the wrong place. Lower limits everywhere: refused by the student |

### T5 Projection and integration

| Help used | Accepted | Rejected or changed |
|---|---|---|
| **Codex:** transparent canvas, projection with the inverse matrix, covering mask, mirror, debug window | All of these. The canvas is drawn once and only projected in each frame | Comparing pictures that are not aligned. Finding a hand only by skin colour: a pen has another colour |
| **Claude Code:** status bar, stage times, grid outline, smoothing | Status bar **inside** the video picture, as page 5 asks | The older side panel: it was outside the picture |

### Tests, report and other deliverables

| Help used | Accepted | Rejected or changed |
|---|---|---|
| **Both:** tests and experiments | 73 automatic tests, results as CSV and JSON | Calling synthetic video a camera test. Changing expected values only to make a test pass |
| **Claude Code:** README, documents, report draft, source references | References to notebook, section and cell, checked by a test | One wrong page number. CLAHE in the list of used techniques: the program does not use it |
| **Claude Code:** final audit | 48 new random puzzles, seven camera sessions evaluated, bad results included in the report | An explanation for the session with only 13.9 FPS: the cause was not found, so none is given |
| **Claude Code:** Arabic study book for the defense | [STUDY_BOOK_AR.html](docs/STUDY_BOOK_AR.html), with calculated examples | A sentence saying that repeated camera images do not vote. The source shows that they do |

T6, B1 and B2 are optional. No work was done on them.

## 4. Techniques outside the lab notebooks

* **Named by the assignment:** Lucas–Kanade, sub-pixel corners, bilateral filter, projection profile, connected components.
* **Proposed by the AI, kept by the student after the audit:** Shi–Tomasi points, forward and backward check, PROSAC, cross-check matching, Huber line fitting, variance of the Laplacian.

All are classical calculations without training. The full list with sources is in [LECTURE_TRACEABILITY.md](docs/LECTURE_TRACEABILITY.md). The study book explains the six proposed techniques in their own chapter.

## 5. How AI results were checked

1. **Automatic tests** with real pixels, among them one that repeats the wrong-corner error.
2. **Measurements** before and after a change. A change that made the result worse was repaired or removed.
3. **Camera sessions** by the student. They showed errors that no synthetic test had found, for example the wrong corner.
4. **Comparison with the assignment**, requirement by requirement: [FINAL_PROJECT_STATUS.md](docs/FINAL_PROJECT_STATUS.md).

## 6. Limits

* The assistants never saw the live camera. They evaluated only saved logs and pictures.
* The limits in the program were chosen with our own test material, so this material is not an independent test.
* Some checks with the camera are still open: [TESTING.md](docs/TESTING.md), section 8.
* The individual defense is without an assistant. Every member must be able to explain the whole project.
