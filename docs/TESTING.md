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

| File | Tests | What it protects |
|---|---|---|
| `test_core.py` | 12 | Corner order, inverse matrix, neighbours, profiles, masks, templates, voting, eight directions, palindromes, doubtful words, colours |
| `test_system.py` | 10 | The ten supplied grids, rejection of blank, text, frame and dots, all rotations, tracking, occlusion, blur gate, files, keys, pause, reset |
| `test_tracking.py` | 24 | Large jumps, leaving and returning, pages in four rotations, replacement, wrong corners, status bar on the frame, stage times, mirror |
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

### Live images

63 photographs saved during the live sessions of 16 to 18 December, seven different puzzles. Some show two grids, so there are 74 pages. Each was read **as a single image**, without voting. Source: [snapshots.csv](../results/snapshots.csv). The photographs are private, the table is not.

| Puzzle | Pages read | Letters right | Present words found |
|---|---|---|---|
| Atlas 8 × 8 | 26 | 1637 / 1664 (98.4%) | 200 / 208 |
| Orion 9 × 9 | 1 | 80 / 81 (98.8%) | 8 / 9 |
| Nova 10 × 10 | 4 | 394 / 400 (98.5%) | 40 / 40 |
| Maple 11 × 11 | 1 | 121 / 121 (100%) | 11 / 11 |
| Cedar 12 × 12 | 17 | 2323 / 2448 (94.9%) | 179 / 204 |
| Harbor 14 × 14 | 2 | 390 / 392 (99.5%) | 28 / 28 |
| Quartz 16 × 16 | 8 | 2035 / 2048 (99.4%) | 138 / 144 |
| **Together** | **59** | **6980 / 7154 (97.6%)** | **604 / 644** |

* No false word in any photograph.
* The size was right on all 59 pages. 31 pages had no error at all.
* 15 further photographs were not read: a hand over the frame, strong blur, or a page partly outside the image. "No grid" is the correct cautious answer there.

### What was on the screen during live tracking

Source: [live_readings.csv](../results/live_readings.csv), every solved matrix of every session.

| Session | Version | Letters right while tracking |
|---|---|---|
| 16 December | first version | 98.5% of all shown letters, 69 readings |
| 17 December, Atlas | tracking revision | 64 / 64 |
| 18 December, Atlas | stabilization revision | 64 / 64 |
| 18 December, Quartz | stabilization revision | **225 / 256. Failure, see section 7** |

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

`experiments.motion`: 8 seconds per case, three seeds, 720p, with blur, noise and the caption. Tracked means: the right puzzle, the corners within 0.35 cell.

| Case | Tracked | Remarks |
|---|---|---|
| Still, pan, rotate, tilt, zoom, shake, combined, fast, blur, partly outside | 100% each | 0.4–0.8% of the frames used full detection |
| Hand, pen | 100% | No coloured line over the object. The thin green outline crossed a pen by up to 144 pixels |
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

[timing.json](../results/timing.json), 120 frames at 1280 × 720 including decoding and display drawing: **median 32.7 FPS**, 50 / 95 / 99% = 30.5 / 35.7 / 55.1 ms, slowest 189 ms (the first reading). One full detection in 120 frames. The same video in the real window, while other programs were running: 21.3 FPS ([playback.jsonl](../results/playback.jsonl)).

### Projection accuracy (synthetic video)

Mean error at the four grid corners: 2.95, 2.18, 1.66, 2.46 pixels, largest 3.44. The reference is the outer edge of the frame line, our corners lie on its centre. In this video the line is 9% of a cell wide, which explains most of the error. The residual of the point fit is 0.07 pixels.

### Live sessions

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

## 7. Failure cases

| Failure | Kind | State |
|---|---|---|
| **One wrong corner, 31 wrong letters** (Quartz, 18 December). One corner was 0.75 cells off. The frame line ran through the cells and was read as J and I. The error stayed for the whole session, because the stored page had the same corner. | Live | Reproduced in a test, fixed by `detector.centred`. All 59 correct genuine grids pass the new check, the wrong one is rejected. **Confirmation in front of the camera is open** |
| Thin serif letters in blurred single photographs | Live images | Known limit |
| Frame mostly covered at the first reading | Live images | Not read, as intended |
| Dim light together with a hard shadow hides 19% of the free area | Live image | Known limit |
| A dark pen exactly on the frame line | Synthetic | The outline can cross the pen |
| Strong motion blur | Synthetic, live | Drawing disappears, returns within about 2 s |
| Tilt of 70°, cells under 12 pixels | Synthetic | Not found |

## 8. Still to be confirmed live

With the final version: a full turn of the page, Cedar, the unseen puzzle, the text page, replacement of one puzzle by another, a pen, uneven light, and the corner check. The steps are in [SUBMISSION.md](SUBMISSION.md), part A.
