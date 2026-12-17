# Pipeline and ownership

```text
VideoSource -> BGR frame ---------------------------------------> project -> dashboard
                 |                                                    ^
                 +-> gray -> scaled contours -> candidate patches     |
                                    |                                 |
                         lattice -> Grid(H, inverse)                   |
                                    |                                 |
                         full-resolution warp -> four rotations       |
                                    |                    |            |
                          connected glyphs -> scores -> search        |
                                                 |         |          |
                                         temporal vote -> layer ------+
                                                                     |
consecutive gray frames -> LK -> RANSAC -> current Grid -> aligned mask
```

| Package module | Responsibility |
|---|---|
| __main__, app, source | CLI, validation, unified iteration, UI events, resource release, reports and timing |
| geometry | Config, provisional and semantic corners, Grid, Cell and neighbor graph |
| preprocessing, detector | Noise reduction, thresholding, line removal, contours, lattice and projection evidence |
| reader | Glyph masks, normalization, cached vectors, structural features and candidate scores |
| words, solve | Eight-direction paths, alternative checks, orientation ranking, vote and Solution |
| memory | Solved puzzles kept apart from their pose, recovery by outline or ORB |
| tracker, occlusion | Coarse search, point histories, reference alignment, geometric checks, local suppression and identity |
| engine | Five states, stage timings, invalidation, cached solution and overlay |
| overlay, view | BGRA construction, projection, display and debug tiles |

## Coordinate contract

Arrays index [row, column]. OpenCV points use (x,y) with y downward. UI grid numbers start at one. Cells, JSON paths and corner indices start at zero. Detection coordinates return to full size with (p+0.5)/scale−0.5. Ordered corners run clockwise. Choosing a first corner by minimum x+y only seeds the warp.

Grid.H maps full camera pixels to the rectangle from (0,0) to (cols·cell−1, rows·cell−1). Grid.inverse maps back. A k-quarter-turn counterclockwise rotation of the pixels puts old corner k first, so Grid.rotated rolls corners by −k and exchanges dimensions on odd turns. The tracker restarts on these semantic corners. Cells keep both the canonical center and the latest camera center. For pitch 48 the center of row 1 column 2 is (120,72). Forward and inverse matrices are refreshed together. Mirroring occurs after blending.

## State and memory

```text
SEARCH -> LOCK -> READ -> TRACK
   ^        |       |        |
   +-- LOST <-------+--------+   invalid pose, timeout or changed content
   |
   +---------> TRACK             a remembered page returns, nothing is read again
```

1. SEARCH performs full detection. Each candidate has its own Grid. Pick by distance to center and the requested index. No lattice means no overlay.
2. LOCK seeds dispersed points. Two successive low-motion, sufficiently sharp updates permit reading. A 65-update initialization timeout triggers a retry.
3. READ scores four rotations once, searches each and chooses the word-supported orientation. It saves a small clear reference, restarts flow in the chosen coordinates and adds two more clear score arrays. The average winning fraction must reach 0.88 and mean winning score 0.78. Search runs again only if voting changes the matrix. Alternatives changing alone leave the initial word decisions cached.
4. TRACK reuses the recognized cells, matches and premultiplied layer. Pose follows each new frame and is registered to the stored page every frame. Identity and covered cells are checked every frame. A clearly better view of the same page replaces the stored one. Only the visible part of the cached layer is projected. Full recognition is dormant.
5. LOST clears the pose and the drawn overlay immediately. `Puzzle` keeps the solution, layer and reference of the current and two earlier pages. SEARCH first compares every outline with those references and then tries ORB. A grid being locked is compared with them again before anything is read. A match resumes TRACK. Another puzzle is read after one clear contradiction in the old position followed by two more in LOCK, or after eight sightings elsewhere. Only reset (R) and cycling (N) forget the solutions. A static image explicitly bypasses stability and voting. Directory images are independent.

Templates are loaded once from `assets/templates/fonts.npz`. The bank contains rendered masks and font metadata. No runtime import reaches `experiments`, `tests`, HTML, solution images or PDF. The CLI supplies the requested text list. `experiments/truth.py` is an evaluation boundary. All data paths in the example commands assume the project root.

## Workspace

```text
ar_wordsearch/   production Python
assets/          examples, word_lists/{course,challenge,full}, print, templates
experiments/     rendering, generation, evaluation, video, snapshot grading
tests/           unittest components and integration
results/         overlays, debug sheets, raw measurements, synthetic video
docs/            study, traceability, reproduction and submission notes
lectures/        original notebooks and lab data
references/      original PDFs, archives and HTML key
```

The application is single threaded at the Python level. OpenCV and NumPy can use native parallelism. Timing includes initial allocation in the frame that performs it. Debug rendering adds resizing, copies and annotation and is optional.