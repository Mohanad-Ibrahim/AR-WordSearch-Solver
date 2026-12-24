# Physical session, video and submission

## A. Final physical session (about 15 minutes)

Follow [PHYSICAL_TEST_CHECKLIST.md](PHYSICAL_TEST_CHECKLIST.md). It contains the preparation, the exact commands and the expected results. It runs **without the debug window**, because the rate without it has never been measured with the camera.

## B. Demo video (2 to 4 minutes)

One continuous screen recording, live camera, no cuts. Windows: `Win + G` (Game Bar), or OBS if it is already installed.

```bat
run.cmd --source 0 --backend msmf --words assets/word_lists/full/puzzle_a_atlas.txt
```

Not `droidcam.cmd`: it opens the debug window at once.

| Time | Show | Say (short) |
|---|---|---|
| 0:00 | Terminal: the word file, then the `run.cmd` line above | "One command, a printed page, a text file with words." |
| 0:15 | Page enters, SEARCH → LOCK → READ → TRACK | "The five states. The size of the grid is not known before." |
| 0:35 | Point at the top and bottom bar, one missing word | "Found words in their colour, the missing word in grey, the rate and the time of each stage." |
| 0:50 | Turn a full circle | "The answer is read once. Now only the position is followed." |
| 1:10 | Tilt, near, far | "Homography from tracked points with RANSAC." |
| 1:30 | Hand, then pen | "No line on covered cells." |
| 1:50 | Shadow | "Brightness of the paper is divided out." |
| 2:05 | Page away and back | "The solution is kept, only the position is searched." |
| 2:20 | Key D: debug window for a moment, D again to close it | "Frame candidates, flat page, row and column profile, letters." |
| 2:40 | Another page in the same place | "The old drawing disappears at once." |
| 2:55 | Text page | "No regular grid, so no drawing." |
| 3:10 | R, then the first page again, Q | "Reset, and end." |

**Checklist before recording**

- [ ] Do one complete rehearsal.
- [ ] Close private windows, switch off notifications.
- [ ] Only the paper and the hand are in the picture.
- [ ] The rate in the top bar stays above 15 **with the recorder running**. If not, close other programs. The rate falls while the debug window is open.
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
| Source code, README, requirements.txt, requirements-dev.txt, tests | whole project | ready |
| Report, 3–5 pages | docs/report/report.pdf | names, numbers, contributions and date open |
| Video, 2–4 minutes | – | open |
| Snapshots | choose about ten from the sessions, nothing private | open |
| Results as CSV or JSON | results/ | ready |
| AI_LOG.md | AI_LOG.md | ready |

**Leave out of the archive:** `results/live_camera/` (rooms and people), `lectures/`, `.git/`, `.claude/`, `__pycache__/`, `tmp/`.
