"""Figures of the write-up, from the open data, the pose extraction and the viewer cases.

    uv run python scripts/make_report_figures.py         (after run_extraction.py and make_viewer.py)

Writes PNG files to data/derived/report/ (never committed: they are drawn from SkillCorner data).
"""
from __future__ import annotations

import argparse
import base64
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from matplotlib.patches import Arc, FancyArrowPatch, Rectangle
from scipy.special import expit

from analytics_cup import analysis as an

INK, INK2, GRID = "#16181d", "#5c5f66", "#e6e4de"
BLUE, ORANGE, GREEN, GREY, PURPLE = "#2a78d6", "#eb6834", "#2e9e6a", "#b4b2ac", "#7a5195"
PITCH, LINE = "#f3f6f0", "#c9d2c3"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#c9c8c3", "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left"})
# Typical cases of the viewer (close expected retention, ball within 0.3 m of the feet at contact, few suspect frames)
PAIRS = {"trunk": ("1925299-8_391", "1925299-8_188"), "hips": ("1996435-8_20", "1996435-8_455"),
         "arms": ("1996435-8_8", "1925299-8_400")}
BONES = [("neck", "nose"), ("neck", "lShoulder"), ("neck", "rShoulder"), ("lShoulder", "lElbow"), ("lElbow", "lWrist"),
         ("rShoulder", "rElbow"), ("rElbow", "rWrist"), ("neck", "midHip"), ("midHip", "lHip"), ("midHip", "rHip"),
         ("lShoulder", "lHip"), ("rShoulder", "rHip"), ("lHip", "lKnee"), ("lKnee", "lAnkle"), ("rHip", "rKnee"),
         ("rKnee", "rAnkle"), ("lAnkle", "lBigToe"), ("rAnkle", "rBigToe")]


def pitch(ax, half=False):
    """A 105 x 68 m pitch, attack to the right."""
    ax.set_facecolor(PITCH)
    x0 = 0 if half else -52.5
    ax.add_patch(Rectangle((x0, -34), 52.5 if half else 105, 68, fill=False, ec=LINE, lw=1.2))
    if not half:
        ax.plot([0, 0], [-34, 34], color=LINE, lw=1.2)
        ax.add_patch(Arc((0, 0), 18.3, 18.3, color=LINE, lw=1.2))
    for s in ([1] if half else [-1, 1]):
        ax.add_patch(Rectangle((s * 52.5 - (16.5 if s > 0 else 0), -20.15), 16.5, 40.3, fill=False, ec=LINE, lw=1.2))
        ax.add_patch(Rectangle((s * 52.5 - (5.5 if s > 0 else 0), -9.15), 5.5, 18.3, fill=False, ec=LINE, lw=1.2))
    ax.set_xlim(x0 - 1, 53.5); ax.set_ylim(-35, 35); ax.set_aspect("equal"); ax.axis("off")


def fig_cies(out):
    """The CIES 38% and the three talents the body pose can now measure."""
    fig, ax = plt.subplots(figsize=(10, 3.2))
    ax.axis("off")
    ax.barh([0], [38], color=GREY, height=0.5)
    ax.barh([0], [62], left=38, color=BLUE, height=0.5)
    ax.text(19, 0, "38%\nteam pressure\nexposure + position", ha="center", va="center", color=INK, fontsize=10)
    ax.text(69, 0, "62%: individual talent", ha="center", va="center", color="white", fontsize=12, weight="bold")
    talents = [("Technique", "trunk lean, arm span"), ("Orientation", "hips to goal"), ("Perception", "scans")]
    for k, (t, f) in enumerate(talents):
        x = 45 + k * 20
        ax.annotate("", xy=(x, -0.75), xytext=(x, -0.3), arrowprops=dict(arrowstyle="->", color=INK2))
        ax.text(x, -0.95, t, ha="center", va="top", weight="bold", color=INK)
        ax.text(x, -1.25, f, ha="center", va="top", color=INK2, fontsize=9)
    ax.set_xlim(0, 100); ax.set_ylim(-1.6, 0.6)
    ax.set_title("CIES Monthly Report 93: what explains ball retention under high pressure (6,444 players)", fontsize=11)
    ax.text(0, 0.45, "Variance between players explained by context; the rest is attributed to talent, invisible in tracking data",
            fontsize=8.5, color=INK2)
    fig.savefig(os.path.join(out, "f1_cies_38.png"), dpi=170, bbox_inches="tight"); plt.close(fig)


def fig_pitch_pressure(pose, out):
    """Where high-pressure possessions start, and how they end."""
    h = pose[pose.hp]
    fig, ax = plt.subplots(figsize=(8.5, 5.6))
    pitch(ax)
    for kept, col, lab in [(1, BLUE, "ball kept"), (0, ORANGE, "ball lost")]:
        d = h[h.retained == kept]
        ax.scatter(d.x_start, d.y_start, s=16, color=col, alpha=0.75, edgecolor="white", lw=0.4, label=f"{lab} ({len(d)})")
    for x, lab in [(-35, "defensive third"), (0, "middle third"), (35, "attacking third")]:
        third = h[(h.x_start >= x - 17.5) & (h.x_start < x + 17.5)]
        ax.text(x, 36.5, f"{lab}: {third.retained.mean():.0%} kept", ha="center", fontsize=9, color=INK2)
    ax.annotate("", xy=(50, -38), xytext=(30, -38), arrowprops=dict(arrowstyle="->", color=INK2), annotation_clip=False)
    ax.text(28, -38, "attack", ha="right", va="center", fontsize=8.5, color=INK2)
    ax.legend(loc="lower left", bbox_to_anchor=(0, -0.13), ncol=2, frameon=False, fontsize=9)
    ax.set_title(f"{len(h)} possessions under high pressure in the two body pose matches", pad=22)
    fig.savefig(os.path.join(out, "f2_pitch_high_pressure.png"), dpi=170, bbox_inches="tight"); plt.close(fig)


def _points_ci(d, signal, outcome):
    """Effect in points for +1 SD (from -0.5 to +0.5 SD), with a 95% interval from 2,000 coefficient draws."""
    d, off = an._prepare(d, signal, outcome)
    m = smf.glm(f"{outcome} ~ x + C(team_shortname)", d, family=sm.families.Binomial(), offset=d[off]).fit(
        cov_type="cluster", cov_kwds={"groups": d.player_id})
    X, k = m.model.exog, list(m.params.index).index("x")
    lo, hi = X.copy(), X.copy(); lo[:, k] = -0.5; hi[:, k] = 0.5
    f = lambda b: (expit(hi @ b + m.model.offset) - expit(lo @ b + m.model.offset)).mean() * 100
    draws = np.random.default_rng(1).multivariate_normal(m.params.values, m.cov_params().values, 2000)
    sims = [f(b) for b in draws]
    return f(m.params.values), np.percentile(sims, 2.5), np.percentile(sims, 97.5), m.pvalues["x"]


def fig_factors(pose, out):
    """The four factors (and the foot in the appendix) in points, at equal context."""
    rows = [("Trunk lean\n(high pressure)", "trunk_lean_t0", "retained", an.population(pose, "high_pressure"), 1, "ball kept"),
            ("Hips open to goal", "orient_goal_t0", "forward", pose, -1, "forward pass"),
            ("Arm span", "arm_span_t0", "retained", pose, 1, "ball kept"),
            ("Scans before reception\n(high pressure)", "n_scans", "retained", an.population(pose, "high_pressure_receptions"), 1, "ball kept")]
    res = []
    for lab, s, o, d, sign, what in rows:
        e, lo, hi, p = _points_ci(d, s, o)
        if sign < 0:
            e, lo, hi = -e, -hi, -lo
        res.append((lab, e, lo, hi, p, what))
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    for k, (lab, e, lo, hi, p, what) in enumerate(res):
        col = GREY if "appendix" in lab else (BLUE if lo > 0 or hi < 0 else PURPLE)
        ax.plot([lo, hi], [k, k], color=col, lw=3, solid_capstyle="round", alpha=0.6)
        ax.plot([e], [k], "o", color=col, ms=9)
        ax.text(max(hi, 0) + 0.6, k, f"{e:+.1f} pts of {what}", va="center", fontsize=9, color=INK2)
    ax.axvline(0, color=INK2, lw=0.9)
    ax.set_yticks(range(len(res)), [r[0] for r in res]); ax.invert_yaxis()
    ax.set_xlabel("Change for one standard deviation more of the signal, at equal context (points, 95% interval)")
    ax.set_xlim(-12, 22)
    ax.set_title("What the body adds beyond context: four factors, two matches")
    fig.savefig(os.path.join(out, "f3_factors_points.png"), dpi=170, bbox_inches="tight"); plt.close(fig)
    return res


def fig_dose(pose, out):
    """Trunk lean effect at each pressure level."""
    rows = []
    for lvl in an.PRESSURE_LEVELS:
        d = pose[pose.overall_pressure_start == lvl]
        r = an.factor_effect(d, "trunk_lean_t0")
        rows.append((lvl, r["OR"], r["CI low"], r["CI high"], r["n"]))
    dr = an.dose_response(pose, "trunk_lean_t0")
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    for k, (lvl, e, lo, hi, n) in enumerate(rows):
        col = BLUE if lvl == "high_pressure" else GREY
        ax.plot([k, k], [lo, hi], color=col, lw=3, alpha=0.6, solid_capstyle="round"); ax.plot(k, e, "o", color=col, ms=9)
        ax.text(k, hi * 1.05, f"n = {n}", ha="center", fontsize=8, color=INK2)
    ax.axhline(1, color=INK2, lw=0.9); ax.set_yscale("log")
    ax.set_xticks(range(5), ["none", "low", "medium", "high", "very high"])
    ax.set_xlabel("Pressure at the start of the possession (SkillCorner)"); ax.set_ylabel("Retention odds ratio per SD of trunk lean")
    ax.set_title("The trunk only matters when the opponent is close")
    ax.text(0, ax.get_ylim()[1] * 0.92, f"trend: x{dr['OR change per level']:.2f} per pressure level (p = {dr['p']:.2f})",
            fontsize=9, color=INK)
    fig.savefig(os.path.join(out, "f4_trunk_dose_response.png"), dpi=170, bbox_inches="tight"); plt.close(fig)


def fig_hips_passes(pose, out):
    """Passes played with hips open vs closed to the opponent goal, on the pitch."""
    p = pose[(pose.end_type == "pass") & pose.forward.notna() & pose.orient_goal_t0.notna()].copy()
    groups = [("Hips open to goal (< 45 deg)", p[p.orient_goal_t0 < 45]), ("Hips facing own goal (> 135 deg)", p[p.orient_goal_t0 > 135])]
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    for ax, (title, d) in zip(axes, groups):
        pitch(ax)
        for r in d.itertuples():
            col = GREEN if r.forward == 1 else GREY
            ax.add_patch(FancyArrowPatch((r.x_end, r.y_end), (r.player_targeted_x_pass, r.player_targeted_y_pass),
                                         arrowstyle="-|>", mutation_scale=6, color=col, lw=0.8, alpha=0.55))
        ax.set_title(f"{title}: {d.forward.mean():.0%} forward ({len(d)} passes)", fontsize=11)
    fig.text(0.5, 0.02, "Green: forward pass (within 45 deg of the attacking direction), completed or not. Attack to the right.",
             ha="center", fontsize=9, color=INK2)
    fig.savefig(os.path.join(out, "f5_hips_passes.png"), dpi=170, bbox_inches="tight"); plt.close(fig)


def _decode(case, names):
    raw = np.frombuffer(base64.b64decode(case["joints"]), dtype="<i2")
    n, off, out = len(names) * 3, 0, []
    for t, bx, by, bz, pls, *_ in case["frames"]:
        players = []
        for pid, role, has, x, y in pls:
            jt = None
            if has:
                a = raw[off:off + n].astype(float); off += n; a[a == -32768] = np.nan; jt = (a / 100).reshape(-1, 3)
            players.append((role, x / 100, y / 100, jt))
        out.append((t, None if bx is None else (bx / 100, by / 100, (bz or 11) / 100), players))
    return out


def fig_skeletons(cases_path, out):
    """Upright vs engaged trunk at contact, seen from the side; open vs closed hips, seen from above."""
    data = json.load(open(cases_path, encoding="utf-8")); names = data["joints"]; idx = {n: k for k, n in enumerate(names)}
    by = {c["meta"]["id"]: c for c in data["cases"]}

    def at_contact(cid):
        """Frame within 0.12 s of the estimated contact whose trunk lean is closest to the mean over that window
        (a single frame can be a pose jump)."""
        c = by[cid]; fr = _decode(c, names); t_c = c["meta"]["t_contact"] or 0

        def lean(f):
            me = next((p[3] for p in f[2] if p[0] == 0 and p[3] is not None), None)
            if me is None:
                return np.nan
            v = me[idx["neck"]] - me[idx["midHip"]]
            return np.degrees(np.arctan2(np.hypot(v[0], v[1]), v[2]))

        win = [f for f in fr if abs(f[0] - t_c) <= 0.12 and np.isfinite(lean(f))]
        if not win:
            return c["meta"], min(fr, key=lambda f: abs(f[0] - t_c))
        mean = np.mean([lean(f) for f in win])
        return c["meta"], min(win, key=lambda f: abs(lean(f) - mean))

    def draw_side(ax, cid, title):
        m, (t, ball, pls) = at_contact(cid)
        me = next(p for p in pls if p[0] == 0)[3]
        lean = me[idx["neck"], :2] - me[idx["midHip"], :2]                              # horizontal direction of the lean
        if np.hypot(*lean) > 0.03:
            u = lean / np.hypot(*lean)                                                  # look across the lean: it shows in full
        else:
            v = me[idx["rHip"], :2] - me[idx["lHip"], :2]; u = np.array([-v[1], v[0]]) / np.hypot(*v)
        cx, cy = me[idx["midHip"], :2]
        for role, x, y, jt in pls:
            if jt is None or np.hypot(x - cx, y - cy) > 3:
                continue
            col = {0: BLUE, 1: GREY, 2: ORANGE}[role]; lw = 4 if role == 0 else 2
            P = lambda k: (np.dot(jt[k, :2] - [cx, cy], u), jt[k, 2])
            for a_, b_ in BONES:
                A, B = P(idx[a_]), P(idx[b_])
                if np.isfinite([*A, *B]).all():
                    ax.plot([A[0], B[0]], [A[1], B[1]], color=col, lw=lw, solid_capstyle="round", alpha=1 if role == 0 else 0.6)
        Pm = lambda k: (np.dot(me[k, :2] - [cx, cy], u), me[k, 2])                    # the carrier, not the last player drawn
        nk, hp_ = Pm(idx["neck"]), Pm(idx["midHip"])
        ax.plot([hp_[0], hp_[0]], [hp_[1], hp_[1] + 0.7], color=INK2, lw=1, ls=":")
        ang = np.degrees(np.arctan2(abs(nk[0] - hp_[0]), nk[1] - hp_[1]))
        ax.text(0.5, 0.93, f"trunk lean {ang:.0f} deg", transform=ax.transAxes, ha="center", fontsize=10, color=INK)
        if ball:
            ax.plot(np.dot(np.array(ball[:2]) - [cx, cy], u), ball[2], "o", color=INK, ms=7)
        ax.axhline(0, color=LINE, lw=1)
        ax.set_xlim(-1.6, 1.6); ax.set_ylim(-0.05, 2.0); ax.set_aspect("equal"); ax.axis("off")
        ax.set_title(title, fontsize=11)

    def draw_top(ax, cid, title):
        m, (t, ball, pls) = at_contact(cid)
        me = next(p for p in pls if p[0] == 0)[3]; cx, cy = me[idx["midHip"], :2]
        for role, x, y, jt in pls:
            if jt is None or np.hypot(x - cx, y - cy) > 6:
                continue
            col = {0: BLUE, 1: GREY, 2: ORANGE}[role]; lw = 3.5 if role == 0 else 1.8
            for a_, b_ in BONES:
                A, B = jt[idx[a_], :2] - [cx, cy], jt[idx[b_], :2] - [cx, cy]
                if np.isfinite([*A, *B]).all():
                    ax.plot([A[0], B[0]], [A[1], B[1]], color=col, lw=lw, alpha=1 if role == 0 else 0.6)
        v = me[idx["rHip"], :2] - me[idx["lHip"], :2]; f = np.array([-v[1], v[0]]); f = f / np.linalg.norm(f)
        ax.annotate("", xy=tuple(f * 1.6), xytext=(0, 0), arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=2))
        ax.annotate("", xy=(2.3, -2.0), xytext=(1.2, -2.0), arrowprops=dict(arrowstyle="-|>", color=INK2))
        ax.text(1.1, -2.0, "opponent goal", ha="right", va="center", fontsize=8, color=INK2)
        if ball:
            ax.plot(ball[0] - cx, ball[1] - cy, "o", color=INK, ms=6)
        ax.set_xlim(-2.4, 2.4); ax.set_ylim(-2.2, 2.2); ax.set_aspect("equal"); ax.axis("off")
        ax.set_title(title, fontsize=11)

    fig, axes = plt.subplots(1, 2, figsize=(9, 4.4))
    draw_side(axes[0], PAIRS["trunk"][0], "Upright trunk: ball lost"); draw_side(axes[1], PAIRS["trunk"][1], "Engaged trunk: ball kept")
    fig.suptitle("Two recorded receptions under high pressure, at the estimated contact (side view)", x=0.02, ha="left", fontsize=11, weight="bold")
    fig.savefig(os.path.join(out, "f6_trunk_skeletons.png"), dpi=170, bbox_inches="tight"); plt.close(fig)

    open_id, closed_id = PAIRS["hips"]
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.4))
    draw_top(axes[0], open_id, "Hips open to goal: forward pass"); draw_top(axes[1], closed_id, "Hips closed: back pass")
    fig.suptitle("Seen from above at the reception: the blue arrow is where the hips face", x=0.02, ha="left", fontsize=11, weight="bold")
    fig.savefig(os.path.join(out, "f7_hips_skeletons.png"), dpi=170, bbox_inches="tight"); plt.close(fig)
    return open_id, closed_id


def fig_scans(pose_out, pose, out):
    """Head angle to the ball over the 3 s before two receptions: no scan vs two scans."""
    ff = pd.read_parquet(os.path.join(pose_out, "pose_frames.parquet"), columns=["match_id", "event_id", "rel_t", "head_ball"])
    rec = pose[(pose.start_type == "pass_reception") & pose.hp & (pose.pose_cov_pre >= 0.8)]
    pick = {0: rec[rec.n_scans == 0], 2: rec[rec.n_scans >= 2]}
    fig, ax = plt.subplots(figsize=(8.5, 3.4))
    for k, col in [(0, GREY), (2, PURPLE)]:
        r = pick[k].sort_values("exp").iloc[len(pick[k]) // 2]
        s = ff[(ff.match_id == r.match_id) & (ff.event_id == r.event_id) & (ff.rel_t >= -3) & (ff.rel_t < 0)].sort_values("rel_t")
        ax.plot(s.rel_t, s.head_ball.rolling(3, center=True, min_periods=1).mean(), color=col, lw=2,
                label=f"{'no scan' if k == 0 else f'{int(r.n_scans)} scans'} ({'kept' if r.retained else 'lost'})")
    ax.axhspan(60, 180, color=PURPLE, alpha=0.06); ax.text(-2.95, 165, "head turned away from the ball (> 60 deg): a scan", fontsize=8.5, color=PURPLE)
    ax.set_xlim(-3, 0); ax.set_ylim(0, 180); ax.set_xlabel("Time before the reception (s)"); ax.set_ylabel("Head angle to the ball (deg)")
    ax.legend(frameon=False, fontsize=9, loc="center left"); ax.set_title("Perception: looking away from the ball before receiving it")
    fig.savefig(os.path.join(out, "f8_scans.png"), dpi=170, bbox_inches="tight"); plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/derived/report"); ap.add_argument("--cases", default="data/derived/viewer/data/cases.json")
    ap.add_argument("--pose-out", default="data/derived")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    pose = an.load_pose_sample()
    fig_cies(a.out); fig_pitch_pressure(pose, a.out)
    res = fig_factors(pose, a.out)
    fig_dose(pose, a.out); fig_hips_passes(pose, a.out)
    ids = fig_skeletons(a.cases, a.out); fig_scans(a.pose_out, pose, a.out)
    pd.DataFrame(res, columns=["factor", "points", "low", "high", "p", "outcome"]).to_csv(os.path.join(a.out, "factors_points.csv"), index=False)
    print("figures ->", a.out, "| hips cases:", ids)


if __name__ == "__main__":
    main()
