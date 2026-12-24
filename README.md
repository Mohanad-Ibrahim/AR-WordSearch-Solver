# AR Word Search Solver

Point a camera at a printed word search puzzle. The program reads the letters, finds the words of a text file and draws a coloured line over each word. The lines stay on the paper while it moves, turns, tilts or is partly covered.

Computer Vision course project, Damascus University. Classical methods only: Python, OpenCV and NumPy. No machine learning, no OCR library.

![A solved page](results/example_1.png.dashboard.png)

## 1. Requirements

* Windows, Python 3.11, a webcam or a phone with DroidCam
* `numpy==2.4.6`, `opencv-python==5.0.0.93` ([requirements.txt](requirements.txt))

On the project computer the Conda environment `ocr311` already contains everything. On another computer: `pip install -r requirements.txt`. This is enough for the program.

The **tests and experiments** also need Pillow and the Windows fonts: `pip install -r requirements-dev.txt` ([requirements-dev.txt](requirements-dev.txt)). Without Pillow only the three tests of `test_references.py` can start.

## 2. Start

Open **Anaconda Prompt** or **Miniconda Prompt** in the project folder:

```bat
cd /d C:\Users\mohnd\Desktop\lectures\AR-WordSearch-Solver
conda activate ocr311
```

| What | Command |
|---|---|
| Single image | `python -m ar_wordsearch --source assets/examples/example_1.png --words words.txt` |
| Folder of images (Space = next) | `python -m ar_wordsearch --source assets/examples --words words.txt` |
| Video file | `python -m ar_wordsearch --source results/motion.avi --words assets/motion_words.txt` |
| Webcam | `python -m ar_wordsearch --source 0 --words words.txt` |
| Phone with DroidCam | `run.cmd --source 0 --backend msmf --words words.txt` |
| Phone with DroidCam, debug window and private log | `droidcam.cmd` |

In PowerShell write `.\droidcam.cmd` and `.\run.cmd`.

`run.cmd` activates `ocr311` by itself and accepts the same options, so `run.cmd --source 0 --words words.txt` also works in a normal terminal or by double click.

**DroidCam.** Start DroidCam on the phone and on the computer first. For a demonstration use the `run.cmd` line above: camera 0, the Media Foundation driver (`msmf`), 1280 × 720. `droidcam.cmd` uses the same camera but always opens the debug window, which costs speed, and saves a private log. By default it loads the Atlas words.

## 3. A new puzzle

1. The puzzle needs capital letters A–Z inside a black frame, 8 to 16 rows and columns. A title and a printed word list around it are ignored.
2. Write the words in a text file, one per line, for example `my_words.txt`.
3. Start:

```bat
run.cmd --source 0 --backend msmf --words my_words.txt
python -m ar_wordsearch --source 0 --words my_words.txt
```

Nothing else has to be prepared. The program does not know any puzzle in advance.

**Try it with the unseen test puzzle:** print [assets/validation/print.pdf](assets/validation/print.pdf) and use `--words assets/validation/words.txt`. Its second page is ordinary text. The program must answer "No regular letter grid".

## 4. On the screen

* **Top bar:** state, frames per second, number of found words, grid size, then the words. A found word has the colour of its line. A missing word is grey and struck out. A word with `?` was found with doubt and is drawn with dots.
* **Bottom bar:** milliseconds of every stage of this frame, and the keys.

States: `SEARCH` looks for a grid, `LOCK` waits until it is calm and sharp, `READ` reads, `TRACK` follows, `LOST` removed the drawing because the position is not certain.

| Key | Action |
|---|---|
| Space | Pause, or next image |
| S | Save a snapshot |
| R | Reset: forget all puzzles and start again |
| D | Debug window with twelve inner stages |
| N | Next grid, if several are visible |
| Q or Esc | Exit |

## 5. Options

| Option | Meaning | Default |
|---|---|---|
| `--source` | Camera number, video, image or folder | 0 |
| `--words` | Word file | words.txt |
| `--backend` | `auto`, `msmf` or `dshow` camera driver | auto |
| `--width --height --fps` | Requested camera format | 1280 720 30 |
| `--grid N` | Use the N-th grid, counted from the image centre | 1 |
| `--mirror` | Mirror the picture. The text stays readable | off |
| `--debug` | Open the debug window | off |
| `--filter` | `none`, `gaussian`, `median`, `bilateral` | gaussian |
| `--threshold` | `normalized`, `otsu`, `mean`, `adaptive` for reading | normalized |
| `--cell` | Cell size of the flat page in pixels, 24–128 | 48 |
| `--output DIR` | Save drawings and JSON | – |
| `--metrics FILE` | One JSON line per frame | – |
| `--headless` | No window | off |
| `--live` | Private session log in `results/live_camera/` | off |
| `--no-loss-images` | With `--live`: log losses without images | – |

## 6. Project structure

```text
ar_wordsearch/   the program
assets/          word lists, examples, print pages, letter templates, validation puzzle
experiments/     measurements
tests/           automatic tests: python -m unittest discover -v
results/         measured results
docs/            documentation
```

| Document | Content |
|---|---|
| [FINAL_PROJECT_STATUS.md](docs/FINAL_PROJECT_STATUS.md) | Every requirement, evidence, open tasks |
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Modules, states, data flow |
| [ALGORITHMS.md](docs/ALGORITHMS.md) | How each algorithm works |
| [FUNCTION_REFERENCE.md](docs/FUNCTION_REFERENCE.md) | Important functions |
| [LECTURE_TRACEABILITY.md](docs/LECTURE_TRACEABILITY.md) | Source of every technique in the labs and the assignment |
| [TESTING.md](docs/TESTING.md) | Tests, results, failures |
| [STUDY_BOOK_AR.html](docs/STUDY_BOOK_AR.html) | **Arabic study book**: the whole project from the beginning, examples, figures, defense questions. Open it in a browser |
| [DISCUSSION_GUIDE_AR.md](docs/DISCUSSION_GUIDE_AR.md), [STUDY_ROADMAP_AR.md](docs/STUDY_ROADMAP_AR.md) | Short Arabic guide and lesson plan |
| [PHYSICAL_TEST_CHECKLIST.md](docs/PHYSICAL_TEST_CHECKLIST.md) | Final camera test with exact commands |
| [SUBMISSION.md](docs/SUBMISSION.md) | Video script, deliverables |
| [AI_LOG.md](AI_LOG.md) | AI assistance |

## 7. Problems and solutions

| Problem | Solution |
|---|---|
| "Cannot open camera" | Start DroidCam first, close other camera programs, try `--source 1` or `--backend dshow` |
| Black picture | Connect the phone again in DroidCam, restart the program |
| Stays in SEARCH | Show the whole black frame, go closer (a cell needs about 28 pixels), avoid glare |
| Stays in LOCK or READ | Hold the page still for two seconds, more light, wait for the autofocus |
| A word is missing although it is there | Hold the page flat and sharp, press R |
| Wrong grid | Move the right one to the centre and press R, or press N |
| Drawing disappears | The position was not certain. Show the whole page, it returns without reading again |
| Old words | The word file is read only at the start. Start the program again |
| `conda` not found | Use `run.cmd` or `droidcam.cmd` |

## 8. Known limits

* Cells under 28 pixels and tilt above 60° are unreliable.
* Thin serif letters suffer first from motion blur.
* Decorative fonts and handwriting are not supported.
* Dim light together with a hard shadow hides some free letters.
* The whole frame must be visible once. Afterwards it may leave the picture in part.
