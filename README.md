# Analytics_Cup_2_0

## Results

**Table 1. Four Body Pose factors by CIES talent.** Associations on the two A-League Body Pose matches, relative to a context model trained on 18 matches without pose.

<!-- TABLE1:start -->

| CIES talent | Body Pose factor | Population and outcome | Effect per SD (95% CI) | Robustness (OR) | Evidence |
| --- | --- | --- | --- | --- | --- |
| Technique | Greater trunk lean at possession start | High pressure, n = 411. Retention | +6.8 pp. OR 1.39 (1.11 to 1.75) | Matches 1.27 / 1.52. Within player 1.37. Without one team 1.27 to 1.48. | Exploratory lead. The total-tilt result is weaker at estimated contact on pass receptions. |
| Orientation | Hips more open to the opponent goal | Classifiable attempted passes, n = 1,599. Forward pass | +5.4 pp. OR 1.33 (1.19 to 1.50) | Matches 1.26 / 1.40. Within player 1.37. Without one team 1.29 to 1.38. | Directional association. The estimate is smaller in the pre-pass pose subgroup and EPV is near zero. |
| Technique | Wider arm span at possession start | All pressures, n = 1,819. Retention | -2.5 pp. OR 0.80 (0.70 to 0.92) | Matches 0.77 / 0.84. Within player 0.82. Without one team 0.75 to 0.84. | Measurement-sensitive lead. The estimate weakens when wrist pose is better measured. |
| Perception | More scans in the preceding 3 s | Pass receptions under high pressure, n = 208. Retention | +3.5 pp. OR 1.21 (0.89 to 1.64) | Matches 1.54 / 1.07. Within player 1.45. Without one team 1.06 to 1.52. | Hypothesis. The interval includes no association and the result depends on the scan definition. |

<!-- TABLE1:end -->

SD is one standard deviation of the factor. The probability contrast in percentage points (pp) compares −0.5 and +0.5 SD. The 95% confidence intervals refer to odds ratios (ORs) and use errors clustered by player. The match estimates are ordered Brisbane–Perth, then Sydney–Adelaide. The within-player estimate uses conditional logistic regression, and the team range comes from four refits, each omitting one team. The project uses one CIES-style retention label. Forward-pass direction includes classifiable attempts whether completed or not.

The receiving-foot result was sensitive to the estimated point of contact and is reported in the [consolidation notebook](notebooks/09_consolidation_pistes.ipynb). The complete 105-test catalogue with multiple-testing corrections is in the [M4e appendix](docs/annexe_m4e.md).

Reproduce from the repository root:

```sh
uv sync --frozen
uv run --frozen python scripts/download_data.py --no-tracking
uv run --frozen python scripts/run_extraction.py
uv run --frozen python scripts/m4e_signal_table.py
uv run --frozen python scripts/make_table1.py --check
```

Data and extraction stay in folders ignored by Git.

## Interactive viewer

A browser viewer to look at any player possession of the two body pose matches (1,832 in all). Every skeleton is a real possession, nothing is simulated. Filter by match, team, pressure, outcome, how the possession starts and ends, and sort by a body measure (trunk lean, hips to goal, arm span, scans). Each possession plays in 3D on the pitch, with the measures on the ball carrier frame by frame and a note on data quality (ball detection, distance of the ball to the feet).

After the download and the extraction above:

```sh
uv run --frozen python scripts/build_viewer.py --serve
```

It exports one clip per possession to `data/derived/viewer/` (a few minutes per match to read the pose files) and opens the viewer on http://localhost:8000. It holds SkillCorner data, so it is built locally and never committed. To rebuild without exporting the clips again: `--skip-clips`; to open it without rebuilding: `--skip-build --serve`.
