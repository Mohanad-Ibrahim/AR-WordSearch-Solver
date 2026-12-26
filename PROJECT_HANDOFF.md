# Handoff: AR Word Search Solver

State: 24 December 2026. For the next person or AI assistant who works on the project.

## Status

Software development is **complete and frozen at commit `b2c35ac`**. Do not add features or change `ar_wordsearch/`. The project is now in the study and defense phase. Open: the physical session without the debug window, the demo video and the team data in the report. See [FINAL_PROJECT_STATUS.md](docs/FINAL_PROJECT_STATUS.md), [PHYSICAL_TEST_CHECKLIST.md](docs/PHYSICAL_TEST_CHECKLIST.md) and [SUBMISSION.md](docs/SUBMISSION.md). To learn the project: [STUDY_BOOK_AR.html](docs/STUDY_BOOK_AR.html).

## Rules

Read [AGENTS.md](AGENTS.md). In short:

* Use the Conda environment `ocr311`. Ask before installing anything.
* Classical methods only: standard library, NumPy, OpenCV. No machine learning, no OCR library, no known puzzles in the program.
* Do not change `references/`, `lectures/` or the word lists.
* `results/live_camera/` shows a private room. It stays out of Git and is never uploaded.
* The Git repository is private on GitHub (decision of the student, 26 December 2026). Keep it private and push only when the student asks.
* Report failures. Keep synthetic video and real camera results apart.
* A physical result is claimed only after a physical session.

## Start

```bat
cd /d C:\Users\mohnd\Desktop\lectures\AR-WordSearch-Solver
conda activate ocr311
python -m unittest discover -v
run.cmd --source 0 --backend msmf --words words.txt
```

The DroidCam route is camera 0, `msmf`, 1280 × 720. It works. Do not change it. `droidcam.cmd` takes the same route with the debug window and a private log.

## How it works in six lines

1. `app.py` takes frames from `source.py` and gives them to `engine.py`.
2. `detector.py` finds a black frame with a regular letter pattern and counts rows and columns.
3. `reader.py` flattens the page and reads every cell with template matching. Several readings vote.
4. `solve.py` searches in eight directions.
5. `tracker.py` follows the page with optical flow and RANSAC and checks against the stored page. If it is not certain, the drawing is removed. `memory.py` finds a known page again.
6. `overlay.py` and `occlusion.py` draw on the page but not on hands. `view.py` adds the bars.

Details: [ARCHITECTURE.md](docs/ARCHITECTURE.md), [ALGORITHMS.md](docs/ALGORITHMS.md), [FUNCTION_REFERENCE.md](docs/FUNCTION_REFERENCE.md).

## Things that are easy to break

| Place | Why it is as it is |
|---|---|
| `tracker.py`, coarse search before optical flow | Without it fast movement is lost. Without its band-pass filter zoom and rotation get worse. |
| `occlusion.py`, `Reference.view` | Separates "other page", "covered" and "unclear". A milder rule draws on wrong pages. |
| `detector.py`, `centred` | Refuses grids with one wrong corner. `snap` returning nothing is not a reason to refuse: many correct pages do that. |
| `live.py` | A failed write must never stop the program. |
| Source comments "Academic reference" | `tests/test_references.py` compares them with the notebooks. |

## After a change

Run the full suite, then the experiments of the changed part, listed in [TESTING.md](docs/TESTING.md). Do not run anything else during a speed measurement. New camera sessions are evaluated with `python -m experiments.sessions results/live_camera/<session>` and `python -m experiments.snapshots`.

## Known limits

Section "Known limits" in [README.md](README.md) and sections 5, 7 and 8 in [TESTING.md](docs/TESTING.md).
