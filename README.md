# AR Word Search Solver

A Damascus University computer vision project. Point a camera at an uppercase English puzzle inside a black rectangular frame. The solver infers 8–16 rows and columns, reads the letters with static font templates, finds straight words and keeps their highlights on the moving page.

**See the result immediately** by opening [the clean example](results/example_1.png.dashboard.png), [the perspective example](results/example_2.jpg.dashboard.png) or [a tracking diagnostic](results/tracked.jpg).

![Clean example and targets](results/example_1.png.dashboard.png)

## First run on this Windows machine

From the project directory in PowerShell, run the launcher or double click it. It calls the existing user Miniconda installation and activates `ocr311`. It installs nothing.

```powershell
.\run.cmd
```

In Anaconda Prompt or Miniconda Prompt the equivalent commands are

```bat
cd /d C:\Users\mohnd\Desktop\lectures\AR-WordSearch-Solver
conda activate ocr311
python -m ar_wordsearch --source assets/examples/example_1.png --words words.txt
python -m ar_wordsearch --source assets/examples/example_2.jpg --words words.txt --debug
```

Both official images have eight matches. ROBOT should be missing. Static inputs stay in READ for inspection. Use Space to advance or quit with Q. The launcher accepts the same arguments as the module.

## Camera

Print page 1 of `references/Word_Search_Print_A4_v2 (1).pdf`. Start with **A / Atlas**, the left grid. Center that grid and keep all four corners visible. Use diffuse light and hold still for the first five frames. The challenge list contains eight present words and one absent word, VOLCANO.

```bat
python -m ar_wordsearch --source 0 --words assets/word_lists/challenge/puzzle_a_atlas.txt --metrics results/live.jsonl
```

The course command below uses the official example list. Print `assets/examples/example_1.png` for it.

```bat
python -m ar_wordsearch --source 0 --words words.txt
python -m ar_wordsearch --source 0 --words words.txt --mirror
```

Use one ASCII alphabetic word per line in UTF-8. Blank lines and duplicate targets are skipped. The normal list has 5–10 entries. Full stress lists may be longer. The pipeline ignores the printed title and printed list. Restart with a different text file to change targets.

## More ways to run

```bat
python -m ar_wordsearch --source results/motion.avi --words assets/motion_words.txt
python -m ar_wordsearch --source assets/print/page1.png --grid 2 --words assets/word_lists/challenge/puzzle_a_atlas.txt
python -m ar_wordsearch --source assets/print --words assets/word_lists/course/puzzle_b_cedar.txt
python -m ar_wordsearch --source assets/examples/example_2.jpg --headless --output results --debug
```

The AVI is generated test footage. The print directory demonstrates stepping over separate images with one fixed list. Only page 1 contains Cedar. For a directory of real captures use `--source snapshots` after pressing S. The nearest grid is first. N cycles through the validated grids. The two grids never share a matrix. The supplied page 1 raster places Cedar slightly nearer the center.

| Key | Action |
|---|---|
| Q or Esc | Exit |
| Space | Pause or resume video, advance a still |
| S | Save original to snapshots and dashboard to results/captures |
| R | Forget every solved puzzle, reacquire nearest |
| D | Toggle twelve diagnostic panes |
| N | Cycle candidate and reacquire |

Solid strokes show exact occurrences. Dotted strokes and CHECK indicate a tentative match. The count excludes tentative matches. MISSING means no accepted path. Orange letters in diagnostics have weak evidence or a small lead. The detector preview is from the last search. `--mirror` flips the composite for display only. Disable mirroring in the camera driver if the input itself contains reversed text.

`--live` keeps local telemetry in `results/live_camera/<time>/`, which Git ignores. Every loss of tracking adds one line to `losses/losses.jsonl` with the reason and the evidence, and one small image strip of the moments before and after it, at most 40 strips (about 4 MB) per session. `--no-loss-images` keeps only the text. `--headless` skips windows. `--output DIR` writes a dashboard, overlay, optional diagnostics and detailed JSON for each image, or one dashboard JPEG per video frame. Use a fresh directory to preserve previous runs. `--metrics FILE` writes JSON lines with capture size in height-width order, interval, state, detection counter, tracking residuals and stage times. Intervals include waits and manual pauses. Use an uninterrupted recording to measure speed. `--cell 48` sets the canonical pitch. `--filter` accepts none, gaussian, median or bilateral for detection. `--threshold` accepts normalized, otsu, mean or adaptive for reading.

## Environment and troubleshooting

Verified in existing Python 3.11.15 with NumPy 2.4.6 and opencv-python 5.0.0.93. See [runtime versions](requirements.txt). Pillow 13.0.0 and Windows fonts are used offline by experiments. No training, OCR engine, network service or installation is required. If conda is missing from PowerShell, use `.\run.cmd --source 0 --words words.txt` or the Miniconda Prompt.

* Camera unavailable? Close other capture applications, check Windows camera access and try index 1. Capture requests 1280×720. Inspect actual dimensions in the metrics file.
* Stuck in SEARCH? Include an unbroken dark border. Reduce glare and move closer. Aim for 28 or more original pixels per cell. A larger canonical pitch cannot restore missing strokes.
* Page hidden or lost? The answer is kept. Show the page again and the highlights return without a new reading.
* Repeated LOCK or LOST? Hold the page flat, increase light, uncover it and press R. Start clear before using a hand or pen. A sharp shadow can suppress valid strokes. A thin or low-contrast obstruction can escape masking. Very similar replacement puzzles can escape identity checks.
* Wrong grid? Center the intended one and press R, or use N. If the file cannot decode, try the included MJPEG AVI. Headless output works without a desktop.

## Study and submission

[Pipeline](docs/ARCHITECTURE.md) · [Algorithms](docs/ALGORITHMS.md) · [Arabic oral guide](docs/DISCUSSION_GUIDE_AR.md) · [Reproduction and results](docs/TESTING.md) · [Requirement coverage](docs/REQUIREMENTS_TRACEABILITY.md) · [Report and recording](docs/SUBMISSION.md) · [AI assistance](AI_LOG.md).

Physical camera validation, ten genuine snapshots, the team's completed PDF and the continuous live recording remain open.