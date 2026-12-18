# Physical session, video and submission

## A. Final physical session (about 15 minutes)

Purpose: confirm the final version with the camera. Everything is recorded automatically by `--live`. You only move the paper.

**Prepare**

- [ ] Print page 1 of `references/Word_Search_Print_A4_v2 (1).pdf` (Atlas and Cedar), the page with Quartz, and both pages of `assets/validation/print.pdf`. Real size, black and white is enough.
- [ ] Phone charged, lens clean, DroidCam connected.
- [ ] A lamp, a dark pen.
- [ ] No people or private things in the picture.

**Rules.** Show one puzzle at a time and cover its neighbour. Show the whole frame and hold still until coloured lines appear. Press **S** where the table says so: these become the snapshots. End each run with **Q**.

### Run 1: Atlas, 8 × 8

```bat
droidcam.cmd
```

| Step | Do | Seconds | Expect |
|---|---|---|---|
| 1 | Hold still. **S** | 20 | TRACK, words in the top bar, times in the bottom bar |
| 2 | Turn the page slowly through a full circle. **S** at the half | 20 | Lines stay on the letters |
| 3 | Tilt it left, right, forward, back. **S** at a strong tilt | 15 | Lines stay |
| 4 | Near, then far. **S** at the far end | 15 | Lines stay |
| 5 | Normal quick movement, like showing it to a person | 10 | May disappear for a moment |
| 6 | Cover about a quarter with the hand. **S** | 10 | No line on the hand, the rest stays |
| 7 | Lay a pen over two words. **S** | 10 | No line on the pen |
| 8 | Shadow on one half, then the lamp from the side. **S** | 15 | Lines stay |
| 9 | Take the page away for 5 seconds, bring it back | 15 | Lines return without READ |
| 10 | Lay **Cedar** in the same place | 10 | Atlas lines disappear at once, 12x12 appears |

### Run 2: Cedar, 12 × 12

```bat
droidcam.cmd --words assets/word_lists/full/puzzle_b_cedar.txt
```

Hold still 15 s (**S**), move normally 15 s, turn it 90° (**S**).

### Run 3: Quartz, 16 × 16 (corner check)

```bat
droidcam.cmd --words assets/word_lists/full/puzzle_d_quartz.txt
```

Hold still until it is solved (**S**). Press **R** and show it from another angle. Repeat four times. Expected: never a block of wrong letters in a corner.

### Run 4: unseen puzzle, then ordinary text

```bat
droidcam.cmd --words assets/validation/words.txt
```

Hold still (**S**), move, turn (**S**). Nine words must be found, ZEBRA must stay grey. Then press **R** and show the text page for 15 seconds (**S**). Expected: SEARCH, "No regular letter grid".

**Afterwards** write "session finished" in the chat and add anything strange that you saw. The logs are evaluated with

```bat
python -m experiments.sessions results/live_camera/<session>
python -m experiments.snapshots
```

and the results go into TESTING.md, section 8, and into the report. Failures are reported too.

## B. Demo video (2 to 4 minutes)

One continuous screen recording, live camera, no cuts. Windows: `Win + G` (Game Bar), or OBS if it is already installed.

| Time | Show | Say (short) |
|---|---|---|
| 0:00 | Terminal: the word file, then `droidcam.cmd --words …` | "One command, a printed page, a text file with words." |
| 0:15 | Page enters, SEARCH → LOCK → READ → TRACK | "The five states. The size of the grid is not known before." |
| 0:35 | Point at the top and bottom bar, one missing word | "Found words in their colour, the missing word in grey, the rate and the time of each stage." |
| 0:50 | Turn a full circle | "The answer is read once. Now only the position is followed." |
| 1:10 | Tilt, near, far | "Homography from tracked points with RANSAC." |
| 1:30 | Hand, then pen | "No line on covered cells." |
| 1:50 | Shadow | "Brightness of the paper is divided out." |
| 2:05 | Page away and back | "The solution is kept, only the position is searched." |
| 2:20 | Key D: debug window | "Frame candidates, flat page, row and column profile, letters." |
| 2:40 | Another page in the same place | "The old drawing disappears at once." |
| 2:55 | Text page | "No regular grid, so no drawing." |
| 3:10 | R, then the first page again, Q | "Reset, and end." |

**Checklist before recording**

- [ ] Do one complete rehearsal.
- [ ] Close private windows, switch off notifications.
- [ ] Only the paper and the hand are in the picture.
- [ ] The rate in the top bar stays above 15. If not, close the debug window and other programs.
- [ ] Length between 2:00 and 4:00.
- [ ] Watch the video once completely before submitting.

The program shows one word list per start. To show all words of a second puzzle, use a word file that contains the words of both puzzles.

## C. Report

Source: [report/report.html](report/report.html). Result: [report/report.pdf](report/report.pdf), 4 pages (allowed: 3 to 5).

Yellow fields are open: **names, student numbers, contributions, date**. They cannot be guessed. Every member writes what they really did: for example testing with the camera, printing, choosing words, checking documents, presenting. The use of AI for code and documents is stated in the report and must stay there.

To create the PDF again: open `report.html` in Edge or Chrome, print, "Save as PDF", A4, no headers and footers, background graphics on.

## D. Deliverables (assignment page 8)

| Deliverable | File | State |
|---|---|---|
| Source code, README, requirements.txt, tests | whole project | ready |
| Report, 3–5 pages | docs/report/report.pdf | names and contributions open |
| Video, 2–4 minutes | – | open |
| Snapshots | choose about ten from the session | open |
| Results as CSV or JSON | results/ | ready |
| AI_LOG.md | AI_LOG.md | ready |

**Leave out of the archive:** `results/live_camera/` (rooms and people), `lectures/`, `.git/`, `.claude/`, `__pycache__/`, `tmp/`.
