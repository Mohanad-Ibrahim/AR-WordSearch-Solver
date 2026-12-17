# From working application to course submission

## Four-page report draft

**Page 1 — Problem, constraints and pipeline.** Identify Damascus University, Faculty of Informatics Engineering, Department of Artificial Intelligence and the actual team of 3–5. Add verified member names and responsibilities. State the task on previously unseen 8–16 grids. Use the architecture diagram. Explain why the paper boundary alone is insufficient and how normalized projection scores select the grid.

**Page 2 — Recognition and tracking.** Place the perspective overlay beside the debug view. Show one normalized glyph, its three candidates and the NCC formula. Walk through four-way orientation, the five states and one example of a blocked region. Explain why camera-to-grid H differs from the overlay transform. Cite the local lecture notebooks on morphology, contours, matching and motion.

**Page 3 — Experiments.** Include a small table of baseline and enhanced accuracy, two real confusion examples and the false-positive count. Use the filter chart or redraw selected rows. Include the 720p timing distribution, detection ratio, four independent corner distances, minimum pitch and tilt results. Label all simulated footage. Add a separate table for the ten real snapshots with conditions, letter accuracy, word recall and observed alignment.

**Page 4 — Limits and responsibility.** Discuss hard shadows, insufficient resolution, a missed or uncertain glyph, loss and reacquisition, real camera speed and any remaining failures. Add the actual contribution and verification performed by each member, disclose AI assistance and cite AI_LOG.md. Export to PDF only after the team checks results and authorship. The course allows 3–5 pages.

## Continuous live recording plan

Use a screen recorder available to the owner. Prepare the printed Atlas page, a different puzzle, a pen, the word files and a camera. Check that the app, FPS and controls fit on screen and that unrelated private windows are hidden. Keep the final 2–4 minute recording uncut.

| Time | Show |
|---|---|
| 0:00–0:25 | Start the live Atlas command in README. Show SEARCH with an empty desk, then all four corners. |
| 0:25–0:55 | Reach TRACK, point out VOLCANO missing, read several actual paths and show FPS. |
| 0:55–1:25 | Rotate, tilt and change distance. Return to a clear pose. |
| 1:25–1:55 | Cover up to one quarter after lock with a hand, then a pen. Show whether highlights stop at the occlusion. |
| 1:55–2:25 | Toggle D, show points, candidate mask and letters. Save a snapshot, pause briefly, then resume. |
| 2:25–2:55 | Remove or replace the page. Verify stale highlights disappear. Reacquire with R. Show N with two visible grids and explain the active word list. Exit with Q. |

Before the discussion test a fresh puzzle and matching file. The evaluation uses a new puzzle and individual questioning. Each member should trace one pixel and one word through the code without assistance.

## Optional work left separate

* T6 is the optional make-up exercise. Implement normalized DLT and RANSAC, inverse warping with bilinear interpolation, NCC, morphology and component labeling in NumPy, compare to OpenCV and answer the theory questions.
* B1 would need Arabic isolated glyphs and separate body and dot measurements, right-to-left input and its own confusion study.
* B2 would require backtracking through adjacent unused cells, prefix pruning, multiple-path selection and directional drawing. The current N key cycles grids.

None of these extensions is claimed as delivered.