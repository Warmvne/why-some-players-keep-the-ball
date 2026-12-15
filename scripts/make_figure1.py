"""Figure 1 of the README: under high pressure, the context expects the same retention, the body makes the difference.

    uv run python scripts/make_figure1.py      (after run_extraction.py and make_profiles.py)

In the language of CIES Monthly Report 93: balls kept vs what a context model expects (the residual), here for each
third of trunk lean at the possession start. Main panel: high pressure, with the mean posture of each group drawn
under its bar. Inset: the same at other pressures. Static, readable in black and white.
Writes figures/figure1.png and figures/figure1.svg (aggregated results only, no raw data).
"""
from __future__ import annotations

import argparse
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["svg.hashsalt"] = "analytics-cup"  # fixed ids: same SVG on every run
import numpy as np
import pandas as pd

from analytics_cup import analysis as an

DARK, MID, LIGHT, PALE, INK2 = "#1f2a44", "#9a9ea8", "#c9ccd2", "#e6e8ec", "#555a63"
BONES = [("neck", "nose"), ("neck", "lShoulder"), ("neck", "rShoulder"), ("lShoulder", "lElbow"), ("lElbow", "lWrist"),
         ("rShoulder", "rElbow"), ("rElbow", "rWrist"), ("neck", "midHip"), ("midHip", "lHip"), ("midHip", "rHip"),
         ("lShoulder", "lHip"), ("rShoulder", "rHip"), ("lHip", "lKnee"), ("lKnee", "lAnkle"), ("rHip", "rKnee"),
         ("rKnee", "rAnkle"), ("lAnkle", "lBigToe"), ("rAnkle", "rBigToe")]
THIRDS = ["Upright", "Middle", "Engaged"]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#9a9ea6", "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2})


def thirds_table(d: pd.DataFrame, seed: int = 0) -> pd.DataFrame:
    """Observed and expected retention by third of trunk lean, with a bootstrap 95% interval of the gap."""
    q = d.trunk_lean_t0.quantile([1 / 3, 2 / 3]).values
    d = d.assign(third=pd.cut(d.trunk_lean_t0, [-np.inf, q[0], q[1], np.inf], labels=THIRDS))
    rng, rows = np.random.default_rng(seed), []
    for t, g in d.groupby("third", observed=True):
        r = (g.retained - g.exp).values
        boot = [rng.choice(r, len(r)).mean() for _ in range(4000)]
        rows.append({"third": t, "n": len(g), "lean": g.trunk_lean_t0.mean(), "observed": g.retained.mean(), "expected": g.exp.mean(),
                     "gap": r.mean(), "gap_lo": np.percentile(boot, 2.5), "gap_hi": np.percentile(boot, 97.5)})
    return pd.DataFrame(rows)


def pts_text(gap):
    p = round(gap * 100)
    return "±0 pts" if p == 0 else f"{'+' if p > 0 else '−'}{abs(p)} pt{'s' if abs(p) > 1 else ''}"


def bars(ax, tab, big):
    x = np.arange(3)
    ax.bar(x, tab.expected * 100, width=0.6, color=PALE, edgecolor=LIGHT, lw=1, zorder=1)
    for k, r in tab.iterrows():
        sig = r.gap_lo > 0 or r.gap_hi < 0
        lo, hi = (r.expected + r.gap_lo) * 100, (r.expected + r.gap_hi) * 100
        ax.plot([k, k], [lo, hi], color=DARK if sig else MID, lw=2.6 if big else 2, solid_capstyle="round", zorder=2)
        ax.plot(k, r.observed * 100, "o", ms=13 if big else 8, color=DARK if sig else "white", mec=DARK if sig else MID,
                mew=2.4, zorder=3)
        ax.text(k, max(hi, r.expected * 100) + (2.5 if big else 2), pts_text(r.gap), ha="center", va="bottom",
                fontsize=(15 if sig else 11) if big else 9, fontweight="bold" if sig else "normal", color=DARK if sig else INK2)
        if big:
            ax.text(k + 0.33, r.expected * 100, f"expected\n{r.expected * 100:.0f}%", va="center", fontsize=8, color=INK2)
            ax.text(k - 0.12, r.observed * 100, f"{r.observed * 100:.0f}%", ha="right", va="center", fontsize=10,
                    color=DARK if sig else INK2, fontweight="bold" if sig else "normal")
    ax.set_xlim(-0.55, 2.6)


def skeleton(sx, f, idx, col, face):
    """Side-view mean skeleton (body frame: x forward, z up) in its own equal-aspect axes."""
    for u, v in BONES:
        A, B = f[idx[u]], f[idx[v]]
        if np.isfinite([*A, *B]).all():
            sx.plot([A[0], B[0]], [A[2], B[2]], color=col, lw=3.2, solid_capstyle="round")
    n = f[idx["nose"]]
    sx.plot(n[0], n[2], "o", ms=9, color=col, mfc=face, mew=2.2)
    mh = f[idx["midHip"]]
    sx.plot([mh[0], mh[0]], [mh[2], mh[2] + 0.8], color=INK2, lw=0.8, ls=":")
    sx.axhline(0, color=LIGHT, lw=1)
    sx.set_xlim(-0.7, 0.7); sx.set_ylim(-0.05, 1.95); sx.set_aspect("equal"); sx.axis("off")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profiles", default="data/derived/viewer/data/profiles.json"); ap.add_argument("--out", default="figures")
    a = ap.parse_args()
    pose = an.load_pose_sample(); d = pose[pose.trunk_lean_t0.notna()]
    hp, other = thirds_table(d[d.hp]), thirds_table(d[~d.hp])

    fig = plt.figure(figsize=(12, 7.6))
    AX = [0.07, 0.36, 0.6, 0.44]
    ax = fig.add_axes(AX)
    ins = fig.add_axes([0.77, 0.46, 0.21, 0.28])
    bars(ax, hp, True)
    ax.set_ylim(50, 92); ax.set_yticks([50, 60, 70, 80, 90]); ax.set_ylabel("Balls kept under high pressure (%)")
    ax.set_xticks(range(3), [f"{t} trunk\n{l:.0f}° lean" for t, l in zip(THIRDS, hp.lean)], fontsize=10.5)
    ax.tick_params(axis="x", length=0, pad=8)

    prof = json.load(open(a.profiles, encoding="utf-8"))
    idx = {n: k for k, n in enumerate(prof["joints"])}; k0 = prof["t"].index(0.0)
    md = next(m for m in prof["modes"] if m["key"] == "trunk")
    for gi, (xpos, col, face) in enumerate([(0, MID, "white"), (2, DARK, DARK)]):
        f = np.array(md["groups"][gi]["frames"][k0], dtype=float).reshape(-1, 3)
        xf = AX[0] + AX[2] * (xpos + 0.55) / 3.15                  # data x -> figure fraction (xlim -0.55..2.6)
        skeleton(fig.add_axes([xf - 0.06, 0.1, 0.12, 0.17]), f, idx, col, face)
    fig.text(AX[0] + AX[2] * 1.55 / 3.15, 0.18, "mean posture at the possession start\n(side view, facing right)",
             ha="center", va="center", fontsize=8.5, color=INK2, style="italic")

    bars(ins, other, False)
    ins.set_ylim(80, 97); ins.set_yticks([80, 85, 90, 95])
    ins.set_xticks(range(3), [f"{t[:3]}.\n{l:.0f}°" for t, l in zip(THIRDS, other.lean)], fontsize=8.5)
    ins.tick_params(axis="x", length=0); ins.tick_params(axis="y", labelsize=8)
    ins.set_title(f"Other pressures ({other.n.sum():,}):\nthe trunk changes nothing", loc="left", fontsize=10, pad=18,
                  color=DARK, fontweight="bold")

    fig.text(0.07, 0.965, "Under pressure, an engaged trunk goes with more balls kept", fontsize=17, fontweight="bold", color=DARK, va="top")
    fig.text(0.07, 0.905, "Same situations, same expected retention: the context predicts about 70% of balls kept for the three groups "
             "(grey bars).\nBy trunk lean at the start of the possession, balls kept range from 10 points below to 8 points above that "
             f"expectation ({hp.n.sum()} high-pressure possessions).", fontsize=10.5, color=INK2, va="top", linespacing=1.45)
    fig.text(0.07, 0.022, "Context model in the spirit of CIES Monthly Report 93 (pressure, position, zone, start type, reception "
             "difficulty, space, time, passing options, opponents ahead), fitted\non the 18 open matches without pose. Dots: balls "
             "kept; vertical bars: 95% bootstrap interval of the gap to the context. Thirds of trunk lean within each pressure group.\n"
             "Two A-League 2024/25 matches with SkillCorner body pose.", fontsize=7.8, color=INK2, linespacing=1.4)
    os.makedirs(a.out, exist_ok=True)
    for ext in ("png", "svg"):
        fig.savefig(os.path.join(a.out, f"figure1.{ext}"), dpi=200, facecolor="white",
                    metadata={"Date": None} if ext == "svg" else None)  # no date: same SVG on every run
    print(hp.round(3).to_string()); print(other.round(3).to_string())


if __name__ == "__main__":
    main()
