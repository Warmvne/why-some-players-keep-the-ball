"""Average body profiles (used by Figure 1): the mean skeleton of two groups of possessions, over time.

    uv run python scripts/make_profiles.py          (after run_extraction.py; writes data/derived/viewer/data/profiles.json)

Each skeleton is expressed in the body frame of the carrier before averaging: origin at the mid-hip on the ground,
x axis along the direction the hips face, z up (feet on the ground). Forward and sideways leans of different players
then add up instead of cancelling out. Time is aligned on the possession start (t = 0), where the factors are measured.
Groups are raw averages, not adjusted for context: the expected retention of each group is shown next to it.
"""
from __future__ import annotations

import argparse
import json
import os

import numpy as np
import pandas as pd

from scipy.special import expit

from analytics_cup import analysis as an

J = ["nose", "lEye", "rEye", "lEar", "rEar", "neck", "lShoulder", "rShoulder", "lElbow", "rElbow", "lWrist", "rWrist",
     "midHip", "lHip", "rHip", "lKnee", "rKnee", "lAnkle", "rAnkle", "lHeel", "rHeel", "lBigToe", "rBigToe"]
FEET = ["lAnkle", "rAnkle", "lHeel", "rHeel", "lBigToe", "rBigToe"]
GRID = np.round(np.arange(-1.0, 1.0001, 0.04), 2)


def body_frame(ff: pd.DataFrame, facing: bool = True) -> pd.DataFrame:
    """Joints relative to the mid-hip, feet on the ground. ``facing``: rotated so that the hips face +x;
    otherwise oriented to the attack (+x = opponent goal), so that hip orientation itself shows."""
    h = np.radians(ff.hip_heading.values) if facing else np.where(ff.attack_sign.values > 0, 0.0, np.pi)
    c, s = np.cos(-h), np.sin(-h)
    out = ff[["match_id", "event_id", "t"]].copy()
    ox, oy = ff.midHip_x.values, ff.midHip_y.values
    feet_z = np.nanmin(np.stack([ff[f"{f}_z"].values for f in FEET]), axis=0)
    for j in J:
        dx, dy = ff[f"{j}_x"].values - ox, ff[f"{j}_y"].values - oy
        out[f"{j}_x"] = c * dx - s * dy
        out[f"{j}_y"] = s * dx + c * dy
        out[f"{j}_z"] = ff[f"{j}_z"].values - feet_z
    return out


def fold_sideways(d: pd.DataFrame) -> pd.DataFrame:
    """Mirror each possession so that its sideways trunk lean around t = 0 points to the same side (+y).

    Without it, players leaning left and right cancel out and the mean skeleton looks more upright than
    any of them. Left and right joints are swapped with the mirror, so the skeleton stays anatomical."""
    near = d[d.t.abs() <= 0.2].groupby(["match_id", "event_id"]).neck_y.mean().rename("side")
    d = d.merge(near, on=["match_id", "event_id"], how="left")
    flip = d.side.fillna(0).values < 0
    out = d.copy()
    for j in J:
        mate = "r" + j[1:] if j.startswith("l") and j[1:2].isupper() else "l" + j[1:] if j.startswith("r") and j[1:2].isupper() else j
        for a in "xz":
            out.loc[flip, f"{j}_{a}"] = d.loc[flip, f"{mate}_{a}"].values
        out.loc[flip, f"{j}_y"] = -d.loc[flip, f"{mate}_y"].values
    return out.drop(columns="side")


def average(bf: pd.DataFrame, keys: pd.DataFrame, fold: bool = True) -> dict:
    d = bf.merge(keys, on=["match_id", "event_id"])
    if fold:
        d = fold_sideways(d)
    cols = [f"{j}_{a}" for j in J for a in "xyz"]
    m = d.groupby("t")[cols].mean().reindex(GRID)
    m = m.interpolate(limit_direction="both").rolling(3, center=True, min_periods=1).mean()
    frames = [[None if not np.isfinite(v) else round(float(v), 3) for v in row] for row in m.values]
    lean = d.groupby("t").trunk_lean.mean().reindex(GRID)
    return {"frames": frames, "lean": [None if not np.isfinite(v) else round(float(v), 1) for v in lean.values]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--pose-out", default="data/derived"); ap.add_argument("--out", default="data/derived/viewer/data/profiles.json")
    a = ap.parse_args(argv)
    pose = an.load_pose_sample()
    cols = ["match_id", "event_id", "rel_t", "hip_heading", "trunk_lean", "trunk_ok", "attack_sign"] + [f"{j}_{x}" for j in J for x in "xyz"]
    ff = pd.read_parquet(os.path.join(a.pose_out, "pose_frames.parquet"), columns=cols)
    ff = ff[ff.trunk_ok & ff.hip_heading.notna() & (ff.rel_t >= -1.02) & (ff.rel_t <= 1.02)].copy()
    ff["t"] = (np.round(ff.rel_t / 0.04) * 0.04).round(2)
    bf = body_frame(ff).assign(trunk_lean=ff.trunk_lean.values)
    af = body_frame(ff, facing=False).assign(trunk_lean=ff.trunk_lean.values)

    hp = pose[pose.hp & pose.trunk_lean_t0.notna()]
    lo, hi = hp.trunk_lean_t0.quantile([1 / 3, 2 / 3])
    passes = pose[pose.forward.notna() & pose.orient_goal_t0.notna()]
    arms = pose[pose.arm_span_t0.notna()]
    alo, ahi = arms.arm_span_t0.quantile([1 / 3, 2 / 3])
    modes = [   # key (factor), title, frame, view, groups: label, possessions, outcome, word
        ("trunk", "Trunk under high pressure: upright vs engaged", "body", "side",
         [("Upright trunk (lowest third)", hp[hp.trunk_lean_t0 <= lo], "retained", "kept"),
          ("Engaged trunk (highest third)", hp[hp.trunk_lean_t0 >= hi], "retained", "kept")]),
        ("hips", "Hips closed vs open to the opponent goal", "attack", "top",
         [("Hips closed (over 135 deg)", passes[passes.orient_goal_t0 > 135], "forward", "forward passes"),
          ("Hips open (under 45 deg)", passes[passes.orient_goal_t0 < 45], "forward", "forward passes")]),
        ("arms", "Arms close vs wide", "body", "front",
         [("Arms close (lowest third)", arms[arms.arm_span_t0 <= alo], "retained", "kept"),
          ("Arms wide (highest third)", arms[arms.arm_span_t0 >= ahi], "retained", "kept")]),
    ]
    out = {"joints": J, "t": GRID.tolist(), "modes": []}
    for key, title, frame, view, groups in modes:
        gs = []
        for label, d, outcome, word in groups:
            avg = average(bf if frame == "body" else af, d[["match_id", "event_id"]], fold=frame == "body")
            gs.append({"label": label, "n": int(len(d)), "rate": round(float(d[outcome].mean()), 3), "rate_word": word,
                       "expected": round(float((d.exp if outcome == "retained" else expit(d.off_fwd)).mean()), 3), "lean_t0": round(float(d.trunk_lean_t0.mean()), 1),
                       "hip_t0": round(float(d.orient_goal_t0.mean()), 0),
                       "span_t0": round(float(d.arm_span_t0.mean()), 2), **avg})
        out["modes"].append({"key": key, "title": title, "frame": frame, "view": view, "groups": gs})
        print(title, [(g["label"], g["n"], g["rate"], g["expected"], g["lean_t0"]) for g in gs])
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)  # clean clone: the viewer folder does not exist yet
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"))
    print("->", a.out)


if __name__ == "__main__":
    main()
