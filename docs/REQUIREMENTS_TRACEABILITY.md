# Requirements and evidence

Authority is the eight-page course description in references. Page 1 identifies the project. Pages 2–3 specify constraints and the live task. Pages 3–6 define T1–T5. Pages 6–8 cover optional work and submissions. Verified means demonstrated on the named data. Physical-camera checks remain open across all five tasks. The acceptance evidence and exact sample sizes are in [Testing](TESTING.md).

| Page / requirement | Implementation | Check and actual result | Status and limits |
|---|---|---|---|
| 2–3 classical vision, A–Z, no learned recognizer | ar_wordsearch package, static NPZ | Runtime dependency review, only stdlib, cv2 and numpy | Implemented, human code review pending |
| 3 unknown 8–16 dimensions, title and list ignored, 5–10 targets including absent ones | detector, source.load_words | supplied.csv covers 8 through 16 and up to 19 targets including the extra negative | Verified on supplied data |
| 3 one command, 720p median ≥15 FPS | __main__, app, run.cmd | playback.jsonl, 21.67 FPS GUI on generated video | Video verified, camera open |
| 3 AI assistance and individual defense | AI_LOG.md, DISCUSSION_GUIDE_AR.md | Generated disclosure and questions | Students must review and explain |
| T1 unified capture and loop, stages, FPS, pause, snapshots and exit | source.VideoSource, app.run, Engine.mark | test_inputs, test_paused_video_and_release, test_ui_events_and_snapshot_scoring, successful static, directory and 120-frame window playback | File paths verified, live keys require manual check |
| T1 reduced detection and full-scale read | detector.detect, Grid.warp | test_supplied, 10 correct grids | Verified |
| T1 Gaussian, median, bilateral PSNR, time and letter accuracy | preprocessing.smooth, experiments.evaluate.preprocess | preprocessing.csv, comparison.png, 2 noise families × 4 methods | Synthetic verified |
| T1 uneven light thresholds and motion blur | ink, evaluate.blur | Otsu 60%, local variants 100%, 12 motion combinations | Synthetic verified |
| T1 live variation and about ten snapshots | app S, experiments.snapshots | See TESTING.md | Pending physical testing |
| T2 contours, convex frames, content and no-grid rejection | detector.detect, lattice | test_negative rejects blank, frame, text and rectangular object, paired sheets yield two grids | Verified examples, structured distractors remain possible |
| T2 cyclic corners and subpixel precision, forward and inverse warp | geometry.order, Grid, detector.refine | test_order_and_inverse, timing.json ordered means below 0.46 px | Synthetic verified, subpixel adjustment skipped near edges |
| T2 profile count, rules and square cells | period, strip_lines, lattice | test_double_peaks, test_rotation_and_lines, 10/10 supplied dimensions | Verified, centered type assumed |
| T2 rectangle, center, camera center, eight neighbors | Cell, cell_map, update_centers | test_neighbors, test_layer_and_alpha and JSON output | Verified |
| T3 components and consistent normalization | reader.normalize, observe | test_normalization and supplied.csv | Verified, detached strokes may be lost |
| T3 ≥4 fonts, scores, confidence, three alternatives | experiments.templates, reader.compare, decode | test_templates, 676 masks, seven families | Verified, heuristic confidence |
| T3 confusion and ≥5 errors, secondary feature | features, evaluate.supplied | ncc_confusion.csv, enhanced_confusion.csv, errors.json, eight errors analyzed | Verified on development corpus |
| T3 four pixel orientations and word priority | solve.orient | 11/11 sweep rotations perfect, ambiguous case suppresses layer | Verified on varied orientations, low evidence remains risky |
| T3 exact eight-way search, overlaps, multiple paths, palindromes | words.search and Match | test_directions, test_overlap_palindrome, test_supplied | Verified |
| T3 tolerant alternatives and marking | search, overlay.layer, view.dashboard | test_conservative and 10/10 negatives rejected | Verified sample, possible false positives elsewhere |
| T4 five states, recovery, status | Engine.process, read, lost, dashboard | test_tracking, recovery.json, replacement hidden on first frame | Synthetic verified |
| T4 LK, RANSAC, low-point and high-error recovery, ≤20% detection | Tracker.step, Puzzle.refine, Engine.rescue | timing.json, 1/120 detections, 0.314 px mean fitted RMS | Verified synthetic video |
| T4 stable capture, sharpness, voting, cached search and replacement | Engine.read, directional_detail, solve.vote and stabilize, Reference.compare | test_blur_gate, test_voting, test_tracking | Verified synthetic, similar content can escape |
| T4 rotation, tilt, distance and smallest cell | experiments.evaluate.robustness, video.full_turn | turn.json, robustness.csv, 14 px isolated perfect sample, 28+ consistent, 60° perfect, 70° missed | Synthetic limits measured |
| T4 partial occlusion around 25%, uneven lighting | occlusion.Reference | recovery.json, rectangle retained TRACK, shadow reduced highlights | Synthetic only |
| T5 cached colored transparent rounded paths | overlay.layer, Engine.overlay | test_layer_and_alpha, test_tracking cache identity | Verified |
| T5 inverse projection, pose smoothing, mirroring, same frame | project, Engine.process, dashboard | test_supplied, mirrored AVI ran to EOF | File verified, driver mirroring untested |
| T5 status, colored found words, missing words, uncertainty, FPS | view.dashboard | results/example_1.png.dashboard.png and live video GUI | Render verified |
| T5 hide covered areas, measure four corner errors | Reference.view, overlay.project, experiments.video | recovery.json zero observed synthetic leaks, timing.json independent four-corner errors | Real hands and pens pending |
| T5 combined command, debug and reset | app.main, debug_view, Engine.reset | static CLI, Windows launcher, diagnostics, 120-frame playback | Camera and physical key interaction pending |
| 8 package, README, requirements, tests, results, log | project root and results | 62 tests passed and evidence saved | Prepared |
| 8 report PDF, member contributions, real captures, continuous 2–4 minute recording, individual evaluation with new puzzle | SUBMISSION.md | Outline and protocol provided | Pending owner and team |

T6, B1 and B2 remain separate future work per the project request. The rejection checks and distortion samples do not certify every unseen input.
