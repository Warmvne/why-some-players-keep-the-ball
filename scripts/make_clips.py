"""Side-by-side replay clips of real possessions, from the viewer clips (data/derived/viewer/data/clips/).

    uv run python scripts/build_viewer.py                     (exports the clips first)
    uv run python scripts/make_clips.py                       (trunk pair, MP4 + GIF)
    uv run python scripts/make_clips.py --left <id> --right <id> --signal lean --name my_clip

The three factor pairs (fallback clips of the video):
    uv run python scripts/make_clips.py
    uv run python scripts/make_clips.py --left 1996435-8_455 --right 1996435-8_20 --signal orient --name hips_pair         --left-title "Hips closed: back pass" --right-title "Hips open: forward pass"
    uv run python scripts/make_clips.py --left 1996435-8_8 --right 1925299-8_400 --signal span --name arms_pair         --left-title "Wide arms" --right-title "Arms close to the body"

Each panel replays one possession around the estimated contact: carrier in blue, closest
opponents in orange, teammates in grey, ball in black. Time runs at half speed and freezes
on the contact. Below, the signal of the carrier (trunk lean by default) over time.
These are recorded possessions, not simulations. Output goes to data/derived/clips/ (never
committed: it is rendered from SkillCorner data). Needs ffmpeg on the PATH for the MP4.
"""
import argparse
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FFMpegWriter, FuncAnimation, PillowWriter

from analytics_cup.viewer import BONES, IDX, VIEWER, carrier_measures, load_clip

ROLE_COL = {0: "#2a78d6", 1: "#b4b2ac", 2: "#eb6834"}
INK, INK2 = "#0b0b0b", "#52514e"
SIGNALS = {"lean": "Trunk lean (deg)", "span": "Arm span (/ leg length)", "orient": "Hips to opponent goal (deg)"}
DEFAULT = {"left": "1925299-8_391", "right": "1925299-8_188",
           "left_title": "Upright trunk: ball lost", "right_title": "Engaged trunk: ball kept"}


def side_azimuth(frames, idx):
    """Camera perpendicular to the carrier's hips at contact: the trunk lean is seen in profile."""
    t_c = frames[0][3]
    f = min(frames, key=lambda fr: abs(fr[0] - t_c))
    for role, _, _, jt in f[2]:
        if role == 0 and jt is not None:
            v = jt[idx["rHip"], :2] - jt[idx["lHip"], :2]
            if np.isfinite(v).all():
                return np.degrees(np.arctan2(v[1], v[0]))   # looking along the hip line = side view
    return -90.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--viewer", default=VIEWER)
    ap.add_argument("--left", default=DEFAULT["left"]); ap.add_argument("--right", default=DEFAULT["right"])
    ap.add_argument("--left-title", default=DEFAULT["left_title"]); ap.add_argument("--right-title", default=DEFAULT["right_title"])
    ap.add_argument("--signal", default="lean", choices=SIGNALS)
    ap.add_argument("--before", type=float, default=1.2); ap.add_argument("--after", type=float, default=1.0)
    ap.add_argument("--slow", type=float, default=0.5); ap.add_argument("--freeze", type=float, default=1.2)
    ap.add_argument("--radius", type=float, default=5.0)
    ap.add_argument("--out", default="data/derived/clips"); ap.add_argument("--name", default="trunk_pair")
    a = ap.parse_args()

    idx = IDX
    panels = []
    for cid, title in [(a.left, a.left_title), (a.right, a.right_title)]:
        m, frames = load_clip(cid, a.viewer)
        t_c = m["t_contact"] if m["t_contact"] is not None else 0.0
        fr = [(t - t_c, ball, pls, t_c) for t, ball, pls in frames]
        fr = [f for f in fr if -a.before <= f[0] <= a.after]
        # read from the drawn (smoothed) skeleton, so picture, curve and number agree
        sig_t = np.array([f[0] for f in fr]); sig_v = np.array([carrier_measures(f[2]).get(a.signal, np.nan) for f in fr])
        near = np.abs(sig_t) <= 0.08
        at_contact = np.nanmean(sig_v[near]) if near.any() else np.nan
        panels.append(dict(meta=m, title=title, at_contact=at_contact, frames=fr, azim=side_azimuth(fr, idx), sig_t=sig_t, sig_v=sig_v))

    # common timeline (relative to contact), 25 fps of data played at `slow` speed
    fps_out = 25
    step = 1 / 25 * a.slow
    times = list(np.arange(-a.before, 0, step)) + [0.0] * int(a.freeze * fps_out) + list(np.arange(step, a.after + 1e-9, step))

    fig = plt.figure(figsize=(10, 6.2), facecolor="white")
    gs = fig.add_gridspec(2, 2, height_ratios=[3.2, 1], hspace=0.08, wspace=0.02, left=0.06, right=0.98, top=0.9, bottom=0.12)
    axes3d = [fig.add_subplot(gs[0, k], projection="3d") for k in range(2)]
    axsig = [fig.add_subplot(gs[1, k]) for k in range(2)]
    fig.suptitle("Two recorded possessions, aligned on the estimated contact", fontsize=11, color=INK, x=0.04, ha="left")
    lo = np.nanmin([np.nanmin(p["sig_v"]) for p in panels]); hi = np.nanmax([np.nanmax(p["sig_v"]) for p in panels])
    markers, clocks = [], []
    for p, ax in zip(panels, axsig):
        ok = (p["sig_t"] >= -a.before) & (p["sig_t"] <= a.after)
        ax.plot(p["sig_t"][ok], p["sig_v"][ok], color="#2a78d6", lw=1.8)
        ax.axvline(0, color=INK2, lw=0.8, ls=":")
        ax.set_xlim(-a.before, a.after); ax.set_ylim(lo - 2, hi + 2)
        ax.axhline(p["at_contact"], color="#2a78d6", lw=0.6, ls="--", alpha=0.5)
        ax.set_xlabel("Time from contact (s)", fontsize=8, color=INK2)
        ax.tick_params(labelsize=7, colors=INK2)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        markers.append(ax.plot([], [], "o", color="#2a78d6", ms=6)[0])
    axsig[0].set_ylabel(SIGNALS[a.signal], fontsize=8, color=INK2)
    axsig[1].set_yticklabels([])

    def draw(i):
        t = times[i]
        for p, ax, mk in zip(panels, axes3d, markers):
            ax.cla()
            f = min(p["frames"], key=lambda fr: abs(fr[0] - t))
            carrier = next(((x, y) for role, x, y, _ in f[2] if role == 0), (0, 0))
            for role, x, y, jt in f[2]:
                if np.hypot(x - carrier[0], y - carrier[1]) > a.radius:
                    continue
                if jt is None:
                    ax.scatter([x], [y], [0], color=ROLE_COL[role], s=12, depthshade=False)
                    continue
                lw = 3 if role == 0 else 1.6
                for u, v in BONES:
                    A, B = jt[idx[u]], jt[idx[v]]
                    if np.isfinite(A).all() and np.isfinite(B).all():
                        ax.plot([A[0], B[0]], [A[1], B[1]], [A[2], B[2]], color=ROLE_COL[role], lw=lw, solid_capstyle="round")
                h = jt[idx["nose"]]
                if np.isfinite(h).all():
                    ax.scatter([h[0]], [h[1]], [h[2]], color=ROLE_COL[role], s=40 if role == 0 else 18, depthshade=False)
            if f[1] is not None:
                ax.scatter([f[1][0]], [f[1][1]], [f[1][2]], color=INK, s=45, depthshade=False)
            cx, cy = carrier
            H = 2.3
            ax.set_xlim(cx - H, cx + H); ax.set_ylim(cy - H, cy + H); ax.set_zlim(0, 2.0)
            ax.set_box_aspect((1, 1, 2.0 / (2 * H)), zoom=1.25)
            ax.view_init(elev=10, azim=p["azim"])
            for g in np.arange(np.ceil(cx - H), cx + H, 1.0):     # 1 m ground grid, drawn as lines (no surface hiding the feet)
                ax.plot([g, g], [cy - H, cy + H], [0, 0], color="#dcdcd6", lw=0.6)
            for g in np.arange(np.ceil(cy - H), cy + H, 1.0):
                ax.plot([cx - H, cx + H], [g, g], [0, 0], color="#dcdcd6", lw=0.6)
            ax.set_axis_off()
            ax.set_title(p["title"], fontsize=11, color=INK, pad=-4)
            m = p["meta"]
            val = f"{p['at_contact']:.2f}" if a.signal == "span" else f"{p['at_contact']:.0f}"
            ax.text2D(0.02, 0.02, f"{m['pressure'].replace('_', ' ')}  |  expected retention {m['exp'] * 100:.0f}%  |  "
                      f"{SIGNALS[a.signal].split(' (')[0].lower()} at contact {val}",
                      transform=ax.transAxes, fontsize=7.5, color=INK2)
            k = np.nanargmin(np.abs(p["sig_t"] - t))
            mk.set_data([p["sig_t"][k]], [p["sig_v"][k]])
        label = "CONTACT" if t == 0 else f"{t:+.2f} s"
        for txt in clocks:
            txt.remove()
        clocks.clear()
        clocks.append(fig.text(0.5, 0.91, label, ha="center", fontsize=10, color="#c0392b" if t == 0 else INK2, weight="bold" if t == 0 else None))
        clocks.append(fig.text(0.98, 0.012, "Blue: ball carrier  |  orange: opponents  |  grey: teammates  |  half speed  |  SkillCorner body pose, A-League 2024/25",
                               ha="right", fontsize=7, color=INK2))
        return []

    os.makedirs(a.out, exist_ok=True)
    anim = FuncAnimation(fig, draw, frames=len(times), interval=1000 / fps_out, blit=False)
    mp4 = os.path.join(a.out, f"{a.name}.mp4")
    anim.save(mp4, writer=FFMpegWriter(fps=fps_out, bitrate=2400), dpi=110)
    gif = os.path.join(a.out, f"{a.name}.gif")
    anim.save(gif, writer=PillowWriter(fps=12), dpi=70)
    print(f"{len(times)} frames -> {mp4} and {gif}")


if __name__ == "__main__":
    main()
