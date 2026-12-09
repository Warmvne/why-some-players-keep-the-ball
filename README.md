# Beyond the 38%: What Body Pose Reveals Under Pressure

*Analytics Cup 2.0 (SkillCorner × PySport), Research track. Amine and Marwane.*

<!-- FIRST DRAFT, structure only. Plan of the subject sheet (section 5): six sections, 1,000 words at most,
     2 figures or tables in all (Table 1 and Figure 1). Updated rules: written in our own words and aligned with
     the 3-minute video, which follows the same order (what we did, why, how, implications and open-source
     potential); reproduction in a clean environment documented. Each part carries, in brackets, who did the
     work behind it (Responsable field of the Notion tasks) and writes it. Word budgets in comments. -->

> 3-minute video: *YouTube link to come* [Marwane]

## Introduction

<!-- ~150 words. Video: what we did, why. The CIES opens the introduction; exploratory framing stated. -->

### CIES Monthly Report 93: context explains 38% [Marwane]

<!-- M0. 7,050 matches, SkillCorner pressure data: team exposure and position explain 38% of the differences in
     retention under high pressure between players (R² = 0.379). The rest: technique, orientation, perception,
     which position data cannot measure. Do not compare our percentages with the 38%. -->

### Question and exploratory framing [Amine] [Marwane]

<!-- D. At equal context, what does the carrier's body do when the ball is kept under pressure, and which of
     the three CIES talents can body pose measure? 2 matches; starting hypothesis (scans) reported. -->

## Methods

<!-- ~300 words. Video: how we approached it. -->

### Speaking the CIES language: label, high pressure, context model [Marwane]

<!-- M1. Same definitions reproduced on the A-League; context model fitted on the 18 matches without pose,
     used as an offset (the possession-level CIES residual). -->

### Body pose signals and quality control [Amine]

SkillCorner body pose gives 29 joints in 3D, 25 times per second. Joined to the dynamic events, it yields 1,832
possessions with the carrier's skeleton, oriented so that the team always attacks the same way; a joint is used only
when SkillCorner's error estimate is at most 15 cm. We built 35 signals, sorted by the CIES talent they could measure:
technique (trunk lean, arm span, shielding), orientation (hips to the goal) and perception (scans: head turns in the
3 s before the ball arrives), read at the possession start, about 0.2 s before contact. Every lead was checked by eye
in a 3D viewer.

### Guardrails for two matches [Amine] [Marwane]

<!-- M4a, M4b (Amine), R2, R4 (Marwane). CI, same sign in both matches, same player, one team out,
     permutation, multiple testing (M4e, Marwane), check by eye in the viewer; why no machine learning. -->

## Results

<!-- ~250 words. Video: how we solved it (the factors in the viewer, Table 1). -->

### Table 1: four body pose factors by CIES talent [Marwane]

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

The receiving-foot result was sensitive to the estimated point of contact and is reported in the [consolidation notebook](notebooks/09_stress_testing_leads.ipynb). The complete 105-test catalogue with multiple-testing corrections is in the [signal appendix](docs/appendix_all_signals.md).

### Figure 1: same expected retention, different bodies [Amine]

![Figure 1](figures/figure1.png)

**Figure 1. Same expected retention, different bodies.** Under high pressure, the context expects about 70% of balls
kept for every third of trunk lean; the upright third keeps 61%, the engaged third 77%. The +8 points compare
thirds, Table 1's +6.8 one standard deviation.

### What body pose adds to the context [Amine]

The four factors raise the pseudo R² of the context model from 0.120 to 0.134 for retention and from 0.031 to 0.043
for forward passes. Tested on the other match, they improve the forward pass (AUC 0.611 to 0.641), not retention.
Body pose explains how the ball goes forward more than whether it is kept.

## Conclusion

<!-- ~120 words. Video: implications and open-source potential. -->

### For the coach and the recruiter [Amine] [Marwane]

<!-- D, R7. Coach: trunk engaged, arms close, hips open to move forward. Recruiter: read the CIES residual
     with a body profile. -->

### Limits and next steps [Amine] [Marwane]

<!-- 2 matches, exploratory, measurement (wrists, contact time); to confirm on more matches: scans and trunk. -->

### Open-source potential [Amine]

The `analytics_cup` package (MIT) turns any SkillCorner body pose file into football signals, judges them against a
CIES-style context model and replays every possession in a 3D viewer. Tested on SkillCorner's official sample, it
rebuilds every number in four commands, so each new body pose release can confirm or reject our leads.

## How to run

<!-- ~80 words, numbered steps; total time to note after the clean-environment test (L8). -->

[Amine] [Marwane]

1. `uv sync --frozen`
2. `uv run --frozen python scripts/download_data.py --no-tracking` (open data and body pose, about 6.6 GB, streamed)
3. `uv run --frozen python scripts/run_extraction.py` (pose signals per possession, in `data/derived/`)
4. Run `submission.ipynb` (every number, Table 1 and Figure 1); `uv run --frozen python scripts/make_table1.py --check` checks Table 1 above
5. Viewer: `uv run --frozen python scripts/build_viewer.py --serve`, then http://localhost:8000

Checked on a fresh clone (Windows 11, Python 3.12): download about 3 min on a fast connection, extraction about 3 min,
notebook under 1 min, viewer export about 6 min; `uv run --frozen pytest` passes (12 tests).

<!-- Viewer notes to fold into the text: it lists the 1,832 possessions of the two pose matches, filters by match,
     team, pressure, outcome, start and end, sorts by body measure and replays each possession in 3D. It exports
     one clip per possession to data/derived/viewer/ (a few minutes per match), never committed. --skip-clips
     rebuilds without exporting the clips again; --skip-build --serve opens it without rebuilding.
     Data and extraction stay in folders ignored by Git. -->

## References

<!-- ~60 words. [Amine] [Marwane]. CIES MR 93; Aksum et al. 2021; Arbués-Sangüesa et al. 2020; US Soccer
     Federation (visual exploration); Analytics Cup projects cited (Pahuja, Inghilterra, DaniLopez23);
     skillcorner_pose_viz (MattLowrieDS); SkillCorner open data and body pose. -->
