# Analytics_Cup_2_0

## Results so far

- Level of evidence of the four body factors: `notebooks/09_consolidation_pistes.ipynb`, section 11; new angles in `notebooks/10_new_angles.ipynb`.
- Every pose signal against every outcome (35 signals x 3 outcomes, one Benjamini-Hochberg family): [appendix M4e](docs/annexe_m4e.md).
- The analysis code: `src/analytics_cup/analysis.py`.

Reproduce from the repository root:

```sh
uv sync --frozen
uv run --frozen python scripts/download_data.py --no-tracking
uv run --frozen python scripts/run_extraction.py
uv run --frozen python scripts/m4e_signal_table.py
```

Data and extraction stay in folders ignored by Git.

## Interactive viewer

A browser viewer to look at any player possession of the two body pose matches (1,832 in all). Every skeleton is a real possession, nothing is simulated. Filter by match, team, pressure, outcome, how the possession starts and ends, and sort by a body measure (trunk lean, hips to goal, arm span, scans). Each possession plays in 3D on the pitch, with the measures on the ball carrier frame by frame and a note on data quality (ball detection, distance of the ball to the feet).

After the download and the extraction above:

```sh
uv run --frozen python scripts/build_viewer.py --serve
```

It exports one clip per possession to `data/derived/viewer/` (a few minutes per match to read the pose files) and opens the viewer on http://localhost:8000. It holds SkillCorner data, so it is built locally and never committed. To rebuild without exporting the clips again: `--skip-clips`; to open it without rebuilding: `--skip-build --serve`.
