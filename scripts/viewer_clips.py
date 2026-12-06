"""Read the per-possession clips written by make_viewer.py, for the scripts that draw from them.

    from viewer_clips import J, BONES, load_clip, carrier_measures
    meta, frames = load_clip("1925299-8_391")

``meta`` is the possession row of index.json (pressure, exp, kept, ...) plus t_contact; ``frames`` is a list of
(t, ball, players) with ball = (x, y, z) or None and players = [(role, x, y, joints)], role 0 = carrier,
1 = teammate, 2 = opponent, joints an array (23, 3) in metres or None. Same frame as the viewer: centred on the
carrier at the possession start, +x towards the opponent goal.
"""
from __future__ import annotations

import base64
import functools
import json
import os

import numpy as np

VIEWER = "data/derived/viewer"
J = ["nose", "lEye", "rEye", "lEar", "rEar", "neck", "lShoulder", "rShoulder", "lElbow", "rElbow", "lWrist", "rWrist",
     "midHip", "lHip", "rHip", "lKnee", "rKnee", "lAnkle", "rAnkle", "lHeel", "rHeel", "lBigToe", "rBigToe"]
IDX = {n: k for k, n in enumerate(J)}
BONES = [("neck", "nose"), ("neck", "lShoulder"), ("neck", "rShoulder"), ("lShoulder", "lElbow"), ("lElbow", "lWrist"),
         ("rShoulder", "rElbow"), ("rElbow", "rWrist"), ("neck", "midHip"), ("midHip", "lHip"), ("midHip", "rHip"),
         ("lShoulder", "lHip"), ("rShoulder", "rHip"), ("lHip", "lKnee"), ("lKnee", "lAnkle"), ("rHip", "rKnee"),
         ("rKnee", "rAnkle"), ("lAnkle", "lBigToe"), ("rAnkle", "rBigToe")]


@functools.lru_cache(maxsize=4)
def _index(viewer: str) -> dict:
    rows = json.load(open(os.path.join(viewer, "data", "index.json"), encoding="utf-8"))["possessions"]
    return {r["id"]: r for r in rows}


def load_clip(cid: str, viewer: str = VIEWER):
    """Possession row and decoded frames of one clip."""
    c = json.load(open(os.path.join(viewer, "data", "clips", f"{cid}.json"), encoding="utf-8"))
    raw = np.frombuffer(base64.b64decode(c["joints"]), dtype="<i2") if c["joints"] else np.empty(0, "<i2")
    n, off, frames = len(J) * 3, 0, []
    for t, bx, by, bz, pls, *_ in c["frames"]:
        players = []
        for _pid, role, has, x, y in pls:
            jt = None
            if has:
                a = raw[off:off + n].astype(float); off += n
                a[a == -32768] = np.nan
                jt = (a / 100).reshape(-1, 3)
            players.append((role, x / 100, y / 100, jt))
        ball = None if bx is None else (bx / 100, by / 100, 0.11 if bz is None else bz / 100)
        frames.append((t, ball, players))
    meta = dict(_index(viewer).get(cid, {"id": cid}), t_contact=c["t_contact"])
    return meta, frames


def carrier_measures(players) -> dict:
    """Trunk lean (deg), hips to opponent goal (deg, 0 = open) and arm span (/ leg length) of the carrier,
    with the viewer's definitions."""
    jt = next((p[3] for p in players if p[0] == 0 and p[3] is not None), None)
    if jt is None:
        return {}
    g = lambda n: jt[IDX[n]] if np.isfinite(jt[IDX[n]]).all() else None
    m, nk, mh, lh, rh = {}, g("neck"), g("midHip"), g("lHip"), g("rHip")
    if nk is not None and mh is not None:
        v = nk - mh; m["lean"] = float(np.degrees(np.arctan2(np.hypot(v[0], v[1]), v[2])))
    if lh is not None and rh is not None:
        m["orient"] = float(abs(np.degrees(np.arctan2(rh[0] - lh[0], -(rh[1] - lh[1])))))
    lw, rw, lk, la = g("lWrist"), g("rWrist"), g("lKnee"), g("lAnkle")
    if all(x is not None for x in (lw, rw, lh, lk, la)):
        m["span"] = float(np.hypot(*(lw[:2] - rw[:2])) / (np.linalg.norm(lh - lk) + np.linalg.norm(lk - la)))
    return m
