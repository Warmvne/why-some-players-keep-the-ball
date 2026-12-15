"""Table 1: the four Body Pose factors by CIES talent, from the same analysis as Figure 1.

    uv run python scripts/make_table1.py            print the Markdown table
    uv run python scripts/make_table1.py --write    redraw Table 1 and put it in README.md
    uv run python scripts/make_table1.py --check    check README.md and figures/table1.md match the analysis
    uv run python scripts/make_table1.py --figure   graphical version: figures/table1.png and .svg

--write redraws the figure and puts it between the README markers; --check also checks figures/table1.md, the
Markdown version of the same rows. The README shows the graphical version (2 figures or tables in all): each
factor's odds ratio with its 95% CI, the robustness checks as markers on the same scale, the effect in points and
the evidence level.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from analytics_cup import analysis as an

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
FIGURES = ROOT / "figures"
START = "<!-- TABLE1:start -->"
END = "<!-- TABLE1:end -->"
README_BLOCK = "![Table 1. Four Body Pose factors by CIES talent](figures/table1.png)"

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


def table_rows(pose) -> list[dict]:
    """One dict per factor, every value oriented in the direction named by the factor."""
    summary = an.factor_table(pose)
    matches = sorted(pose.match_id.unique())
    rows = []
    for name, (signal, outcome, population) in an.FACTORS.items():
        talent, factor, sample, label, direction, evidence = ROWS[signal]
        result = summary.loc[name]
        data = an.population(pose, population)

        def oriented(value: float) -> float:
            return value if direction == 1 else 1 / value

        rows.append({
            "talent": talent, "factor": factor, "sample": sample, "label": label, "evidence": evidence,
            "n": int(result["n"]), "OR": oriented(result["OR"]),
            "ci": sorted(oriented(result[key]) for key in ("CI low", "CI high")),
            "points": direction * result["points per SD"],
            "matches": [oriented(an.factor_effect(data[data.match_id == m], signal, outcome)["OR"]) for m in matches],
            "within": oriented(result["same player OR"]),
            "teams": sorted(oriented(result[key]) for key in ("one team out, min OR", "one team out, max OR")),
        })
    return rows


def render_table(pose, rows: list[dict] | None = None) -> str:
    rows = rows or table_rows(pose)
    lines = [
        "| CIES talent | Body Pose factor | Population and outcome | Effect per SD (95% CI) | Robustness (OR) | Evidence |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        match_text = " / ".join(f"{value:.2f}" for value in r["matches"])
        effect = f'{r["points"]:+.1f} pp. OR {r["OR"]:.2f} ({r["ci"][0]:.2f} to {r["ci"][1]:.2f})'
        robustness = (
            f'Matches {match_text}. Within player {r["within"]:.2f}. '
            f'Without one team {r["teams"][0]:.2f} to {r["teams"][1]:.2f}.'
        )
        lines.append(
            f'| {r["talent"]} | {r["factor"]} | {r["sample"]}, n = {r["n"]:,}. {r["label"]} | '
            f'{effect} | {robustness} | {r["evidence"]} |'
        )
    return "\n".join(lines)


def render_figure(rows: list[dict], out: Path = FIGURES) -> list[Path]:
    """Graphical Table 1: a forest plot on a log odds-ratio scale, with the table's text around it."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.lines import Line2D

    INK, INK2, GRID, BLUE = "#0b0b0b", "#52514e", "#e6e5e1", "#257de0"
    MUTED = "#8a8984"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "svg.hashsalt": "analytics-cup"})  # fixed SVG ids
    n = len(rows)
    fig = plt.figure(figsize=(12.5, 1.2 * n + 1.9), facecolor="white")
    # three zones: text | forest | effect and evidence
    ax_t = fig.add_axes([0.0, 0.1, 0.3, 0.66]); ax_f = fig.add_axes([0.31, 0.1, 0.36, 0.66])
    ax_e = fig.add_axes([0.69, 0.1, 0.31, 0.66])
    for ax in (ax_t, ax_f, ax_e):
        ax.set_ylim(n - 0.5, -0.5)
    for ax in (ax_t, ax_e):
        ax.set_xlim(0, 1); ax.axis("off")

    lo, hi = 0.5, 2.0
    ax_f.set_xscale("log"); ax_f.set_xlim(lo, hi)
    ticks = [0.5, 0.67, 1, 1.5, 2]
    ax_f.set_xticks(ticks, [f"{t:g}" for t in ticks]); ax_f.minorticks_off()
    ax_f.set_yticks([])
    for s in ("top", "right", "left"):
        ax_f.spines[s].set_visible(False)
    ax_f.spines["bottom"].set_color(GRID)
    ax_f.tick_params(colors=INK2, length=0, labelsize=8)
    ax_f.axvline(1, color=INK2, lw=0.8, zorder=1)
    for t in ticks:
        if t != 1:
            ax_f.axvline(t, color=GRID, lw=0.6, zorder=0)
    ax_f.set_xlabel("Odds ratio per SD, at equal context (log scale)", color=INK2, fontsize=8)
    ax_f.text(0.52, 1.01, "outcome more likely  →", ha="left", va="bottom", color=INK2, fontsize=7.5, transform=ax_f.transAxes)
    ax_f.text(0.48, 1.01, "←  less likely", ha="right", va="bottom", color=INK2, fontsize=7.5, transform=ax_f.transAxes)

    for i, r in enumerate(rows):
        if i:
            for ax in (ax_t, ax_f, ax_e):
                ax.axhline(i - 0.5, color=GRID, lw=0.6, xmin=0, xmax=1)
        ax_t.text(0.02, i - 0.28, r["talent"].upper(), color=INK2, fontsize=7.5, va="center", weight="bold")
        ax_t.text(0.02, i + 0.02, r["factor"], color=INK, fontsize=9.5, va="center", weight="bold")
        ax_t.text(0.02, i + 0.3, f'{r["sample"]}, n = {r["n"]:,}  ·  {r["label"].lower()}', color=INK2, fontsize=7.5, va="center")
        # robustness, behind the estimate: one-team-out range, the two matches, the same player
        ax_f.plot(r["teams"], [i + 0.22] * 2, color=MUTED, lw=4, alpha=0.35, solid_capstyle="round", zorder=2)
        ax_f.plot(r["matches"][0], i + 0.22, "o", ms=6, mfc="white", mec=INK2, mew=1.2, zorder=3)
        ax_f.plot(r["matches"][1], i + 0.22, "s", ms=5.5, mfc="white", mec=INK2, mew=1.2, zorder=3)
        ax_f.plot(r["within"], i + 0.22, "D", ms=5, mfc=MUTED, mec="white", mew=1, zorder=3)
        # estimate and 95% CI
        ax_f.plot(r["ci"], [i - 0.08] * 2, color=BLUE, lw=2, solid_capstyle="round", zorder=4)
        ax_f.plot(r["OR"], i - 0.08, "o", ms=9, color=BLUE, mec="white", mew=2, zorder=5)
        ax_f.text(r["OR"], i - 0.3, f'{r["OR"]:.2f}', ha="center", va="center", fontsize=8, color=INK)
        # effect in points and evidence
        ax_e.text(0.02, i - 0.12, f'{r["points"]:+.1f} pts'.replace("-", "−"), color=INK, fontsize=13, weight="bold", va="center")
        ax_e.text(0.02, i + 0.2, "per SD, at the mean", color=INK2, fontsize=7, va="center")
        level, _, rest = r["evidence"].partition(". ")
        ax_e.text(0.34, i - 0.26, level, color=INK, fontsize=8.5, weight="bold", va="center")
        ax_e.text(0.34, i + 0.1, _wrap(rest, 42), color=INK2, fontsize=7, va="center", linespacing=1.2)

    fig.text(0.01, 0.94, "Table 1. Four Body Pose factors by CIES talent", fontsize=12, weight="bold", color=INK)
    fig.text(0.01, 0.895, "Two A-League Body Pose matches, relative to a context model trained on 18 matches without pose. "
             "Each effect reads in the direction named by the factor.", fontsize=8, color=INK2)
    handles = [Line2D([], [], color=BLUE, lw=2, marker="o", ms=7, mec="white", label="Estimate, 95% CI"),
               Line2D([], [], ls="", marker="o", mfc="white", mec=INK2, label="Brisbane–Perth"),
               Line2D([], [], ls="", marker="s", mfc="white", mec=INK2, label="Sydney–Adelaide"),
               Line2D([], [], ls="", marker="D", mfc=MUTED, mec="white", label="Within player"),
               Line2D([], [], color=MUTED, lw=4, alpha=0.35, label="Without one team (range)")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.005, 0.87), ncol=5, frameon=False, fontsize=7.5,
               handlelength=1.6, columnspacing=1.4)
    fig.text(0.01, 0.015, "SD: one standard deviation of the factor. Points: change in the outcome rate between −0.5 and "
             "+0.5 SD, at the mean. Errors clustered by player.", ha="left", fontsize=7, color=INK2)
    out.mkdir(exist_ok=True)
    paths = [out / "table1.png", out / "table1.svg"]
    fig.savefig(paths[0], dpi=200); fig.savefig(paths[1], metadata={"Date": None})  # no date: same SVG on every run
    plt.close(fig)
    return paths


def _wrap(text: str, width: int) -> str:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur); cur = w
        else:
            cur = f"{cur} {w}".strip()
    return "\n".join(lines + [cur])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="Redraw Table 1 and put it in README.md.")
    mode.add_argument("--check", action="store_true", help="Check README.md and figures/table1.md match the analysis.")
    mode.add_argument("--figure", action="store_true", help="Write the graphical Table 1 to figures/.")
    args = parser.parse_args()
    pose = an.load_pose_sample()
    rows = table_rows(pose)
    table = render_table(pose, rows)
    FIGURES.mkdir(exist_ok=True)
    md = FIGURES / "table1.md"
    stale = not md.exists() or md.read_text(encoding="utf-8") != table + "\n"
    if not args.check:
        md.write_text(table + "\n", encoding="utf-8")
    if args.figure or args.write:
        for path in render_figure(rows):
            print("Written:", path.relative_to(ROOT))
        if args.figure:
            return
    if not (args.write or args.check):
        print(table)
        return

    original = README.read_text(encoding="utf-8")
    if original.count(START) != 1 or original.count(END) != 1 or original.index(END) < original.index(START):
        parser.error("README.md must contain exactly one ordered pair of Table 1 markers.")
    before, _, rest = original.partition(START)
    _, _, after = rest.partition(END)
    updated = f"{before}{START}\n\n{README_BLOCK}\n\n{END}{after}"
    if args.check:
        if stale or original != updated:
            parser.error("Table 1 is stale. Run scripts/make_table1.py --write.")
        print("README Table 1 is up to date.")
    else:
        README.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
