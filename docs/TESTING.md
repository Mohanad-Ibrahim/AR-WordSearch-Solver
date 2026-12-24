# Tests and measured results

Every number belongs to one of four kinds. They are never mixed.

| Kind | Meaning |
|---|---|
| **Printed images** | The supplied digital pages and examples, no camera |
| **Synthetic** | Images or video that we generate, so the true answer is known exactly |
| **Replayed** | A movement recorded by the real camera, applied to a genuine page image. Not live |
| **Live** | DroidCam and printed paper in front of the phone |

Computer: Intel Core i5-10500H, Windows 11, environment `ocr311` (Python 3.11.15, NumPy 2.4.6, OpenCV 5.0.0.93). Camera: phone with DroidCam, 1280 × 720.

## 1. Run the tests

```bat
conda activate ocr311
python -m unittest discover -v
```

73 tests, about two minutes. They use real pixels, real files and the real engine.

The tests need Pillow and the Windows fonts, the program does not. On a new computer: `pip install -r requirements-dev.txt`. Without Pillow five of the six test files stop at the import and only `test_references.py` (3 tests) runs. Its notebook checks are skipped when the course notebooks in `lectures/` are missing. They are not in Git and not in the shared archive.

| File | Tests | What it protects |
|---|---|---|
| `test_core.py` | 10 | Corner order, inverse matrix, neighbours, profiles, masks, templates, voting, eight directions, palindromes, doubtful words, colours |
| `test_system.py` | 10 | The ten supplied grids, rejection of blank, text, frame and dots, all rotations, tracking, occlusion, blur gate, files, keys, pause, reset |
| `test_tracking.py` | 26 | Large jumps, leaving and returning, pages in four rotations, replacement, wrong corners, status bar on the frame, stage times, mirror |
| `test_evidence.py` | 16 | One bad frame never causes a new reading, shadows and blur hide nothing, better reference without drift, repeated frames |
| `test_live.py` | 8 | Log errors never stop the program, loss records, limits |
| `test_references.py` | 3 | Every lecture reference exists in the notebooks, every documented function exists |

## 2. Repeat the measurements

```bat
python -m experiments.evaluate
python -m experiments.video
python -m experiments.motion
python -m experiments.replay results/live_camera/<session>
python -m experiments.snapshots
python -m experiments.sessions results/live_camera/<session>
python -m experiments.unseen
```

| Command | Writes | Kind |
|---|---|---|
| `evaluate` | supplied.csv, confusion tables, errors.json, preprocessing.csv, robustness.csv | Printed images, synthetic |
| `video` | motion.avi, timing.json, recovery.json, turn.json | Synthetic |
| `motion` | tracking.json | Synthetic |
| `replay` | a table on the screen | Replayed |
| `snapshots` | snapshots.csv, live_readings.csv | Live images, scored later |
| `sessions` | the table of section 6 on the screen | Live, from the log |
| `unseen` | assets/validation | Print material |

Do not run anything else during `video`. It measures time.

## 3. Letter recognition

### Printed images

Ten grids, 8 × 8 to 16 × 16. Source: [supplied.csv](../results/supplied.csv).

| Measure | Result |
|---|---|
| Grids found, size and orientation right | 10 of 10 |
| Letters, full method | 1431 of 1431 |
| Letters, plain NCC without shape features | 1423 of 1431 (99.44%) |
| Present words found | 114 of 114 |
| Absent words reported by mistake | 0 of 10 |

These images were also used during development. The result is not a forecast for new cameras. A new puzzle in a font outside the template bank (Trebuchet, 13 × 13, [assets/validation](../assets/validation)) gave 169 of 169 letters and 9 of 9 words, and the absent word ZEBRA was not reported.

### New random puzzles (synthetic)

In the final audit 48 random puzzles were generated with fonts outside the template bank and passed through the complete engine with a small shake. The generator is not part of the project.

| Measure | Result |
|---|---|
| Puzzles solved | 47 of 48. In the last one the generator cut off the top of the frame, so "no grid" was right |
| Letters | 6719 of 6775 (99.2%) |
| Present words found | 301 of 310 |
| Absent words reported by mistake | 0 of 113 |
| Pages without a grid rejected | 9 of 9 |

Most errors belong to Cambria Bold and Segoe UI.

### Live images

67 photographs saved during the live sessions of 16 to 21 December, seven different puzzles. Some show two grids, so there are 78 pages. Each was read **as a single image**, without voting. Source: [snapshots.csv](../results/snapshots.csv). The photographs are private, the table is not.

| Puzzle | Pages read | Letters right | Present words found |
|---|---|---|---|
| Atlas 8 × 8 | 28 | 1765 / 1792 (98.5%) | 216 / 224 |
| Orion 9 × 9 | 1 | 80 / 81 (98.8%) | 8 / 9 |
| Nova 10 × 10 | 4 | 394 / 400 (98.5%) | 40 / 40 |
| Maple 11 × 11 | 1 | 121 / 121 (100%) | 11 / 11 |
| Cedar 12 × 12 | 17 | 2323 / 2448 (94.9%) | 179 / 204 |
| Harbor 14 × 14 | 2 | 390 / 392 (99.5%) | 28 / 28 |
| Quartz 16 × 16 | 10 | 2547 / 2560 (99.5%) | 174 / 180 |
| **Together** | **63** | **7620 / 7794 (97.8%)** | **656 / 696** |

* No false word in any photograph.
* The size was right on all 63 pages. 35 pages had no error at all.
* The four photographs of 19 and 21 December had no error (640 of 640 letters). Without them the result is 97.6%.
* 15 further pages were not read: a hand over the frame, strong blur, or a page partly outside the image. "No grid" is the correct cautious answer there.

### What was on the screen during live tracking

Source: [live_readings.csv](../results/live_readings.csv), every solved matrix of every session.

| Session | Version | Letters right while tracking |
|---|---|---|
| 16 December | first version | 98.5% of all shown letters, 69 readings |
| 17 December, Atlas | tracking revision | 64 / 64 |
| 18 December, Atlas | stabilization revision | 64 / 64 |
| 18 December, Quartz | stabilization revision | **225 / 256. Failure, see section 7** |
| 19 December, Atlas | final version | 64 / 64 |
| 19 December, Quartz | final version | 256 / 256 |
| 21 December, Quartz, then Atlas, then Quartz | final version | 256 / 256, 64 / 64, 256 / 256 |
| 21 December, Atlas | final version | 64 / 64 |

### Error analysis

**Printed images, plain NCC.** All eight errors. The full method corrects them.

| Cell (row, column from 0) | True → read | Reason | Corrected by |
|---|---|---|---|
| Quartz (5,10) | O → Q | Thick round stroke fits a bold Q | Lower right corner |
| Maple (0,1), (8,7) | R → H | Leg of R is almost vertical | One closed hole |
| Maple (1,9), (6,7), (10,9) | R → P | Leg is thin, bowl is the same | Ink in the lower right |
| Summit (10,5), (13,13) | F → E | Serif foot looks like a short bar | Lower right corner stays empty |

**Live images.** 174 wrong letters. The most frequent: L → I (16), G → C (12), E → F (10), D → I (9), H → I (8), G → I (7), O → I (6).

* Most come from three Cedar photographs taken during movement (65%, 81% and 79% right). Cedar is printed in a thin serif font. Horizontal motion blur removes the thin strokes, and only the thick vertical stroke remains. It looks like I.
* G → C and E → F lose a short inner or lower stroke at small size.
* T → F, I → W, O → B occur in the cells under the white DroidCam caption.
* In live use such frames are rejected by the sharpness check, and three frames vote.

Most confused pairs overall: L/I, G/C, E/F, D/I, O/Q.

## 4. Preprocessing (synthetic)

[preprocessing.csv](../results/preprocessing.csv), one clean 10 × 10 board.

| Filter | Gaussian noise: PSNR / letters | Impulse noise: PSNR / letters | Time |
|---|---|---|---|
| none | 19.7 dB / 100% | 15.4 dB / 97% | – |
| Gaussian | 20.6 dB / 100% | 20.2 dB / **100%** | 0.04 ms |
| Median | 23.1 dB / 100% | **25.1 dB** / 99% | 0.04–0.09 ms |
| Bilateral | 22.7 dB / 100% | 15.4 dB / 96% | 0.7 ms |

| Uneven light | Letters |
|---|---|
| Otsu alone | 60% |
| Adaptive mean, adaptive Gaussian, background normalization | 100% each |

Motion blur on cells of 36 pixels: 3 px 100%, 7 px 82–96%, 11 px 28–57%, 15 px 8–13%.

## 5. Limits (synthetic)

[robustness.csv](../results/robustness.csv), 41 cases, single images.

| Question | Answer |
|---|---|
| Smallest cell | From **28 pixels** every case was perfect. 12 to 24 pixels gave 90–100%. 9 pixels was not found |
| Largest tilt | **60°** perfect, 65° 90%, 70° not found |
| Rotation | 11 of 11 angles perfect |
| Fonts outside the bank | Georgia, Tahoma Bold, Trebuchet 100%. Cambria Bold 95.3% |

## 6. Tracking and speed

### Synthetic movement

`experiments.motion`: 17 cases of 8 seconds, three seeds each (51 runs), 720p, with blur, noise and the caption. The repeated run on 24 December gave the same table. Tracked means: the right puzzle, the corners within 0.35 cell.

| Case | Tracked | Remarks |
|---|---|---|
| Still, pan, rotate, tilt, zoom, shake, combined, fast, blur, partly outside | 100% each | 0.4–0.8% of the frames used full detection |
| Hand, pen | 100% | No coloured line over the object. The thin green outline crossed a hand by up to 124 pixels and a pen by up to 144 pixels |
| Page covered and shown | 100% | |
| Page leaves and returns | 95.2% | Back after about 2 s of blur and partial view |
| Puzzle replaced | 91.2% | New puzzle solved after 0.6 s (median), no old drawing in between |

Engine time per frame: median 17–20 ms, 95% under 29 ms (59 ms in the replacement case, which reads).

### Replayed camera path

`experiments.replay` applies the movement recorded on 17 December to a genuine image.

| Motion blur, share of the exposure | 0 | 0.3 | 0.6 |
|---|---|---|---|
| Frames tracked | 100% | 98.6% | 93.5% |
| Wrong puzzle or place shown | 0 | 0 | 0 |
| Losses | 0 | 18, each 1–3 frames | 48, each 2–7 frames |
| Corner error, median / 95% | 3.0 / 6.5 px | 3.0 / 8.2 px | 3.0 / 6.8 px |
| Free cells hidden by mistake | 0.1% | 0.2% | 0.2% |
| Full detections / readings | 12 / 1 | 51 / 1 | 158 / 1 |
| Engine time, median / 95% | 18 / 29 ms | 19 / 36 ms | 24 / 53 ms |

### Speed of the whole pipeline (synthetic video)

[timing.json](../results/timing.json), 120 frames at 1280 × 720 including decoding and display drawing: **median 36.5 FPS**, 50 / 95 / 99% = 27.4 / 32.4 / 52.7 ms, slowest 167 ms (the first reading). One full detection in 120 frames. An earlier run on 18 December gave 32.7 FPS. The load of the computer changes the result by about this much.

The complete command line program on video files, on the quiet computer:

| | 13 × 13 | 16 × 16 |
|---|---|---|
| Without a window | 28.4 FPS | 31.7 FPS |
| **Normal window (command of the assignment)** | **21.4 FPS** | **20.2 FPS** |
| With `--debug` | 13.3 FPS | 13.3 FPS |

The debug window alone brings the program under the required 15 FPS here. It is for explanation, not for the demonstration.

### Projection accuracy (synthetic video)

Mean error at the four grid corners: 2.95, 2.18, 1.66, 2.46 pixels, largest 3.44. The reference is the outer edge of the frame line, our corners lie on its centre. In this video the line is 9% of a cell wide, which explains most of the error. The residual of the point fit is 0.07 pixels.

### Live sessions

All seven sessions ran **with the debug window open**. A session without it is still missing.

| | 17 Dec, Atlas | 18 Dec, Atlas | 18 Dec, Quartz | Required |
|---|---|---|---|---|
| Length | 97 s | 123 s | 79 s | |
| Median rate, debug window open | 27.9 FPS | 23.3 FPS | 18.4 FPS | ≥ 15 |
| New camera images per second | 23.0 | 17.2 | 12.9 | DroidCam repeats images |
| Tracked after the first lock | ≥ 92% of the time | 85% of the time | 79% of the time | |
| Full detection, still page | **0 of 641 frames** | **0 of 494 frames** | **0 of 217 frames** | ≤ 20% |
| Full detection, all frames after the first lock | 6.0% | 11.7% | 18.1% | |
| Losses | – | 7 | 13 | |
| Back within | – | 0.18–1.40 s (5 of 7) | 0.17–1.27 s (11 of 13) | |
| Letters | 64 / 64 | 64 / 64 | 225 / 256 | |
| Cells, smallest to largest | 32–160 px | 27–84 px | 18–41 px | |
| Frames tracked with ≥ 25% of the cells covered | – | 35 | 63 | ~25% |

The sessions contain deliberate hand covers and removal of the page, therefore the tracked share is not 100%. A loss that did not end within two seconds is recorded without a recovery time. "Still" means that no corner moved by a pixel between two frames.

Four newer sessions with the final version:

| | 19 Dec, Atlas | 19 Dec, Quartz | 21 Dec, Quartz → Atlas → Quartz | 21 Dec, Atlas | Required |
|---|---|---|---|---|---|
| Length | 60 s | 66 s | 263 s | 263 s | |
| Median rate, all frames | 17.8 FPS | **13.9 FPS** | 30.2 FPS | **11.8 FPS** | ≥ 15 |
| Median rate while tracking | 18.0 FPS | **13.8 FPS** | 19.4 FPS | 19.0 FPS | |
| New camera images per second | 12.8 | 9.0 | 9.5 | 4.9 | |
| Engine time, median / 95% | 32.5 / 59.8 ms | 48.1 / 105.9 ms | 6.1 / 36.0 ms | 10.4 / 65.0 ms | |
| Tracked after the first lock | 94% | 84% | 35% | 16% | |
| Full detection, still page | 0 of 214 | 0 of 174 | 0 of 470 | 0 of 131 | ≤ 20% |
| Full detection, all frames after the first lock | 4.6% | 14.2% | 67.5% | 75.7% | |
| Losses / back within 2 s | 4 / 4 | 8 / 6 | 16 / 12 | 9 / 7 | |
| Letters | 64 / 64 | 256 / 256 | all right, three readings | 64 / 64 | |
| Cells, smallest to largest | 32–56 px | 17–46 px | 19–58 px | 25–83 px | |
| Frames tracked with ≥ 25% of the cells covered | 0 | 1 | 39 | 0 | ~25% |

* **19 December, Quartz: the required rate was not reached.** The engine alone needed 48 ms in the median. Two days later the same puzzle ran at 19.4 FPS while tracking. Another program may have used the processor. This was not recorded, so **the cause is not known**.
* **21 December, Atlas:** the DroidCam picture turned black after about 100 seconds. The program kept searching in black images. That explains the tracked share of 16% and the low overall rate. While the page was visible it ran at 19.0 FPS.
* **21 December, first session:** for long periods no page was in the picture, so the 30.2 FPS are mostly idle frames. The number to compare is 19.4.
* **Replacement works live:** Quartz, Atlas and Quartz again were each read correctly.

All seven sessions together: **0 full detections in 2341 still frames**, and at least 138 frames tracked with a quarter or more of the cells covered. In the six sessions with loss records, 45 of 57 losses ended within two seconds. No session contains a full turn of the page.

## 7. Failure cases

| Failure | Kind | State |
|---|---|---|
| **One wrong corner, 31 wrong letters** (Quartz, 18 December). One corner was 0.75 cells off. The frame line ran through the cells and was read as J and I. The error stayed for the whole session, because the stored page had the same corner. | Live | Reproduced in a test, fixed by `detector.centred`. All 59 correct genuine grids of that time pass the new check, the wrong one is rejected. **Confirmed live:** three Quartz readings on 19 and 21 December, 256 of 256 letters each |
| **Rate under 15 FPS** (Quartz, 19 December, 13.9 FPS, debug window open) | Live | Cause not known. Measure again without the debug window |
| DroidCam picture turns black (21 December) | Live | Outside the program. It stays in SEARCH. Connect the phone again |
| Thin serif letters in blurred single photographs | Live images | Known limit |
| Frame mostly covered at the first reading | Live images | Not read, as intended |
| Dim light together with a hard shadow hides 19% of the free area | Live image | Known limit |
| A dark pen exactly on the frame line | Synthetic | The outline can cross the pen |
| Strong motion blur | Synthetic, live | Drawing disappears, returns within about 2 s |
| Tilt of 70°, cells under 12 pixels | Synthetic | Not found |

## 8. Still to be confirmed live

* **Speed without the debug window.** All live rates above include it.
* One continuous full turn of the page
* The unseen 13 × 13 puzzle
* The page of ordinary text
* A pen over the words
* Lamp and shadow while tracking
* The exact command of the assignment, without `--backend msmf`

Confirmed since 18 December: the corner check, replacement of a puzzle, the status bar and the stage times on the picture. The steps for the rest are in [PHYSICAL_TEST_CHECKLIST.md](PHYSICAL_TEST_CHECKLIST.md).
