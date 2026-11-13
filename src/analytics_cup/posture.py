"""Posture features from SkillCorner body pose.

Coordinates are in metres, x along the pitch, y across it. ``z`` is relative to
the player's centroid, so only geometry within the body is used here.

Facing direction
----------------
With ``s = lShoulder - rShoulder`` in the (x, y) plane, the chest faces
``f = (s_y, -s_x)``. On match 1925299 this agrees with the nose-minus-neck
direction for 99.9 % of player-frames, so the sign convention holds.
"""

from __future__ import annotations

import numpy as np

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
