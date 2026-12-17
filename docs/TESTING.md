# Reproduction and measured results

Use the project root and `conda activate ocr311`. The included assets are ready. To regenerate from the untouched originals, the two archives expand into assets/examples and assets/word_lists. `experiments/render.ps1` uses Windows.Data.Pdf with the local Windows renderer. Run the script in an allowed PowerShell session or paste its contents into the console. It writes four paired page images under assets/print and eight inspection renders in tmp/pdfs. It needs no package install. Windows raster density can vary. Supplied results used 2250×1591 print pages.

```bat
python -m experiments.templates
python -m unittest discover -v
python -m experiments.evaluate
python -m experiments.video
python -m ar_wordsearch --source results/motion.avi --words assets/motion_words.txt --metrics results/playback.jsonl
```

Template regeneration is optional. Pillow 13 and the local fonts listed in experiments/templates.py are needed for offline generation. Unit and integration tests use standard unittest. The last three commands refresh measurements, including the AVI and JSON. Keep a copy of the results if comparing runs. The GUI command closes at end of video. For an uninterrupted metrics file, median FPS is 1000 divided by the median interval_ms. The first interval includes initialization. Do not mix pauses with timed runs.

## Evidence

* 18 tests passed. tests/test_core.py covers permutations, inverse mappings, neighbor graphs, multi-peak profiles, masks, A–Z, vote, all eight directions, overlapping palindromes, uncertainty and compositing. tests/test_system.py checks official and print cases, rejects four negative scenes, tests lined rotations, tracking, replacement, occlusion, severe blur, files and validation. Two CLI tests simulate key inputs, verify pause, resume, resource release, grid cycling, debug, reset and save calls, and exercise Atlas scoring in memory.
* Ground truth for the two examples was manually transcribed from the images by the assistant. The integration test checks highlighted centers against the provided solution images. For the other eight grids, experiments/truth.py extracts letters from SVG text in the HTML key. The full lists are positives, and the difference between challenge and full lists provides the negatives. Runtime receives only the ordinary target strings. The left/right test index is solely for matching each detected grid with its independent key.
* [Supplied results](../results/supplied.csv) cover 10/10 detected, correct dimensions and upright decisions, 1,431/1,431 enhanced letters and 1,423/1,431 baseline letters (99.44%). Across grid-target pairs TP=114, TN=10, FP=0 and FN=0. Precision TP/(TP+FP) and recall TP/(TP+FN) both equal 1 on this set. Results reuse development data. They are not estimates of accuracy on new cameras.
* [Baseline confusion](../results/ncc_confusion.csv) and [enhanced confusion](../results/enhanced_confusion.csv) use true rows, predicted columns and a final unknown column. Baseline uses raw NCC with the same extraction and selected orientation. [Errors](../results/errors.json) gives coordinates and candidates. The experiment isolates scoring, with no second orientation search for the baseline.

## Error analysis

Zero-based coordinates identify all eight baseline errors. Compare the original masks and runner-up scores before drawing conclusions about other fonts.

| Puzzle and cell | True → NCC | Explanation and correction |
|---|---|---|
| Quartz (5,10) | O → Q | Thick bowl matched a Q template. The lower-right region and aspect penalty favor O. |
| Maple (0,1) | R → H | Almost vertical right leg resembles a second stem. An enclosed upper counter favors R. |
| Maple (1,9) | R → P | Narrow descending leg contributes fewer pixels than the shared bowl. Lower-right occupancy helps. |
| Maple (6,7) | R → P | A second instance shows the same font mismatch. A P template lacks the extended leg. |
| Maple (8,7) | R → H | Horizontal join resembles the crossbar. Hole evidence penalizes H. |
| Maple (10,9) | R → P | The lower-right stroke was decisive even with a small score gap. |
| Summit (10,5), (13,13) | F → E | The serif foot looks like a short bottom bar. The far right of the bottom band stays empty. |

These are plausible shape explanations. The aggregate ablation compares all features together. No enhanced errors occurred on this corpus for O/Q/D, I/L, U/V, B/P/R or C/G. A missing Q tail or a filled C opening remains a risk.

## Stress tests

[Filter chart](../results/comparison.png) and [raw measurements](../results/preprocessing.csv) use a clean 360×360 synthetic grid, seed 108, Gaussian σ36 or 3% impulses of each sign. Time averages 30 filter or threshold operations, excluding reading. The uneven intensity ramp runs from 22% to 100%. Global Otsu gave 60% letters and both adaptive methods and normalization gave 100%. The motion kernels span 3–15 px in three directions. At 11 px accuracy fell to 28–54% on this 36 px pitch.

[Robustness sweep](../results/robustness.csv) uses independent pinhole geometry at 1280×720. The 41 cases include combined effects. Detection and dimensions succeeded in 39/41. Semantic orientation with mean ordered corner error under 15 px and no ambiguity passed 38/41. Failed detections receive zero accuracy. The 11 planar rotations all had perfect matrices. Of the listed pitches 14 px was the smallest perfect run. At 16 px accuracy fell to 94% due to resampling. Every tested pitch from 28 through 44 was perfect. Treat 28 as a starting recommendation. Y-axis tilt reached 60° with perfect letters, 65° with 90%, 70° without detection. Camera model uses focal length 1050 px. Static blur tests bypass video quality gates to expose degradation.

Reserved typefaces Georgia, Tahoma Bold, Trebuchet and Cambria Bold are outside the bank. They used separate seeded placements and dimensions 8, 11, 13 and 16. The first three achieved 100% and the last 95.31%. All found five targets. Seeds and rotations are fixed in experiments/synthetic.py and evaluate.py. This small sample does not cover handwriting, curved pages or decorative fonts.

## Speed and tracking

Intel Core i5-10500H, Windows, existing ocr311 environment. [Per-frame benchmark](../results/timing.json) uses 120 synthetic MJPEG frames at 1280×720, including initialization, recognition, decoding and dashboard construction. Generation, disk output, imshow and playback waits are excluded. Median 42.73 FPS, total throughput 37.87 FPS. Frame milliseconds p50 23.40, p90 29.60, p95 31.15, p99 67.80, max 185.56. Mean ms when invoked follow.

| Decode | Gray | Detect | Seed | Flow | Clarity | Read | Layer | Anchor | Verify | Project | UI |
|---|---|---|---|---|---|---|---|---|---|---|---|
|3.85|0.33|21.71|16.20|6.75|1.65|75.36|9.12|3.12|1.91|4.10|6.99|

Read includes four-way orientation on the first observation. Stage averages are conditional, so adding this row would misstate steady-state cost. [Actual GUI playback](../results/playback.jsonl) included pacing and logging. Median 21.67 FPS, throughput 21.03 FPS and p95 interval 51.24 ms. Both runs clear 15 FPS on this video. The GUI may play slower than the nominal 30 FPS. No camera FPS has been measured.

One detection in 120 frames (0.83%), 116 frames tracked, average 100.2 points, 100% RANSAC inliers among forward-backward survivors, 0.314 px mean fitted RMS. Ordered independent mean corner distances TL/TR/BR/BL were 0.451/0.327/0.221/0.381 px. Maxima were 1.132/0.837/0.853/0.750 px. [Continuous turn](../results/turn.json) used one detection over 190 frames, 186 tracked, 0.706 px mean corner distance.

[Recovery](../results/recovery.json) records settled synthetic obstruction tests and state sequences. The 230×230 rectangle covers 25% of a 460×460 grid. Finger, rectangle and pen obscured 2,871, 13,830 and 1,910 highlighted pixels respectively. Zero pixels were painted on the object masks at the measured frames. Visible overlay fractions were 82%, 46% and 76%. A sharp half-page shadow reduced visibility to 80%. Global dimming retained almost all highlights. A different same-sized board triggered LOST immediately and TRACK on the sixth frame. Removing and returning the board restored TRACK after five returned frames. Human occluders and real lighting require separate tests.

## Tracking revision of 17 December 2026

39 tests pass. This section replaces the tracking and recovery figures above. Evaluation labels now come from the original archives in `references`, so editing a list in `assets/word_lists` cannot change the truth.

**Synthetic movement.** `python -m experiments.motion` simulates repeated frames, exposure blur, noise, JPEG, clutter and the caption. Eight seconds, three seeds, 720p. A frame counts as tracked when at least 70% of the grid is visible, the right puzzle is shown and the mean corner error stays below 0.35 cell. Raw rows are in [tracking.json](../results/tracking.json).

| Scenario | Before | After | | Scenario | Before | After |
|---|---|---|---|---|---|---|
| Still, rotation, tilt, zoom | 100% | 100% | | Motion blur | 42.8% | 100% |
| Horizontal | 43.9% | 100% | | Caption over the page | 45.2% | 100% |
| Vertical | 73.6% | 100% | | Hand, pen while moving | 74.7% | 100% |
| Hand shake | 76.3% | 100% | | Page covered, then shown | 97.9% | 100% |
| Combined | 74.7% | 100% | | Page leaves and returns | 77.3% | 95.2% |
| Fast | 17.4% | 100% | | Puzzle replaced | 46.5% | 93.4% |
| Partly outside the image | 18.9% | 100% | | | | |

Movement scenarios use one or two full detections each. No stale overlay was drawn (earlier: up to 86 frames per scenario). The replacement figure includes about 0.5 s to read the new puzzle. Median engine time rose from about 9 to 13 ms.

**Genuine pixels, artificial movement.** 51 saved captures, one step each, combining a jump up to one cell, zoom up to 8% and rotation up to 5°. Correct poses 459/765 before, 739/765 after. Five were wrong, and 21 rejected. Verification then runs on every tracked pose.

**Genuine detection.** 35/51 before, 45/51 after, no wrong dimensions. These captures were saved by the earlier version while it worked, so they are easier than average.

**Known failures.** The green outline may cross a pen or finger on the frame line for a few frames (6 of 119, at most 88 pixels). Highlights did not leak. Six genuine captures are still not detected from a single frame. Physical tracking has **not** been measured for this version.

## Stabilization revision of 18 December 2026

62 tests pass (`python -m unittest discover -v`). New: [test_evidence.py](../tests/test_evidence.py) (blur, a hand and one sighting of another page never cause a new reading; a 7 px offset is corrected and the neighbouring letter rejected; shadows and blur hide nothing; a better reference replaces a blurred first one without drift; repeated frames), loss records and the repeated-frame panel in [test_live.py](../tests/test_live.py), a page leaving quickly and a replacement that shares many letters in [test_tracking.py](../tests/test_tracking.py). Every new test was seen failing first.

**Synthetic movement**, same cached frames, before → after. All movement scenarios stay at 100%. Page leaves 95.2% → 95.2%, replaced 93.4% → 91.2%, stale frames 0 → 0, highlight leaks 0 → 0. Median engine time 14–17 → 18 ms, p95 23–28 → 20–24 ms. Replacement is slower (0.53 → 0.60 s median, 0.9 s for a page that shares a third of its letters with the old one), because one sighting no longer counts. The green outline crossed a pen on the frame line by up to 144 pixels (before 87). A dark pen on the black frame line cannot be separated from it.

Measured corner error rose from 0.5 to about 2 px. The cause is a convention, not drift: corners now lie on the centre of the printed frame line instead of its outer edge. The synthetic line is 9% of a cell wide. On the printed pages the two conventions differ by at most 0.6 px at print resolution.

**Identity and occlusion on genuine pixels** (10 hand-labelled captures). Same page: agreement ≥0.54 with a 4 px offset, ≥0.63 blurred, ≥0.47 with motion blur. Another puzzle ≤0.09, a slip by one cell ≤0.10, blurred slip ≤0.32. A finger stays 100% hidden. Wrongly hidden clear area: hard shadow 13.1% → 0%, with a pose error of 4–5 px 97–100% → 2–4%. Dim light with a hard shadow still hides 19%. Weak "another puzzle" evidence occurred in 0 of 90 genuine same-page views.

**Real camera path** (`python -m experiments.replay results/live_camera/<session>`). The poses logged on 17 December move the saved capture, caption removed, with three amounts of exposure blur. Before → after:

| Blur | Tracked | Losses | Wrongly hidden | Flicker | Detections | Error p95 | Engine ms p50 / p95 / max |
|---|---|---|---|---|---|---|---|
| none | 100% → 100% | 0 → 0 | 1.1% → 0.1% | 0.38% → 0.07% | 12 → 12 | 5.8 → 6.5 px | 14.6/34.7/398 → 17.8/24.8/82 |
| 0.3 frame | 98.4% → 98.6% | 21 → 18 | 1.7% → 0.2% | 0.79% → 0.16% | 63 → 51 | 8.4 → 8.2 px | 15.5/57.4/116 → 18.5/36.4/109 |
| 0.6 frame | 90.9% → 93.5% | 50 → 48 | 2.9% → 0.2% | 1.54% → 0.18% | 214 → 158 | 8.8 → 6.8 px | 15.2/57.1/113 → 19.8/44.6/89 |

No wrong pose was shown in either version. The puzzle was read once. With an added finger, pen or shadow (0.3 frame blur, 50 s) tracking was 99.7–99.8% in both, but the shadow hid 18% of clear letters before and 0.1% after, and the p95 error fell from 10.2 to 3.9 px. The truth here is the old version's logged pose, which was itself up to 4.5 px off.

**Speed.** [timing.json](../results/timing.json): median 31.3 ms per frame including decoding and the panel (before 27.1), p99 55 ms (before 67). The first ORB call started OpenCL (200 ms) at the moment a puzzle was stored. It now starts with the engine.

**Not measured.** Physical tracking of this version.

## Genuine snapshots

Use only captures of the same puzzle in a scoring folder. Press S approximately ten times across distances, rotations, lighting and tilt. Keep an accompanying note of conditions and any wrong selection. For Atlas use

```bat
python -m experiments.snapshots puzzle_a_atlas snapshots
```

The command writes results/snapshots_puzzle_a_atlas.csv. For other puzzle identifiers use the first column of supplied.csv. Add `--grid 2` if the intended sheet is consistently second. Missing detections count as zero. Evaluate channel alignment and covered regions visually against the saved dashboard. Keep these records separate from synthetic results.
