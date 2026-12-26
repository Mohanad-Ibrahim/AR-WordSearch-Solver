# AI Assistance Disclosure

**Project:** AR Word Search Solver, Computer Vision course project, Damascus University

## 1. Purpose and AI Usage Overview

The assignment permits AI coding assistants on two conditions: their use is documented, and the team understands everything it submits (page 3). It also asks for a record, for every task, of the assistance used and of what was accepted and rejected (page 8). This document is that record.

| Assistant | Role in the project |
|---|---|
| **ChatGPT** | Learning, analysis of the assignment, comparison of approaches, planning, design of test puzzles |
| **OpenAI Codex** | Initial implementation, architecture, tests, experiments and documentation |
| **Claude Code** | Review, analysis of camera failures, tracking and robustness, further tests, compliance audit, final documentation and study material |

**AI coding assistants generated most of the implementation, tests and documentation.** The student directed the work, made the project decisions and carried out the physical experiments (section 6).

AI was used to develop the application. It is not part of the application, which runs on classical computer vision only.

## 2. Learning, Requirements Analysis and Project Planning

The project began with study and planning, not with code. Before implementation, the student worked extensively with ChatGPT to:

* review the lectures and lab notebooks, including the mathematics and the pixel-level operations behind the algorithms;
* analyse the mandatory requirements and restrictions of the assignment;
* compare approaches to grid detection, perspective correction, letter recognition, word search, tracking and AR projection;
* identify suitable classical techniques;
* develop an implementation plan organised around T1–T5;
* design printable puzzles with different grid sizes, difficulty levels, word lists and reference solutions;
* prepare the implementation instructions for Codex.

These discussions continued during and after development, to understand the results and to prepare for the defense.

## 3. Implementation and Improvement Workflow

| Stage | Purpose | Main result |
|---|---|---|
| Study and planning | Understand the problem and choose methods | Plan for T1–T5, test puzzles |
| Initial implementation (Codex) | Build a complete pipeline from the plan | Working application, first tests and experiments |
| Physical experiments (student) | Use the application with a phone camera and printed pages | Practical failures that the first tests had not shown |
| Review and improvement (Claude Code) | Find the causes in recorded sessions, compare solutions | More stable tracking, recovery and corner validation |
| Audit and documentation (Claude Code) | Compare the project with every requirement | Compliance record, report draft, study material |

Experiments and improvement formed a loop: a failure was observed, its cause was investigated, a change was proposed, and the change was kept only if tests and measurements supported it.

## 4. AI Assistance by Project Task (T1–T5)

ChatGPT supported the understanding and planning of the tasks as described in section 2. The table lists the implementation assistance. Section 5 gives the accepted and rejected approaches for the same tasks.

| Task | Codex | Claude Code |
|---|---|---|
| **T1** Video Pipeline and Preprocessing | Common input class for camera, video and images, main loop, controls, session logging, filter and threshold comparison | Time of each stage on the frame, handling of repeated camera images and of logging errors |
| **T2** Grid Detection and Perspective Transform | Contour detection, grid validation, counting of rows and columns, homography, cell coordinates | More tolerant frame detection, corners from complete frame sides, corner validation |
| **T3** Letter Recognition and Word Search | Letter templates, normalized cross-correlation, shape features, orientation, eight-direction and tolerant search, voting | Evaluation on camera photographs, error analysis, additional unseen puzzle |
| **T4** Tracking and Robustness | Lucas–Kanade tracking with RANSAC, five-state control, sharpness checks, occlusion handling | Coarse motion search, page identity check, memory of solved puzzles, recovery with ORB, evidence over several frames |
| **T5** AR Projection and Integration | Transparent overlay, inverse projection, covering mask, mirror and debug modes | Status bar inside the frame, grid outline |
| **Testing and documentation** | First automatic tests, synthetic experiments, initial documents | Extended tests, movement benchmark, evaluation of camera sessions, requirement audit, report draft, Arabic study book |

## 5. Accepted and Rejected Technical Decisions

| Task | Accepted | Rejected or revised | Reason |
|---|---|---|---|
| **T1** | Gaussian filter. Adaptive threshold for the frame, Otsu after background normalization for letters | Bilateral filter as default. Otsu alone | The bilateral filter was slower without better reading. Otsu alone read only 60% of the letters under uneven light |
| **T2** | Select the frame by its regular letter pattern | Select the largest rectangle | The largest rectangle can be the sheet of paper |
| **T2** | Refuse a grid when the letters near a corner are not centred in their cells | Accept every detected frame. Refuse every frame whose sides cannot be measured | One wrong corner caused 31 wrong letters of 256 in a camera session. The stricter rule would also refuse correct pages |
| **T3** | Template matching combined with simple shape features | Template matching alone | It confused similar letters such as R/P and O/Q. The features corrected all eight errors on the printed pages |
| **T3** | Choose the orientation by the number of words found | Trained classifiers and OCR engines | Not permitted by the assignment |
| **T4** | Coarse search before Lucas–Kanade | Lucas–Kanade alone. The first version of the coarse search | Letters repeat, so fast movement could shift the overlay by one cell. The first version was worse under zoom and rotation and was revised with a band-pass filter |
| **T4** | Judge "other page", "covered" and "unclear" separately, over several frames | Decide from a single frame. Relax all limits | One blurred frame could delete a correct solution. Relaxed limits could place the overlay on wrong letters |
| **T4** | Cross-check matching with PROSAC for ORB | Ratio test. Standard RANSAC at this point | Repeated letters make the ratio test discard correct matches. PROSAC was faster |
| **T5** | Draw the overlay once on a flat canvas and project it in every frame | Status information in a side panel | The assignment requires it on the video frame itself |
| **T5** | Hide lines on covered cells by comparison with the stored page | Detect occlusion by skin colour only | A pen does not have the colour of skin |
| **Testing and documentation** | Report failures and separate the kinds of evidence | Present synthetic video as a camera test | The two kinds of result do not support the same claims |

The optional parts T6, B1 and B2 were left out to concentrate on the mandatory tasks.

## 6. Human Contributions and Responsibilities

The student responsible for the development work:

* analysed the requirements and planned the solution, with ChatGPT as a learning and discussion partner;
* set the priorities, above all stable tracking before further features;
* approved or rejected proposals, for example by refusing a general relaxation of the validation limits and by deciding to keep the additional techniques listed in section 7;
* prepared the printed puzzles and word lists;
* carried out the physical-camera experiments, identified practical failures and directed the improvements;
* studied the algorithms and prepared for the individual defense.

No manual authorship of particular source code is claimed. The contributions of the other team members are stated by the members themselves in the project report and are not described here.

## 7. Verification and Academic Compliance

**Runtime.** The application uses the Python standard library, NumPy and OpenCV. It contains no machine learning, no trained recognition model and no external OCR engine. The letter templates are rendered images of common fonts and involve no training.

**Development tools.** Pillow is used only to render fonts and images in tests and experiments. The AI assistants are not needed to run the application.

**Techniques outside the lab notebooks.** Some are named by the assignment, such as Lucas–Kanade tracking, the bilateral filter and projection profiles. Six further techniques are our choice: Shi–Tomasi points, the forward–backward check, PROSAC, cross-check matching, the Huber line fit and the variance of the Laplacian. All are classical methods without learned parameters. [LECTURE_TRACEABILITY.md](docs/LECTURE_TRACEABILITY.md) gives the source and purpose of every technique.

**Validation.** Each kind of evidence is reported separately:

| Evidence | What it shows | Example |
|---|---|---|
| Automatic tests | Functions behave as specified, known errors do not return | 73 tests pass |
| Printed pages as digital images | Reading without camera effects | 1431 of 1431 letters. These pages were also used in development |
| Synthetic images and video (simulated) | Behaviour with exactly known truth | Reliable from 28 pixels per cell and up to 60° tilt |
| Physical-camera photographs | Reading under real conditions | 7620 of 7794 letters (97.8%) on 63 pages. 15 further pages were not read |
| Physical-camera sessions | Live tracking and speed | Median 13.8 to 27.9 FPS while tracking, with the debug window open |

Complete results and failure cases are in [TESTING.md](docs/TESTING.md). The status of every requirement is in [FINAL_PROJECT_STATUS.md](docs/FINAL_PROJECT_STATUS.md).

## 8. Limitations and Individual Defense

* The assistants had no access to the live camera. They evaluated recorded logs and images.
* Limits and parameters were chosen with our own development material. It is not an independent test set.
* One of seven evaluated camera sessions did not reach the required 15 FPS while tracking. The cause is unknown. In another session the camera image failed, and the overall median was 11.8 FPS.
* **Physical verification is not complete.** Still open are the speed without the debug window, a continuous full turn, the additional unseen puzzle, a page of ordinary text, a pen over the words, lamp and shadow during tracking, and the exact command of the assignment.
* AI-generated explanations can be wrong. They were compared with the source code, the notebooks and measurements, and errors found in this way were corrected.

The individual defense takes place without an assistant. Every team member is responsible for understanding and explaining the complete project, including the parts generated with AI.
