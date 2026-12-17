# AI assistance record

The user supplied the assignment, examples, lectures, word lists, printable material, instructions and existing environment. Codex generated the implementation, tests, experiment scripts, measured outputs and documentation in this workspace. No student authorship, human verification or approval of the design is implied.

| Task | Assistance and decisions kept | Rejected, revised or deferred |
|---|---|---|
| Inspection | Read all eight rendered pages and example pairs, inspected notebook operations, fonts, archive data and environment. Used Windows.Data.Pdf and existing Pillow. | No package install, no replacement environment, no upload. |
| T1 | Wrote source iteration, CLI, timing, controls, filters and seeded comparisons. | Avoided chaining all filters. Fixed repeated writes and idle-refresh FPS counts for still images. |
| T2 | Implemented content validation, cyclic corners, subpixel refinement, profile periodicity, connected occupancy and maps. | Rejected largest-rectangle selection. Relaxed area ratio after tilt failures while retaining lattice tests. |
| T3 | Generated static font references, NCC, geometry features, distinct alternatives, orientation, paths and voting. | Reduced crop after inspecting clipped Q. Added lower-right occupancy after R/P and F/E errors. Changed cv.gemm to batched NumPy multiplication after local timing. Removed fixed vote vector length after a unit failure. No OCR or learned recognizers. |
| T4 | Implemented LK, RANSAC, motion gates, reference checks and five states. | Laplacian alone admitted directional blur. Added weakest-direction gradient energy. A full-turn stress test lost the page at frame index 22. Small reference realignments corrected drift. No additional ORB pipeline. |
| T5 | Implemented cached premultiplied layers, alignment, mask, UI and diagnostics. | Avoided unaligned subtraction and skin-only detection. Suppression is conservative and sometimes hides real highlights. |
| QA | Created independent image transcriptions and HTML evaluation reader, synthetic grids, video, robustness tests, confusion and performance reports. | No synthetic result is designated a camera measurement. Reserved fonts stayed outside the bank. |

Verification included the two official examples, both grids on all four print pages, 18 passing unit/integration tests, 41 robustness cases, 120-frame MJPEG benchmark, simulated control events, separate GUI playback including a mirrored run, a 190-frame turn and simulated occlusion and replacement. See docs/TESTING.md and results for actual observations including failures. The implementation and parameters were improved using supplied data. That corpus is a development benchmark.

Owner review remains necessary for camera access, ten real snapshots, live speed and occlusion, keyboard workflow, new puzzles, any local font redistribution rules, the final report and continuous recording. Team members must record their own contributions and be able to explain all submitted code. T6, B1 and B2 were deferred by request.

## Second phase, December 2026 (Claude Code)

| Task | Assistance and decisions kept | Rejected, revised or deferred |
|---|---|---|
| Baseline | Local Git repository without private captures. Evaluation labels read from the original archives. | Did not restore or edit the owner's word lists. |
| Telemetry | A failed write of live evidence is reported once and never ends the session. | |
| Tracking | Coarse whole-page search before LK, letter-identity check, puzzle memory, ORB recovery, synthetic movement benchmark. | The first coarse search was worse than the original under zoom and rotation on genuine pixels (256 against 459 of 765). Found through the detection counter, fixed with a band-pass filter and alternatives. Plain RANSAC for ORB was replaced after timing. |
| Detection | Convex hull and a lower size-variation limit. | A limit of .010 accepted a page of dots. |
| Evidence | Before and after figures from the same cached frames. | Physical validation is pending and is not claimed. |
| Stabilization | Separate questions for identity, objects and view quality. Evidence over several frames. Rescue at coarse-search positions. Reference upgrade at corners fitted to the printed frame, with one re-check of the letters. Bounded loss records. Replay of a logged camera path. | A first identity check with a shift per cell made wrong pages look right (4 of 60 blurred). One common page shift was kept. Holding an unclear frame drew a misplaced overlay on a smeared page that was leaving, so holding is now limited to small steps. The blur chosen for the reference wrongly showed a sharp new page as blurred, so sharpness is measured on the view itself. |

Lucas–Kanade does not appear in the supplied lab notebooks. The owner must be able to explain it separately.
