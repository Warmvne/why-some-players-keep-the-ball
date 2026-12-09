"""Assets for the 3-minute video: the "dots to skeleton" shot, plus the clips, figures and key numbers in one folder.

    uv run python scripts/build_viewer.py         (exports the viewer clips first)
    uv run python scripts/make_clips.py ...        (the three pairs, see its docstring)
    uv run python scripts/make_video_figures.py   (f1 to f8)
    uv run python scripts/make_video_kit.py        (writes data/derived/video_kit/)
    uv run python scripts/make_video_edit.py       (then: cards, labels, English subtitles, rough cut)

The new shot replays one recorded possession in 3D: first as tracking data sees it (one dot per player), then the
dots rise into the body pose skeletons. The viewer clips keep the players near the ball carrier
(3 to 6 per frame), so the shot is a close-up, not the whole pitch. Everything goes to data/derived/video_kit/ (never committed: rendered from
SkillCorner data), with numbers.json holding the figures quoted on screen. make_video_edit.py turns the kit into
the editing material of the L5 script; docs/video/claude_design_prompt.md is an optional way to restyle the cards.
"""
import argparse
import json
import os
import shutil

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FFMpegWriter, FuncAnimation

from analytics_cup.viewer import BONES, IDX, VIEWER, load_clip

ROLE_COL = {0: "#2a78d6", 1: "#b4b2ac", 2: "#eb6834"}
INK, INK2 = "#0b0b0b", "#52514e"

# Quoted on screen. Source: submission.ipynb (Table 1, robustness) and CIES Monthly Report 93.
NUMBERS = {
    # CIES MR 93: team exposure to pressure and position explain 38% of the differences in retention under high
    # pressure between players (R² = 0.379). Never compared with our possession-level numbers.
    "cies_r2_between_players": "38%",
    "matches": 20, "pose_matches": 2, "possessions_pose": 1832, "possessions_high_pressure": 419,
    "retention_high_pressure": "69.7%", "retention_other": "89.8%",
    "trunk": {"or": 1.39, "ci": [1.11, 1.75], "points_per_sd": 6.8, "n": 411, "evidence": "Main lead, exploratory"},
    "hips_open": {"or": 1.33, "ci": [1.19, 1.50], "points_per_sd": 5.4, "n": 1599, "outcome": "forward pass",
                  "evidence": "Solid association, not causal"},
    "arms_span": {"or": 0.80, "ci": [0.70, 0.92], "points_per_sd": -2.5, "n": 1819,
                  "evidence": "Lead with a measurement caveat"},
    "scans": {"or": 1.21, "ci": [0.89, 1.64], "points_per_sd": 3.5, "n": 208, "evidence": "Hypothesis",
              "failed_passes_or": 0.70, "failed_passes_ci": [0.55, 0.90], "failed_passes_n": 1206},
    "receiving_foot": "Not supported",
}


def dots_to_skeleton(cid, out, viewer, radius=4.0, dots_s=2.5, rise_s=1.0, skel_s=3.0, w=16, h=9, dpi=120):
    """Render the shot: tracking dots, then the dots grow into skeletons, then the skeletons play on (1920 x 1080)."""
    m, frames = load_clip(cid, viewer)
    t_c = m["t_contact"] if m["t_contact"] is not None else 0.0
    fr = sorted([(t - t_c, ball, pls) for t, ball, pls in frames], key=lambda f: f[0])
    fps = 25
    total = dots_s + rise_s + skel_s
    t0 = max(fr[0][0], -total * 0.5 - 1.0)              # half speed: data time = video time / 2
    times = [t0 + k / fps * 0.5 for k in range(int(total * fps))]
    # the camera follows the carrier, smoothed so it glides instead of jumping
    track = np.array([next(((x, y) for role, x, y, _ in min(fr, key=lambda q: abs(q[0] - t))[2] if role == 0), (np.nan, np.nan))
                      for t in times], dtype=float)
    track = np.array([np.nanmean(track[max(0, k - 12):k + 13], axis=0) for k in range(len(track))])

    fig = plt.figure(figsize=(w, h), facecolor="white")
    ax = fig.add_axes([0, 0.0, 1, 1.0], projection="3d")
    caption = fig.text(0.04, 0.94, "", fontsize=22, color=INK, ha="left", va="top")
    fig.text(0.96, 0.025, "Recorded possession, half speed  |  SkillCorner tracking and body pose, A-League 2024/25",
             fontsize=11, color=INK2, ha="right")

    def draw(i):
        vt = i / fps                                   # video time
        rise = float(np.clip((vt - dots_s) / rise_s, 0, 1))
        t = times[i]
        f = min(fr, key=lambda q: abs(q[0] - t))
        cx, cy = track[i]
        ax.cla()
        for role, x, y, jt in f[2]:
            if np.hypot(x - cx, y - cy) > radius:
                continue
            if rise == 0 or jt is None:
                ax.scatter([x], [y], [0], color=ROLE_COL[role], s=90 if role == 0 else 60, depthshade=False)
                continue
            base = np.array([x, y, 0.0])
            for u, v in BONES:
                A, B = jt[IDX[u]], jt[IDX[v]]
                if np.isfinite(A).all() and np.isfinite(B).all():
                    A2, B2 = base + (A - base) * rise, base + (B - base) * rise   # skeleton grows out of the dot
                    ax.plot([A2[0], B2[0]], [A2[1], B2[1]], [A2[2], B2[2]], color=ROLE_COL[role],
                            lw=3.2 if role == 0 else 1.8, solid_capstyle="round")
            hd = jt[IDX["nose"]]
            if np.isfinite(hd).all():
                hd = base + (hd - base) * rise
                ax.scatter([hd[0]], [hd[1]], [hd[2]], color=ROLE_COL[role], s=60 if role == 0 else 25, depthshade=False)
        if f[1] is not None:
            ax.scatter([f[1][0]], [f[1][1]], [f[1][2]], color=INK, s=50, depthshade=False)
        R = radius
        for g in np.arange(np.ceil(cx - R), cx + R, 1.0):
            ax.plot([g, g], [cy - R, cy + R], [0, 0], color="#e2e2dc", lw=0.6)
        for g in np.arange(np.ceil(cy - R), cy + R, 1.0):
            ax.plot([cx - R, cx + R], [g, g], [0, 0], color="#e2e2dc", lw=0.6)
        ax.set_xlim(cx - R, cx + R); ax.set_ylim(cy - R, cy + R); ax.set_zlim(0, 2.2)
        ax.set_box_aspect((1, 1, 2.2 / (2 * R)), zoom=1.6)
        ax.view_init(elev=24 - 10 * rise, azim=-60)     # the camera lowers as the bodies appear
        ax.set_axis_off()
        caption.set_text("What tracking data sees: one dot per player" if rise == 0 else
                         "What body pose adds: 23 joints per player" if rise == 1 else "")
        return []

    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "dots_to_skeleton.mp4")
    FuncAnimation(fig, draw, frames=len(times), interval=1000 / fps).save(path, writer=FFMpegWriter(fps=fps, bitrate=6000), dpi=dpi)
    draw(len(times) - 1)
    fig.savefig(os.path.join(out, "dots_to_skeleton_still.png"), dpi=dpi)
    plt.close(fig)
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--viewer", default=VIEWER)
    ap.add_argument("--clip", default="1925299-8_962", help="possession for the dots-to-skeleton shot (very high pressure, ball kept, 4 players close)")
    ap.add_argument("--out", default="data/derived/video_kit")
    a = ap.parse_args()
    print("Written:", dots_to_skeleton(a.clip, a.out, a.viewer))
    copies = {"data/derived/clips": ("trunk_pair.mp4", "hips_pair.mp4", "arms_pair.mp4"),
              "data/derived/report": ("f1_cies_38.png", "f3_factors_points.png", "f4_trunk_dose_response.png",
                                      "f6_trunk_skeletons.png", "f7_hips_skeletons.png", "f8_scans.png"),
              "figures": ("figure1.png", "figure1.svg", "table1.md", "table1.png")}
    for src, names in copies.items():
        for n in names:
            p = os.path.join(src, n)
            if os.path.exists(p):
                shutil.copy2(p, os.path.join(a.out, n))
            else:
                print("Missing (run its script first):", p)
    with open(os.path.join(a.out, "numbers.json"), "w", encoding="utf-8") as f:
        json.dump(NUMBERS, f, indent=2)
    print("Kit in", a.out, ":", ", ".join(sorted(os.listdir(a.out))))


if __name__ == "__main__":
    main()
