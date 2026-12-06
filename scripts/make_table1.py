"""Generate the README results table from the same analysis used by Figure 1."""

from __future__ import annotations

import argparse
from pathlib import Path

from analytics_cup import analysis as an

README = Path(__file__).resolve().parents[1] / "README.md"
START = "<!-- TABLE1:start -->"
END = "<!-- TABLE1:end -->"

# The direction is relative to the stored variable. A smaller hip angle means more opening.
ROWS = {
    "trunk_lean_t0": (
        "Technique", "Greater trunk lean at possession start", "High pressure", "Retention", 1,
        "Exploratory lead. The total-tilt result is weaker at estimated contact on pass receptions.",
    ),
    "orient_goal_t0": (
        "Orientation", "Hips more open to the opponent goal", "Classifiable attempted passes", "Forward pass", -1,
        "Directional association. The estimate is smaller in the pre-pass pose subgroup and EPV is near zero.",
    ),
    "arm_span_t0": (
        "Technique", "Wider arm span at possession start", "All pressures", "Retention", 1,
        "Measurement-sensitive lead. The estimate weakens when wrist pose is better measured.",
    ),
    "n_scans": (
        "Perception", "More scans in the preceding 3 s", "Pass receptions under high pressure", "Retention", 1,
        "Hypothesis. The interval includes no association and the result depends on the scan definition.",
    ),
}


def render_table(pose) -> str:
    summary = an.factor_table(pose)
    matches = sorted(pose.match_id.unique())
    lines = [
        "| CIES talent | Body Pose factor | Population and outcome | Effect per SD (95% CI) | Robustness (OR) | Evidence |",
        "| --- | --- | --- | --- | --- | --- |",
    ]

    for name, (signal, outcome, population) in an.FACTORS.items():
        talent, factor, sample, label, direction, evidence = ROWS[signal]
        result = summary.loc[name]
        data = an.population(pose, population)

        def oriented(value: float) -> float:
            return value if direction == 1 else 1 / value

        ci = sorted(oriented(result[key]) for key in ("CI low", "CI high"))
        team_range = sorted(oriented(result[key]) for key in ("one team out, min OR", "one team out, max OR"))
        by_match = [
            oriented(an.factor_effect(data[data.match_id == match], signal, outcome)["OR"])
            for match in matches
        ]
        match_text = " / ".join(f"{value:.2f}" for value in by_match)
        points = direction * result["points per SD"]
        effect = f'{points:+.1f} pp. OR {oriented(result["OR"]):.2f} ({ci[0]:.2f} to {ci[1]:.2f})'
        robustness = (
            f'Matches {match_text}. Within player {oriented(result["same player OR"]):.2f}. '
            f"Without one team {team_range[0]:.2f} to {team_range[1]:.2f}."
        )
        lines.append(
            f'| {talent} | {factor} | {sample}, n = {int(result["n"]):,}. {label} | '
            f"{effect} | {robustness} | {evidence} |"
        )

    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="Update the generated table in README.md.")
    mode.add_argument("--check", action="store_true", help="Check the README table matches the analysis.")
    args = parser.parse_args()
    table = render_table(an.load_pose_sample())
    if not (args.write or args.check):
        print(table)
        return

    original = README.read_text(encoding="utf-8")
    if original.count(START) != 1 or original.count(END) != 1 or original.index(END) < original.index(START):
        parser.error("README.md must contain exactly one ordered pair of Table 1 markers.")
    before, _, rest = original.partition(START)
    _, _, after = rest.partition(END)
    updated = f"{before}{START}\n\n{table}\n\n{END}{after}"
    if args.check:
        if original != updated:
            parser.error("Table 1 is stale. Run scripts/make_table1.py --write.")
        print("README Table 1 is up to date.")
    else:
        README.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
