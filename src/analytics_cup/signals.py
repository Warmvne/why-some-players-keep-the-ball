"""From raw SkillCorner body pose to football signals: the 35 pose signals of the analysis.

Geometry on one skeleton (``trunk_lean``, ``facing_vector``, ``count_scans``...) comes first, then two steps:
1. ``extract_windows`` streams the raw pose JSONL (zip, gz or text) and keeps, for every possession
   (``player_possession``), the ball carrier from -PRE_S to +POST_S around the possession:
   29 joints (xyz + error), ball, carrier position and the 3 closest opponents.
2. ``frame_features`` then ``possession_features`` turn these windows into football signals
   (25 listed in ``SIGNALS``); ``deep_features`` adds the 10 mechanism signals of notebook 09
   (``MECHANISMS``). ``ALL_SIGNALS`` holds the 35.

``extract_match`` chains both steps for one match and ``extract_all`` writes the two tables the analysis reads
(``pose_possessions`` and ``pose_frames``)::

    from analytics_cup import signals
    signals.extract_all("data/skillcorner", "data/bodypose", "data/derived")

Conventions: x, y on the ground (m); z relative to the player centroid (z is only used in differences within
the skeleton); angles in degrees in (-180, 180]. Pose at 25 fps, events at 10 fps.
"""
from __future__ import annotations

import glob, gzip, io, json, math, os, time, zipfile
from collections import defaultdict

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------------------------------------
# Geometry on one skeleton (dict of joints, as in the raw JSONL). Formerly ``posture.py``.
# With s = lShoulder - rShoulder in the (x, y) plane, the chest faces f = (s_y, -s_x); on match 1925299 this
# agrees with the nose-minus-neck direction for 99.9 % of player-frames.
# ---------------------------------------------------------------------------------------------------------

KEY_JOINTS = ("neck", "lShoulder", "rShoulder", "lHip", "rHip", "midHip")
DEFAULT_MAX_ERR_CM = 15.0


def _xy(joints: dict, name: str, max_err_cm: float) -> np.ndarray | None:
    j = joints.get(name)
    if j is None or j["p90_mae_cm"] > max_err_cm:
        return None
    return np.asarray(j["xyz"][:2], dtype=float)


def facing_vector(joints: dict | None, max_err_cm: float = DEFAULT_MAX_ERR_CM,
                  use_hips: bool = True) -> np.ndarray:
    """Unit vector (x, y) the chest is facing, or ``[nan, nan]``.

    Averages the shoulder line and, if available, the hip line.
    """
    nan = np.array([np.nan, np.nan])
    if not joints:
        return nan
    pairs = [("lShoulder", "rShoulder")] + ([("lHip", "rHip")] if use_hips else [])
    vecs = []
    for left, right in pairs:
        lj, rj = _xy(joints, left, max_err_cm), _xy(joints, right, max_err_cm)
        if lj is None or rj is None:
            continue
        s = lj - rj
        n = np.linalg.norm(s)
        if n > 1e-6:
            vecs.append(np.array([s[1], -s[0]]) / n)
    if not vecs:
        return nan
    v = np.mean(vecs, axis=0)
    n = np.linalg.norm(v)
    return v / n if n > 1e-6 else nan


def head_vector(joints: dict | None, max_err_cm: float = DEFAULT_MAX_ERR_CM) -> np.ndarray:
    """Unit vector (x, y) of the head, from the middle of the ears to the nose."""
    nan = np.array([np.nan, np.nan])
    if not joints:
        return nan
    nose = _xy(joints, "nose", max_err_cm)
    le, re = _xy(joints, "lEar", max_err_cm), _xy(joints, "rEar", max_err_cm)
    if nose is None or le is None or re is None:
        return nan
    v = nose - (le + re) / 2
    n = np.linalg.norm(v)
    return v / n if n > 1e-6 else nan


def mean_direction(vectors) -> np.ndarray:
    """Circular mean of unit vectors (ignores nan rows)."""
    v = np.asarray([x for x in vectors if not np.isnan(x).any()])
    if len(v) == 0:
        return np.array([np.nan, np.nan])
    m = v.mean(axis=0)
    n = np.linalg.norm(m)
    return m / n if n > 1e-6 else np.array([np.nan, np.nan])


def angle_to(vec: np.ndarray, target: np.ndarray) -> float:
    """Unsigned angle in degrees between ``vec`` and ``target`` (0 = same direction)."""
    if np.isnan(vec).any() or np.isnan(target).any():
        return np.nan
    t = target / np.linalg.norm(target)
    return float(np.degrees(np.arccos(np.clip(vec @ t, -1.0, 1.0))))


def orientation_to_goal(facing: np.ndarray, attack_sign: int) -> float:
    """0 deg = chest facing the opponent goal, 180 deg = facing own goal."""
    return angle_to(facing, np.array([attack_sign, 0.0]))


def signed_angle(vec: np.ndarray, target: np.ndarray) -> float:
    """Signed angle in degrees from ``target`` to ``vec`` in the (x, y) plane, in [-180, 180)."""
    if np.isnan(vec).any() or np.isnan(target).any():
        return np.nan
    a = np.degrees(np.arctan2(vec[1], vec[0]) - np.arctan2(target[1], target[0]))
    return float((a + 180) % 360 - 180)


def count_scans(head_to_ball_deg, min_away_deg: float = 60.0, min_frames: int = 3) -> int:
    """Number of scans in a series of head-to-ball angles (one value per frame).

    A scan is an episode where the face turns at least ``min_away_deg`` away from
    the ball for ``min_frames`` consecutive frames or more (3 frames = 0.12 s at
    25 fps). Missing frames end an episode.
    """
    away = np.abs(np.asarray(head_to_ball_deg, dtype=float)) >= min_away_deg
    scans, run = 0, 0
    for a in away:
        run = run + 1 if a else 0
        if run == min_frames:
            scans += 1
    return scans


def head_turn_rate(head_angles_deg, fps: float = 25.0) -> float:
    """Mean absolute head rotation speed (deg/s) over consecutive frames."""
    a = np.asarray(head_angles_deg, dtype=float)
    d = (np.diff(a) + 180) % 360 - 180
    d = d[~np.isnan(d)]
    return float(np.mean(np.abs(d)) * fps) if len(d) else np.nan


def shielding_angle(carrier_xy, ball_xy, opponent_xy) -> float:
    """Angle (deg) at the carrier between the ball and the closest opponent.

    180 = ball on the opposite side of the body from the opponent (body between
    them, the ball is shielded); 0 = ball between carrier and opponent (exposed).
    """
    c = np.asarray(carrier_xy, dtype=float)
    return angle_to(np.asarray(ball_xy, dtype=float) - c, np.asarray(opponent_xy, dtype=float) - c)


def _xyz(joints: dict, name: str, max_err_cm: float) -> np.ndarray | None:
    j = joints.get(name)
    if j is None or j["p90_mae_cm"] > max_err_cm:
        return None
    return np.asarray(j["xyz"], dtype=float)


def knee_flexion(joints: dict | None, max_err_cm: float = 20.0) -> float:
    """Mean knee flexion in degrees (0 = straight leg), both legs averaged.

    Uses the 3D hip-knee-ankle angle; only geometry within the body is needed,
    so the relative ``z`` is fine here.
    """
    if not joints:
        return np.nan
    vals = []
    for s in ("l", "r"):
        hip, knee, ankle = (_xyz(joints, f"{s}{n}", max_err_cm) for n in ("Hip", "Knee", "Ankle"))
        if hip is None or knee is None or ankle is None:
            continue
        u, v = hip - knee, ankle - knee
        cos = u @ v / (np.linalg.norm(u) * np.linalg.norm(v))
        vals.append(180 - np.degrees(np.arccos(np.clip(cos, -1, 1))))
    return float(np.mean(vals)) if vals else np.nan


def trunk_lean(joints: dict | None, max_err_cm: float = 15.0) -> float:
    """Forward/backward lean of the trunk in degrees from vertical (neck over mid-hip)."""
    if not joints:
        return np.nan
    neck, hip = _xyz(joints, "neck", max_err_cm), _xyz(joints, "midHip", max_err_cm)
    if neck is None or hip is None:
        return np.nan
    v = neck - hip
    return float(np.degrees(np.arctan2(np.hypot(v[0], v[1]), v[2])))


def orientation_bin(angle_deg: float) -> str | None:
    if np.isnan(angle_deg):
        return None
    if angle_deg < 60:
        return "forward"
    if angle_deg < 120:
        return "side-on"
    return "backward"

POSE_FPS, TRACK_FPS = 25, 10
PRE_S, POST_S = 3.0, 1.0
JOINTS = ["nose", "neck", "lEye", "rEye", "lEar", "rEar", "lShoulder", "rShoulder", "lElbow", "rElbow",
          "lWrist", "rWrist", "lThumb", "rThumb", "lPinky", "rPinky", "midHip", "lHip", "rHip", "lKnee", "rKnee",
          "lAnkle", "rAnkle", "lHeel", "rHeel", "lBigToe", "rBigToe", "lSmallToe", "rSmallToe"]
N_OPP = 3


# ----------------------------------------------------------------------------------------------- reading
def iter_pose_records(path):
    """Iterate over the frames of the raw JSONL (.jsonl, .jsonl.gz, or a .zip holding a .jsonl)."""
    if path.endswith(".zip"):
        zf = zipfile.ZipFile(path)
        name = next(n for n in zf.namelist() if n.endswith(".jsonl") or n.endswith(".json"))
        fh = io.TextIOWrapper(zf.open(name), encoding="utf-8")
    elif path.endswith(".gz"):
        fh = gzip.open(path, "rt", encoding="utf-8")
    else:
        fh = open(path, encoding="utf-8")
    with fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def load_match(data_dir, match_id):
    """Player possessions of one match (dynamic events) and its players (id, team, role)."""
    base = os.path.join(data_dir, "matches", str(match_id))
    de = pd.read_csv(os.path.join(base, f"{match_id}_dynamic_events.csv"), low_memory=False)
    mj = json.load(open(os.path.join(base, f"{match_id}_match.json"), encoding="utf-8"))
    players = pd.DataFrame([{"player_id": p["id"], "team_id": p["team_id"],
                             "role": (p.get("player_role") or {}).get("acronym")} for p in mj["players"]])
    pp = de[de.event_type == "player_possession"].copy()
    return pp, players


# -------------------------------------------------------------------------------------------- extraction
def _columns():
    cols = ["event_id", "pose_frame", "rel_t", "period", "carrier_id", "cx", "cy", "c_detected", "bx", "by", "bz"]
    cols += [f"{n}_{a}" for n in JOINTS for a in "xyze"]
    cols += [f"o{i}_{a}" for i in range(1, N_OPP + 1) for a in ("id", "x", "y", "d")]
    return cols


def _want_index(possessions, pre_s, post_s):
    want = defaultdict(list)                      # pose_frame -> [(event_id, carrier_id, rel_t)]
    for r in possessions.itertuples():
        f0 = int(round(r.frame_start * POSE_FPS / TRACK_FPS))
        f_lo = int(round((r.frame_start - pre_s * TRACK_FPS) * POSE_FPS / TRACK_FPS))
        f_hi = int(round((r.frame_end + post_s * TRACK_FPS) * POSE_FPS / TRACK_FPS))
        for f in range(f_lo, f_hi + 1):
            want[f].append((r.event_id, int(r.player_id), (f - f0) / POSE_FPS))
    return want


def _to_frame(rows, cols):
    df = pd.DataFrame(rows, columns=cols)
    for c in df.columns[11:]:
        df[c] = pd.to_numeric(df[c], errors="coerce").astype("float32")
    return df


def extract_windows(pose_path, possessions, players, pre_s=PRE_S, post_s=POST_S, max_frames=None):
    """Pose windows of the ball carrier for every possession (streaming read of the raw JSONL).
    One row per (possession, pose frame). Also returns the attacking direction per team and period."""
    team_of = dict(zip(players.player_id, players.team_id))
    gk_ids = set(players.loc[players.role == "GK", "player_id"])
    want = _want_index(possessions, pre_s, post_s)
    cols = _columns(); idx = {c: k for k, c in enumerate(cols)}
    gk_x = defaultdict(list)
    rows = []
    for k, rec in enumerate(iter_pose_records(pose_path)):
        if max_frames and k >= max_frames:
            break
        fr = rec["frame"]; pdata = rec.get("player_data") or []; period = rec.get("period")
        if fr % 25 == 0:
            for p in pdata:
                if p["player_id"] in gk_ids and p.get("x") is not None:
                    gk_x[(team_of.get(p["player_id"]), period)].append(p["x"])
        jobs = want.get(fr)
        if not jobs:
            continue
        by_id = {p["player_id"]: p for p in pdata}
        ball = rec.get("ball_data") or {}
        for event_id, cid, rel_t in jobs:
            c = by_id.get(cid)
            if c is None or c.get("x") is None:
                continue
            row = [np.nan] * len(cols)
            row[0:11] = [event_id, fr, rel_t, period, cid, c["x"], c["y"], bool(c.get("is_detected")),
                         ball.get("x", np.nan), ball.get("y", np.nan), ball.get("z", np.nan)]
            for name, v in (c.get("joints") or {}).items():
                kk = idx.get(f"{name}_x")
                if kk is not None:
                    row[kk:kk + 4] = [v["xyz"][0], v["xyz"][1], v["xyz"][2], v.get("p90_mae_cm", np.nan)]
            tc = team_of.get(cid)
            opp = sorted(((math.hypot(p["x"] - c["x"], p["y"] - c["y"]), p) for p in pdata
                          if p.get("x") is not None and team_of.get(p["player_id"]) not in (None, tc)), key=lambda t: t[0])
            for i, (d, p) in enumerate(opp[:N_OPP], start=1):
                kk = idx[f"o{i}_id"]; row[kk:kk + 4] = [p["player_id"], p["x"], p["y"], d]
            rows.append(row)
    att = pd.DataFrame([{"team_id": t, "period": p, "attack_sign": -float(np.sign(np.mean(xs)))}
                        for (t, p), xs in gk_x.items() if t is not None and len(xs)])
    return _to_frame(rows, cols), att


# ------------------------------------------------------------------------------------------- geometry
def _wrap(a):
    return (np.asarray(a, float) + 180.0) % 360.0 - 180.0


def _heading(dx, dy):
    return np.degrees(np.arctan2(dy, dx))


def _perp_heading(lx, ly, rx, ry):
    """Facing direction of a left-to-right segment (shoulders or hips): the segment rotated by +90 deg."""
    return _heading(-(ry - ly), rx - lx)


def _angle3(ax, ay, az, bx, by, bz, cx, cy, cz):
    """Angle ABC in degrees (3D)."""
    u = np.stack([ax - bx, ay - by, az - bz]); v = np.stack([cx - bx, cy - by, cz - bz])
    num = (u * v).sum(0); den = np.linalg.norm(u, axis=0) * np.linalg.norm(v, axis=0)
    return np.degrees(np.arccos(np.clip(num / den, -1, 1)))


def frame_features(fr, attack, possessions, players, max_err_cm=15.0):
    """Signals per frame. ``attack``: attacking direction (+1 towards increasing x) per team and period."""
    f = fr.copy()
    team_of = dict(zip(players.player_id, players.team_id))
    f["team_id"] = f.carrier_id.map(team_of)
    f = f.merge(attack, on=["team_id", "period"], how="left")
    g = lambda n: f[n].astype(float) if n in f else pd.Series(np.nan, index=f.index)
    trunk_err = pd.concat([g("lShoulder_e"), g("rShoulder_e"), g("lHip_e"), g("rHip_e")], axis=1).max(axis=1)
    f["trunk_ok"] = trunk_err <= max_err_cm
    head_err = pd.concat([g("nose_e"), g("lEar_e"), g("rEar_e")], axis=1).max(axis=1)
    f["head_ok"] = head_err <= max_err_cm

    hip_h = _perp_heading(g("lHip_x"), g("lHip_y"), g("rHip_x"), g("rHip_y"))
    sh_h = _perp_heading(g("lShoulder_x"), g("lShoulder_y"), g("rShoulder_x"), g("rShoulder_y"))
    f["hip_heading"], f["shoulder_heading"] = hip_h, sh_h
    f["torso_twist"] = _wrap(sh_h - hip_h)
    goal_h = np.where(f.attack_sign.fillna(1) > 0, 0.0, 180.0)
    f["orient_goal"] = np.abs(_wrap(hip_h - goal_h))                           # 0 = face au but adverse
    to_opp = _heading(g("o1_x") - g("cx"), g("o1_y") - g("cy"))
    f["orient_presser"] = np.abs(_wrap(hip_h - to_opp))                        # 180 = dos au presseur
    f["presser_dist"] = g("o1_d")
    # Head: ears -> nose direction; gap with the direction of the ball
    emx, emy = (g("lEar_x") + g("rEar_x")) / 2, (g("lEar_y") + g("rEar_y")) / 2
    head_h = _heading(g("nose_x") - emx, g("nose_y") - emy)
    f["head_heading"] = head_h
    to_ball = _heading(g("bx") - g("cx"), g("by") - g("cy"))
    f["head_ball"] = np.abs(_wrap(head_h - to_ball))
    f["head_goal"] = np.abs(_wrap(head_h - goal_h))
    f["head_down"] = (g("lEar_z") + g("rEar_z")) / 2 - g("nose_z")             # > 0: nose below the ears
    # Trunk: lean (3D) and its direction relative to the presser
    lx, ly, lz = g("neck_x") - g("midHip_x"), g("neck_y") - g("midHip_y"), g("neck_z") - g("midHip_z")
    horiz = np.hypot(lx, ly)
    f["trunk_lean"] = np.degrees(np.arctan2(horiz, lz))
    ux, uy = (g("o1_x") - g("cx")), (g("o1_y") - g("cy"))
    un = np.hypot(ux, uy)
    f["lean_to_presser"] = (lx * ux + ly * uy) / (un + 1e-9)                   # m, > 0: leaning towards the presser
    hr = np.radians(hip_h)
    f["lean_fwd"] = lx * np.cos(hr) + ly * np.sin(hr)                         # m, > 0: leaning towards the front of the body
    f["lean_side"] = np.abs(-lx * np.sin(hr) + ly * np.cos(hr))               # m, sideways lean
    # Jambes
    kl = _angle3(g("lHip_x"), g("lHip_y"), g("lHip_z"), g("lKnee_x"), g("lKnee_y"), g("lKnee_z"), g("lAnkle_x"), g("lAnkle_y"), g("lAnkle_z"))
    kr = _angle3(g("rHip_x"), g("rHip_y"), g("rHip_z"), g("rKnee_x"), g("rKnee_y"), g("rKnee_z"), g("rAnkle_x"), g("rAnkle_y"), g("rAnkle_z"))
    f["knee_flex"] = 180 - np.fmax(kl, kr)                                     # flexion of the support leg (the less bent one)
    leg = (np.hypot(np.hypot(g("lHip_x") - g("lKnee_x"), g("lHip_y") - g("lKnee_y")), g("lHip_z") - g("lKnee_z"))
           + np.hypot(np.hypot(g("lKnee_x") - g("lAnkle_x"), g("lKnee_y") - g("lAnkle_y")), g("lKnee_z") - g("lAnkle_z")))
    f["crouch"] = (g("midHip_z") - (g("lAnkle_z") + g("rAnkle_z")) / 2) / leg  # hip height / leg length
    f["stance_width"] = np.hypot(g("lAnkle_x") - g("rAnkle_x"), g("lAnkle_y") - g("rAnkle_y")) / leg
    # Arm on the presser side ("shielding arm")
    arm = []
    for s in ("l", "r"):
        ax, ay = g(f"{s}Wrist_x") - g(f"{s}Shoulder_x"), g(f"{s}Wrist_y") - g(f"{s}Shoulder_y")
        arm.append((ax * ux + ay * uy) / (un + 1e-9))
    f["arm_to_presser"] = np.fmax(arm[0], arm[1])
    f["arm_span"] = np.hypot(g("lWrist_x") - g("rWrist_x"), g("lWrist_y") - g("rWrist_y")) / leg
    # Protection : angle ballon – bassin – presseur (180 = corps entre ballon et presseur)
    hx, hy = g("midHip_x"), g("midHip_y")
    bvx, bvy = g("bx") - hx, g("by") - hy
    pvx, pvy = g("o1_x") - hx, g("o1_y") - hy
    bn, pn = np.hypot(bvx, bvy), np.hypot(pvx, pvy)
    shield = np.degrees(np.arccos(np.clip((bvx * pvx + bvy * pvy) / (bn * pn + 1e-9), -1, 1)))
    f["shield_angle"] = np.where(bn > 0.15, shield, np.nan)
    feet = ["lAnkle", "rAnkle", "lBigToe", "rBigToe"]
    dist = np.stack([np.hypot(g(f"{p}_x") - g("bx"), g(f"{p}_y") - g("by")) for p in feet])
    f["ball_foot_dist"] = np.nanmin(np.where(np.isnan(dist), np.inf, dist), axis=0)
    f.loc[np.isinf(f.ball_foot_dist), "ball_foot_dist"] = np.nan
    f["l_foot_ball"] = np.fmin(dist[0], dist[2]); f["r_foot_ball"] = np.fmin(dist[1], dist[3])
    # Quality masking
    trunk_cols = ["hip_heading", "shoulder_heading", "torso_twist", "orient_goal", "orient_presser", "trunk_lean",
                  "lean_to_presser", "lean_fwd", "lean_side", "knee_flex", "crouch", "stance_width", "arm_to_presser", "arm_span", "shield_angle"]
    f.loc[~f.trunk_ok, trunk_cols] = np.nan
    f.loc[~f.head_ok, ["head_heading", "head_ball", "head_goal", "head_down"]] = np.nan
    return f


def _episodes(mask, min_len):
    """Number of runs of True lasting at least min_len frames, and the end index of the last one."""
    n, run, last_end = 0, 0, None
    for i, m in enumerate(mask):
        if m:
            run += 1
            if run == min_len:
                n += 1
            if run >= min_len:
                last_end = i
        else:
            run = 0
    return n, last_end


def _unwrap_deg(a):
    a = np.asarray(a, float)
    ok = ~np.isnan(a)
    out = np.full_like(a, np.nan)
    if ok.sum() > 1:
        out[ok] = np.degrees(np.unwrap(np.radians(a[ok])))
    return out


def possession_features(ff, possessions, scan_deg=60.0, scan_min_s=0.12):
    """Aggregate frames into signals per possession (before, at and during the reception)."""
    out = []
    dur = dict(zip(possessions.event_id, (possessions.frame_end - possessions.frame_start) / TRACK_FPS))
    min_len = max(1, int(round(scan_min_s * POSE_FPS)))
    for eid, w in ff.groupby("event_id", sort=False):
        w = w.sort_values("rel_t")
        d = dur.get(eid, np.nan)
        pre = w[(w.rel_t >= -PRE_S) & (w.rel_t < 0)]
        at = w[(w.rel_t >= -0.2) & (w.rel_t <= 0.2)]
        during = w[(w.rel_t >= 0) & (w.rel_t <= max(d, 0))]
        last1 = w[(w.rel_t >= -1.0) & (w.rel_t < 0)]
        r = {"event_id": eid, "pose_cov_pre": pre.head_ball.notna().mean() if len(pre) else 0.0,
             "pose_cov_at": at.hip_heading.notna().mean() if len(at) else 0.0}
        hb = pre.head_ball.values
        if len(hb) and np.isfinite(hb).sum() >= 0.5 * PRE_S * POSE_FPS:
            n, last = _episodes(np.nan_to_num(hb, nan=0) > scan_deg, min_len)
            r["n_scans"] = n
            r["last_scan_age"] = (-pre.rel_t.values[last]) if last is not None else PRE_S
            r["scan_amplitude"] = np.nanpercentile(hb, 90)
            r["head_goal_pre"] = np.nanmean(pre.head_goal.values)
        if len(last1) and last1.head_down.notna().any():
            r["head_down_last1s"] = np.nanmean(last1.head_down.values)
            hh = _unwrap_deg(last1.hip_heading.values)
            if np.isfinite(hh).sum() > 5:
                r["hip_turn_last1s"] = np.nanmax(hh) - np.nanmin(hh)
        for c in ["orient_goal", "orient_presser", "torso_twist", "trunk_lean", "lean_to_presser", "lean_fwd", "lean_side", "knee_flex", "crouch",
                  "stance_width", "arm_to_presser", "arm_span", "shield_angle", "head_ball", "presser_dist"]:
            r[f"{c}_t0"] = np.nanmean(at[c].values) if len(at) and at[c].notna().any() else np.nan
        r["ball_foot_dist_t0"] = np.nanmin(at.ball_foot_dist.values) if len(at) and at.ball_foot_dist.notna().any() else np.nan
        r["torso_twist_t0"] = np.abs(r["torso_twist_t0"]) if np.isfinite(r.get("torso_twist_t0", np.nan)) else np.nan
        if len(during) >= 3:
            for c in ["shield_angle", "crouch", "arm_to_presser", "stance_width", "orient_goal"]:
                r[f"{c}_during"] = np.nanmean(during[c].values) if during[c].notna().any() else np.nan
            hh = _unwrap_deg(during.hip_heading.values)
            if np.isfinite(hh).sum() > 3:
                r["hip_turn_during"] = np.nanmax(hh) - np.nanmin(hh)
        # Opening: when the hips turn to face the goal (< 90 deg) between -1 s and +1 s
        win = w[(w.rel_t >= -1) & (w.rel_t <= 1)]
        opened = win[win.orient_goal < 90]
        r["open_time"] = opened.rel_t.iloc[0] if len(opened) else np.nan
        # Receiving foot: the foot closest to the ball at t0; back foot = the one further along the pass
        inc = w[(w.rel_t >= -0.6) & (w.rel_t <= -0.1)].dropna(subset=["bx", "by"])
        if len(at) and len(inc) >= 3:
            vx, vy = inc.bx.values[-1] - inc.bx.values[0], inc.by.values[-1] - inc.by.values[0]
            vn = math.hypot(vx, vy)
            a0 = at.iloc[len(at) // 2]
            if vn > 0.5 and np.isfinite([a0.get("lAnkle_x", np.nan), a0.get("rAnkle_x", np.nan)]).all():
                pl = (a0["lAnkle_x"] * vx + a0["lAnkle_y"] * vy) / vn
                pr = (a0["rAnkle_x"] * vx + a0["rAnkle_y"] * vy) / vn
                back = "l" if pl > pr else "r"
                lf, rf = np.nanmin(at.l_foot_ball.values), np.nanmin(at.r_foot_ball.values)
                if np.isfinite([lf, rf]).all():
                    recv = "l" if lf < rf else "r"
                    r["back_foot_reception"] = float(recv == back)
                    r["pass_speed_in"] = vn / max(inc.rel_t.values[-1] - inc.rel_t.values[0], 1e-3)
        # Carrier speed at the reception (interpolated tracking)
        sp = w[(w.rel_t >= -0.4) & (w.rel_t <= 0.4)]
        if len(sp) >= 5:
            r["carrier_speed_t0"] = np.hypot(np.diff(sp.cx.values), np.diff(sp.cy.values)).mean() * POSE_FPS
        o = w[(w.rel_t >= -0.6) & (w.rel_t <= 0)].dropna(subset=["o1_d"])
        if len(o) >= 5:
            r["presser_closing"] = -(o.o1_d.values[-1] - o.o1_d.values[0]) / (o.rel_t.values[-1] - o.rel_t.values[0] + 1e-9)
        # Presser behind at t0: angle between the facing direction (hips) and the presser
        r["presser_behind"] = float(r["orient_presser_t0"] > 120) if np.isfinite(r.get("orient_presser_t0", np.nan)) else np.nan
        out.append(r)
    return pd.DataFrame(out)


SIGNALS = {
    # name: (label, family, moment)
    "n_scans": ("Scans (3 s before)", "Head", "before"),
    "last_scan_age": ("Age of last scan", "Head", "before"),
    "scan_amplitude": ("Head rotation amplitude", "Head", "before"),
    "head_down_last1s": ("Head down (last second)", "Head", "before"),
    "hip_turn_last1s": ("Hip rotation (last second)", "Trunk", "before"),
    "orient_goal_t0": ("Hips to opponent goal", "Trunk", "reception"),
    "orient_presser_t0": ("Hips to presser", "Trunk", "reception"),
    "torso_twist_t0": ("Shoulder-hip twist", "Trunk", "reception"),
    "trunk_lean_t0": ("Trunk lean", "Trunk", "reception"),
    "lean_to_presser_t0": ("Trunk lean towards presser", "Trunk", "reception"),
    "lean_fwd_t0": ("Trunk lean forward", "Trunk", "reception"),
    "lean_side_t0": ("Trunk lean sideways", "Trunk", "reception"),
    "knee_flex_t0": ("Support knee flexion", "Legs", "reception"),
    "crouch_t0": ("Hip height", "Legs", "reception"),
    "stance_width_t0": ("Stance width", "Legs", "reception"),
    "back_foot_reception": ("Back-foot reception", "Legs", "reception"),
    "arm_to_presser_t0": ("Arm towards presser", "Arms", "reception"),
    "arm_span_t0": ("Arm span", "Arms", "reception"),
    "shield_angle_t0": ("Body between ball and presser", "Shielding", "reception"),
    "ball_foot_dist_t0": ("Ball to foot distance", "Shielding", "reception"),
    "shield_angle_during": ("Shielding during possession", "Shielding", "during"),
    "crouch_during": ("Hip height (during)", "Legs", "during"),
    "arm_to_presser_during": ("Arm towards presser (during)", "Arms", "during"),
    "hip_turn_during": ("Hip rotation (during)", "Trunk", "during"),
    "open_time": ("When the body opens", "Trunk", "timing"),
}


def extract_from_compact(path, possessions, players, gk_x=None, pre_s=PRE_S, post_s=POST_S):
    """Same output as ``extract_windows``, from a pre-filtered file (pw_<match>_partNN.jsonl.gz)."""
    want = _want_index(possessions, pre_s, post_s)
    cols = _columns(); idx = {c: k for k, c in enumerate(cols)}
    rows = []
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            jobs = want.get(rec["f"])
            if not jobs:
                continue
            for event_id, cid, rel_t in jobs:
                c = rec["c"].get(str(cid))
                if c is None:
                    continue
                row = [np.nan] * len(cols)
                row[0:11] = [event_id, rec["f"], rel_t, rec["p"], cid, c["x"], c["y"], bool(c.get("det"))] + \
                            [np.nan if v is None else v for v in rec["b"]]
                for name, v in c["j"].items():
                    kk = idx.get(f"{name}_x")
                    if kk is not None:
                        row[kk:kk + 4] = [v[0], v[1], v[2], np.nan if v[3] < 0 else v[3]]
                for i, o in enumerate(c["o"][:N_OPP], start=1):
                    kk = idx[f"o{i}_id"]; row[kk:kk + 4] = o
                rows.append(row)
    att = pd.DataFrame(columns=["team_id", "period", "attack_sign"])
    if gk_x:
        att = pd.DataFrame([{"team_id": int(k.split("|")[0]), "period": int(k.split("|")[1]), "attack_sign": -float(np.sign(v))}
                            for k, v in gk_x.items()])
    return _to_frame(rows, cols), att


# ------------------------------------------------------------------------------------------ input / output
def save_table(df, stem, **kw):
    """Parquet if pyarrow is installed, else a compressed pickle (native pandas). Returns the path written."""
    try:
        import pyarrow  # noqa: F401
        path = f"{stem}.parquet"; df.to_parquet(path, index=False, **kw)
    except ImportError:
        path = f"{stem}.pkl.gz"; df.to_pickle(path)
    return path


def load_table(stem, columns=None):
    """Read a table written by ``save_table`` (parquet, or the compressed pickle fallback)."""
    stem = str(stem)
    if os.path.exists(f"{stem}.parquet"):
        try:
            return pd.read_parquet(f"{stem}.parquet", columns=columns)
        except ImportError:
            pass
    df = pd.read_pickle(f"{stem}.pkl.gz")
    return df[columns] if columns else df


# ------------------------------------------------------------------------------- mechanism signals (notebook 09)


# The 10 mechanism signals of ``deep_features`` (notebook 09), same format as SIGNALS: 25 + 10 = the 35 signals.
MECHANISMS = {
    "lean_min_late": ("Minimum lean just before t0", "Trunk", "before"),
    "com_forward": ("Centre of mass ahead of the feet", "Trunk", "reception"),
    "com_to_presser": ("Centre of mass towards presser", "Trunk", "reception"),
    "stagger_presser": ("Feet staggered along presser axis", "Legs", "reception"),
    "approach_ball": ("Moving to the ball (speed towards it)", "Legs", "before"),
    "decel": ("Braking before reception", "Legs", "before"),
    "speed_pre": ("Speed before reception", "Legs", "before"),
    "head_body_offset": ("Head turned away from hips", "Head", "reception"),
    "touch_dist": ("Ball far from foot after control", "Shielding", "during"),
    "ball_toward_presser": ("Ball on the presser side", "Shielding", "during"),
}
ALL_SIGNALS = {**SIGNALS, **MECHANISMS}

def deep_features(ff, possessions):
    """Mechanism signals per possession (notebook 09): trunk change, approach to the ball, braking, touch, bracing."""
    dur = dict(zip(zip(possessions.match_id, possessions.event_id), (possessions.frame_end - possessions.frame_start) / 10))
    ff = ff.sort_values(["match_id", "event_id", "rel_t"]).copy()
    g = ff.groupby(["match_id", "event_id"], sort=False)
    ff["vx"] = g.cx.diff() * 25; ff["vy"] = g.cy.diff() * 25
    # light smoothing of the speed (5 frames)
    ff["vx"] = g.vx.transform(lambda s: s.rolling(5, center=True, min_periods=2).mean())
    ff["vy"] = g.vy.transform(lambda s: s.rolling(5, center=True, min_periods=2).mean())
    rows = []
    for (m, e), w in g:
        w = ff.loc[w.index]
        r = {"match_id": m, "event_id": e}
        d = dur.get((m, e), 0)
        t = w.rel_t.values
        def win(a, b): return w[(t >= a) & (t <= b)]
        pre = win(-0.8, -0.4); at = win(-0.2, 0.2); late = win(-0.3, 0.1)
        if pre.trunk_lean.notna().any() and at.trunk_lean.notna().any():
            r["lean_delta"] = np.nanmean(at.trunk_lean) - np.nanmean(pre.trunk_lean)        # < 0: the trunk straightens
            r["lean_min_late"] = np.nanmin(late.trunk_lean)
        # moving to the ball: carrier speed towards the ball over the last half second
        a = win(-0.5, 0.0).dropna(subset=["vx", "bx"])
        if len(a) >= 5:
            ux, uy = a.bx - a.cx, a.by - a.cy; n = np.hypot(ux, uy) + 1e-9
            r["approach_ball"] = np.nanmean((a.vx * ux + a.vy * uy) / n)
            r["speed_pre"] = np.nanmean(np.hypot(a.vx, a.vy))
        s0 = win(-0.1, 0.2).dropna(subset=["vx"]); s1 = win(-0.7, -0.3).dropna(subset=["vx"])
        if len(s0) >= 3 and len(s1) >= 3:
            r["decel"] = np.nanmean(np.hypot(s1.vx, s1.vy)) - np.nanmean(np.hypot(s0.vx, s0.vy))   # > 0: the carrier brakes
        # after the control (possessions of at least 0.6 s): long touch, ball away from the presser
        if d >= 0.6:
            post = win(0.2, 0.6).dropna(subset=["bx", "midHip_x", "o1_x"])
            if len(post) >= 4:
                r["touch_dist"] = np.nanmedian(post.ball_foot_dist)
                px, py = post.o1_x - post.midHip_x, post.o1_y - post.midHip_y; pn = np.hypot(px, py) + 1e-9
                r["ball_toward_presser"] = np.nanmedian(((post.bx - post.midHip_x) * px + (post.by - post.midHip_y) * py) / pn)
        # head turned away: head vs hips at the reception
        if at.head_heading.notna().any() and at.hip_heading.notna().any():
            r["head_body_offset"] = np.nanmean(np.abs(_wrap(at.head_heading - at.hip_heading)))
        # centre of mass ahead of the feet, towards the presser ("bracing")
        b = at.dropna(subset=["midHip_x", "lAnkle_x", "rAnkle_x", "o1_x"])
        if len(b):
            mx, my = (b.lAnkle_x + b.rAnkle_x) / 2, (b.lAnkle_y + b.rAnkle_y) / 2
            px, py = b.o1_x - b.cx, b.o1_y - b.cy; pn = np.hypot(px, py) + 1e-9
            r["com_to_presser"] = np.nanmean(((b.midHip_x - mx) * px + (b.midHip_y - my) * py) / pn)
            hx = np.radians(b.hip_heading)
            r["com_forward"] = np.nanmean((b.midHip_x - mx) * np.cos(hx) + (b.midHip_y - my) * np.sin(hx))
            # feet staggered towards the presser (one foot ahead of the other along the presser axis)
            r["stagger_presser"] = np.nanmean(np.abs(((b.lAnkle_x - b.rAnkle_x) * px + (b.lAnkle_y - b.rAnkle_y) * py) / pn))
        rows.append(r)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------ whole pipeline
MATCHES = [1925299, 1996435]


def find_pose_file(pose_dir, match_id):
    """Raw pose file of a match in ``pose_dir`` (searched recursively): .jsonl.gz, .jsonl.zip, .zip or .jsonl."""
    for pat in [f"*{match_id}*.jsonl.gz", f"*{match_id}*.jsonl.zip", f"*{match_id}*.zip", f"*{match_id}*.jsonl"]:
        hits = glob.glob(os.path.join(pose_dir, "**", pat), recursive=True)
        if hits:
            return hits[0]
    raise FileNotFoundError(f"No pose file for {match_id} in {pose_dir}")


def extract_match(data_dir, pose_dir, match_id, max_frames=None):
    """Possession-level and frame-level pose signals of one match: (possessions, frames)."""
    pp, players = load_match(data_dir, match_id)
    fr, att = extract_windows(find_pose_file(pose_dir, match_id), pp, players, max_frames=max_frames)
    ff = frame_features(fr, att, pp, players)
    pf = possession_features(ff, pp)
    pf.insert(0, "match_id", match_id); ff.insert(0, "match_id", match_id)
    return pf, ff


def extract_all(data_dir="data/skillcorner", pose_dir="data/bodypose", out="data/derived", matches=MATCHES,
                max_frames=None, verbose=True):
    """Extract every match and write ``pose_possessions`` and ``pose_frames`` in ``out``. Returns both paths."""
    os.makedirs(out, exist_ok=True)
    poss, frames = [], []
    for m in matches:
        t = time.time()
        pf, ff = extract_match(data_dir, pose_dir, m, max_frames=max_frames)
        poss.append(pf); frames.append(ff)
        if verbose:
            print(f"{m}: {len(pf)} possessions, {len(ff):,} frames, {time.time() - t:.0f} s")
    ff = pd.concat(frames)
    ff = ff[[c for c in ff.columns if not c.endswith("_e")]]   # per-joint errors: already used for filtering
    return (save_table(pd.concat(poss), os.path.join(out, "pose_possessions")),
            save_table(ff, os.path.join(out, "pose_frames")))
