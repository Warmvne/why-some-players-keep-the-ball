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

The CIES used SkillCorner data from 7,050 matches. Team exposure to intense pressure and position explained about **38% of variation in retention between players** (R² = 0.379). The gap between observed and expected retention can flag players for recruitment. Technique, spatial orientation and perception are possible contributors that the model leaves unmeasured. [CIES Monthly Report 93](https://football-observatory.com/MonthlyReport93)

<!-- M0. 7,050 matches, SkillCorner pressure data: team exposure and position explain 38% of the differences in
     retention under high pressure between players (R² = 0.379). The rest: technique, orientation, perception,
     which position data cannot measure. Do not compare our percentages with the 38%. -->

### Question and exploratory framing [Amine] [Marwane]

When players receive under pressure, what does their posture tell us about the next action? Tracking gives us their positions. Body Pose lets us estimate trunk lean, hip orientation, arm span and head turns. Our starting hypothesis was that scanning before reception helps players keep the ball. We explored 35 signals on two A-League matches. The final catalogue reports 105 tests across retention, forward passes and value created. Our unit is the possession, and our reference is a context model for those same possessions.

<!-- D. At equal context, what does the carrier's body do when the ball is kept under pressure, and which of
     the three CIES talents can body pose measure? 2 matches; starting hypothesis (scans) reported. -->

## Methods

<!-- ~300 words. Video: how we approached it. -->

### Speaking the CIES language: label, high pressure, context model [Marwane]

The CIES counts a pressure episode as retained when the player keeps control or a teammate receives a pass. Our possession-level proxy counts a completed pass, continued team possession, a shot or a foul won. We exclude unknown endings and missing initial pressure. High pressure combines SkillCorner’s high and very high categories. Forward direction includes classifiable attempts, including failed passes.

We fit a context model on 18 matches without pose, using pressure, position, zone, start type, reception difficulty, available space, time to impact, passing options and opponents ahead. We use its predicted log-odds as a fixed offset for the 1,832 possessions in the two pose matches.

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

We estimate associations with interpretable regressions, team effects and 95% intervals clustered by player. We check the direction of effects in each match, within players, and when leaving out each team. Permutations provide a further sensitivity check. We apply Benjamini–Hochberg correction across the 105 tests in the final catalogue. Viewer replays let us check how well the estimated movements can be seen. With two pose matches, we treat the patterns as exploratory.

<!-- M4a, M4b (Amine), R2, R4 (Marwane). CI, same sign in both matches, same player, one team out,
     permutation, multiple testing (M4e, Marwane), check by eye in the viewer; why no machine learning. -->

## Results

<!-- ~250 words. Video: how we solved it (the factors in the viewer, Table 1). -->

### Table 1: four body pose factors by CIES talent [Marwane]

<!-- TABLE1:start -->

![Table 1. Four Body Pose factors by CIES talent](figures/table1.png)

<!-- TABLE1:end -->

The within-player estimate uses conditional logistic regression; the team range comes from four refits, each omitting one team. Forward passes include classifiable attempts, completed or not.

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

A coach can replay the moment of reception and build drills around body position under pressure and options for playing forward. A recruiter can use body measures to review how a player handles particular situations alongside their performance relative to context.

<!-- D, R7. Coach: trunk engaged, arms close, hips open to move forward. Recruiter: read the CIES residual
     with a body profile. -->

### Limits and next steps [Amine] [Marwane]

The two pose matches cover four teams. Wrist estimates, camera coverage and the timing of the first touch affect what we can measure. More matches and video-checked contacts would help establish whether the trunk and scan patterns repeat. The MIT-licensed Python package, notebook and 3D viewer make these checks reusable on compatible SkillCorner data.

<!-- 2 matches, exploratory, measurement (wrists, contact time); to confirm on more matches: scans and trunk. -->

### Open-source potential [Amine]

The `analytics_cup` package (MIT) turns any SkillCorner body pose file into football signals, judges them against a
CIES-style context model and replays every possession in a 3D viewer. Tested on SkillCorner's official sample, it
rebuilds every number in four commands, so each new body pose release can confirm or reject our leads.

## How to run

<!-- ~80 words, numbered steps; total time to note after the clean-environment test (L8). -->

[Amine] [Marwane]

The repository: `src/analytics_cup/` is the package, `scripts/` the commands, `submission.ipynb` the end-to-end
notebook, `notebooks/` the exploration behind it (00 to 10, appendix), `tests/` the unit tests.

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

- Poli, Ravenel and Besson (2024). [Playing under high pressure and ball retention, CIES MR 93](https://football-observatory.com/MonthlyReport93).
- SkillCorner. [Football Open Data](https://github.com/SkillCorner/opendata) and [A-League Body Pose data](https://huggingface.co/datasets/SkillCorner/opendata-bodypose).

<!-- ~60 words. [Amine] [Marwane]. CIES MR 93; Aksum et al. 2021; Arbués-Sangüesa et al. 2020; US Soccer
     Federation (visual exploration); Analytics Cup projects cited (Pahuja, Inghilterra, DaniLopez23);
     skillcorner_pose_viz (MattLowrieDS); SkillCorner open data and body pose. -->
