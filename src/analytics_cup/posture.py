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


def orientation_bin(angle_deg: float) -> str | None:
    if np.isnan(angle_deg):
        return None
    if angle_deg < 60:
        return "forward"
    if angle_deg < 120:
        return "side-on"
    return "backward"
