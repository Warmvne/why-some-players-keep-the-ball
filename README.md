# Beyond the 38%

### What body pose reveals under pressure, measured on SkillCorner's open body pose data

*Amine Bousmah & Marwane Boubekeur · Analytics Cup 2.0 (SkillCorner × PySport) · Football · Europe.*

▶ **Video (2:58):** [YouTube](VIDEO_LINK)

**In short (A-League 2024/25, 2 matches, 1,832 possessions):**

1. **Leaning the trunk in goes with more balls kept under high pressure:** 77% against 61% for the most upright
   third, at the same expected 70%.
2. **Hips open to goal go with more forward passes** (+5.4 points), the result that holds best on the other match.
3. **Scans, our starting hypothesis, stay uncertain.** Every result is exploratory.

---

## Introduction

### CIES Monthly Report 93: context explains 38%

The CIES used SkillCorner data from 7,050 matches. Team exposure to intense pressure and position explained about **38% of variation in retention between players** (R² = 0.379). The gap between observed and expected retention can flag players for recruitment. Technique, spatial orientation and perception are possible contributors that the model leaves unmeasured. [CIES Monthly Report 93](https://football-observatory.com/MonthlyReport93)

### Question and exploratory framing

When a player receives under pressure, what does the body add to the context? Tracking gives positions; body pose adds trunk lean, hip orientation, arm span and head turns, the technique, orientation and perception the CIES could not measure. Our starting hypothesis was that scanning before the reception helps keep the ball. On two A-League matches, we explored 35 signals in about 250 tests, then fixed 30 tests before running them.

## Methods

### Speaking the CIES language: label, high pressure, context model

The CIES counts a pressure episode as retained when the player keeps control or a teammate receives a pass. Our possession-level proxy counts a completed pass, continued team possession, a shot or a foul won. We exclude unknown endings and missing initial pressure. High pressure combines SkillCorner’s high and very high categories. Forward direction includes classifiable attempts, including failed passes.

We fit a context model on 18 matches without pose, using pressure, position, zone, start type, reception difficulty, available space, time to impact, passing options and opponents ahead. We use its predicted log-odds as a fixed offset for the 1,832 possessions in the two pose matches.

### Body pose signals and quality control

SkillCorner body pose gives 29 joints in 3D, 25 times per second. Joined to the dynamic events, it yields 1,832
possessions with the carrier's skeleton, oriented so that the team always attacks the same way; a joint is used only
when SkillCorner's error estimate is at most 15 cm. We built 35 signals, sorted by the CIES talent they could measure:
technique (trunk lean, arm span, shielding), orientation (hips to the goal) and perception (scans: head turns in the
3 s before the ball arrives), read at the possession start, about 0.2 s before contact. Every lead was checked by eye
in a 3D viewer.

### Guardrails for two matches

We estimate associations with interpretable logistic regressions, team effects and 95% intervals clustered by player. Each lead must keep its direction in each match, within players and when each team is left out; permutations and a Benjamini–Hochberg correction over the 105 tests of the final catalogue (35 signals × 3 outcomes) follow. With two pose matches, the patterns stay exploratory.

## Results

### Table 1: four body pose factors by CIES talent

<!-- TABLE1:start -->

![Table 1. Four Body Pose factors by CIES talent](figures/table1.png)

<!-- TABLE1:end -->

**Trunk lean under high pressure is the strongest lead** (+6.8 points of balls kept per SD, same sign in both matches). Hips open to goal go with more forward passes (+5.4 points), wide arms with fewer balls kept (−2.5), an estimate that weakens with better wrist measurement. Scans, our starting hypothesis, stay uncertain (OR 1.21, 95% CI 0.89–1.64).

The receiving-foot result was sensitive to the estimated point of contact and is reported in the [consolidation notebook](notebooks/09_stress_testing_leads.ipynb).

### Figure 1: same expected retention, different bodies

![Figure 1](figures/figure1.png)

**Figure 1.** Under high pressure, the context expects about 70% of balls kept in every third of trunk lean; the
upright third keeps 61%, the engaged third 77%.

### What body pose adds to the context

**Body pose explains how the ball goes forward more than whether it is kept.** The four factors raise the pseudo R²
of the context model from 0.120 to 0.134 for retention and from 0.031 to 0.043 for forward passes. Tested on the other
match, they improve the forward pass (AUC 0.611 to 0.641), not retention. These pseudo R² are per possession: they are not on the same scale as the CIES 38%, measured between players.

## Conclusion

### For the coach and the recruiter

A coach can replay receptions under pressure with the player, looking at trunk lean and hip opening, and turn them into training situations. A recruiter can read a player's retention against the context, as the CIES does, next to a body profile measured in the same situations.

### Limits and next steps

The two pose matches cover four teams. Wrist estimates, camera coverage and the timing of the first touch affect what we can measure. More matches and video-checked contacts would show whether the trunk and scan patterns repeat.

### Open-source potential

The `analytics_cup` package (MIT) turns any SkillCorner body pose file into football signals, judges them against a
CIES-style context model and replays every possession in a 3D viewer. It rebuilds every number in four commands, so each new body pose release can confirm or reject our leads.

## How to run

`src/analytics_cup/` holds the package, `scripts/` the commands, `notebooks/` the exploration (00 to 10), `tests/`
the unit tests.

Needs Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --frozen
uv run --frozen python scripts/download_data.py --no-tracking  # open data + body pose, ~6.6 GB, ~3 min
uv run --frozen python scripts/run_extraction.py               # pose signals per possession, ~3 min
uv run --frozen python scripts/make_table1.py --check          # checks Table 1 above
uv run --frozen python scripts/build_viewer.py --serve         # 3D viewer, ~6 min, http://localhost:8000
uv run --frozen pytest                                         # 12 tests
```

Then run `submission.ipynb` (every number, Table 1 and Figure 1, under 1 min). Checked on a fresh clone (Windows 11).

**Go further:** [data and join](notebooks/00_bodypose_and_join.ipynb) ·
[pose exploration](notebooks/08_exploration_pose.ipynb) · [stress tests](notebooks/09_stress_testing_leads.ipynb) ·
[quality control](notebooks/quality_control.ipynb) · [all 105 tests](docs/appendix_all_signals.md).

## References

- Poli, Ravenel and Besson (2024). [Playing under high pressure and ball retention, CIES MR 93](https://football-observatory.com/MonthlyReport93).
- SkillCorner. [Football Open Data](https://github.com/SkillCorner/opendata) and [A-League Body Pose data](https://huggingface.co/datasets/SkillCorner/opendata-bodypose).

---

[MIT licence](LICENSE.md). Data: SkillCorner open data and body pose (A-League 2024/25). Libraries: numpy, pandas,
pyarrow, scipy, scikit-learn, statsmodels, matplotlib.
