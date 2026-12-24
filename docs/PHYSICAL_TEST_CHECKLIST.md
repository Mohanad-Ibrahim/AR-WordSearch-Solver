# Physical test checklist

About 15 minutes, two people are easier than one. This run uses the **final program without the debug window**. All seven recorded sessions so far had it open, so the speed without it has never been measured with the camera.

Do not use `droidcam.cmd` here. It always opens the debug window. Do not press D.

## 1. Prepare

- [ ] Print `references/Word_Search_Print_A4_v2 (1).pdf` (Atlas, Cedar, Quartz), `assets/examples/example_1.png` and both pages of `assets/validation/print.pdf`. Real size, black and white is enough.
- [ ] Phone charged, lens clean, DroidCam connected and its picture visible on the computer.
- [ ] A dark pen and a lamp.
- [ ] Close browsers, video calls and other heavy programs. Plug in the laptop.
- [ ] No people or private things in the picture.

Open Anaconda Prompt, Miniconda Prompt or a normal Command Prompt:

```bat
cd /d C:\Users\mohnd\Desktop\lectures\AR-WordSearch-Solver
```

On another computer, use the folder where you extracted the project. In PowerShell write `.\run.cmd` instead of `run.cmd`.

**In every run:** one puzzle in the picture, show the whole black frame, hold still until the coloured lines appear. **S** saves a snapshot, **R** resets, **Q** ends the run.

## 2. Run 1: Atlas, movement and covering

```bat
run.cmd --source 0 --backend msmf --live --words assets/word_lists/full/puzzle_a_atlas.txt
```

| | Do | Seconds | Expected |
|---|---|---|---|
| [ ] | Hold still, press S. Read the rate in the top bar | 20 | TRACK, 8 words, **15 FPS or more** |
| [ ] | Turn the page slowly through one full circle without stopping. S at the half | 20 | Lines stay on the letters |
| [ ] | Tilt left, right, forward, back. S at a strong tilt | 15 | Lines stay |
| [ ] | Near, then far. S far away | 15 | Lines stay |
| [ ] | Cover about a quarter with the hand. S | 10 | No line on the hand, the others stay |
| [ ] | Lay the pen over two words, not on the black frame. S | 10 | No line on the pen |
| [ ] | Shadow on one half, then the lamp from the side. S | 20 | Lines stay |
| [ ] | Take the page away for 5 seconds, bring it back | 15 | Lines return without a new READ |
| [ ] | Put Cedar in the same place | 10 | The Atlas lines disappear, the top bar shows 12x12 |

Press Q.

## 3. Run 2: Quartz, the largest grid

```bat
run.cmd --source 0 --backend msmf --live --words assets/word_lists/full/puzzle_d_quartz.txt
```

- [ ] Hold still until it is solved, press S, stay in TRACK for 30 seconds. Expected: **15 FPS or more**. One earlier session with this puzzle had only 13.9.
- [ ] Press R, show it from another angle, press S. Do this twice. Expected: 18 words, no block of wrong letters in a corner.

Press Q.

## 4. Run 3: unseen puzzle, then ordinary text

```bat
run.cmd --source 0 --backend msmf --live --words assets/validation/words.txt
```

- [ ] Page 1 of the validation print. Hold still, S. Expected: 13x13, nine words found, ZEBRA grey.
- [ ] Move and turn it, S.
- [ ] Press R, take the puzzle away, show page 2 (ordinary text) for 15 seconds, S. Expected: SEARCH, "No regular letter grid", no lines.

Press Q.

## 5. Run 4: the exact command of the assignment

```bat
conda activate ocr311
python -m ar_wordsearch --source 0 --words words.txt
```

- [ ] Show the printed `example_1.png`. Expected: eight words found, ROBOT grey. Press Q.
- [ ] If the camera does not open, note it, then try `python -m ar_wordsearch --source 0 --backend msmf --words words.txt`.

## 6. Evaluate

Every run with `--live` wrote a folder. List the newest ones, then evaluate each of them:

```bat
conda activate ocr311
dir /b /ad /o-n results\live_camera
python -m experiments.sessions results/live_camera/<session>
python -m experiments.snapshots
```

`experiments.snapshots` reads all saved photographs again and takes a few minutes.

| Question | Where | Required |
|---|---|---|
| Speed | `median_fps` | at least 15 |
| Full detection while the page is still | `detections_in_still_frames` / `still_frames` | at most 20% |
| Directions seen in the full turn | `directions_seen_deg` | 0 to 330 in steps of 30 |
| Covered by at least a quarter | `frames_with_quarter_covered` | more than 0 |
| Letters and words | `results/snapshots.csv`, `results/live_readings.csv` | – |

Write the results in [TESTING.md](TESTING.md), also the bad ones.

## 7. Notes of this session

| | |
|---|---|
| Date, computer, phone | |
| Rate, Atlas and Quartz | |
| What failed, and when | |
| Snapshots chosen for the submission (about ten, nothing private) | |

`results/live_camera/` contains pictures of your room. Do not share the folder. Copy only the chosen snapshots.
