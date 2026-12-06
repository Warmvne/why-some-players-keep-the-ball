"""The body pose viewer: export one 3D clip per possession, build the page, serve it, and read the clips back.

    from analytics_cup import viewer
    viewer.build(["--serve"])                       # = uv run python scripts/build_viewer.py --serve
    meta, frames = viewer.load_clip("1925299-8_391")  # read one exported clip

``build`` needs the open data and the pose files (``scripts/download_data.py``) and the pose extraction
(``scripts/run_extraction.py``). It writes data/derived/viewer/ (index.html + data/), never committed: it holds
SkillCorner data. Reading the raw pose files takes a few minutes per match.

Clips (``export_clips``): 3 s before the possession start to 1.5 s after its end, 25 frames per second, every
player within 9 m of the ball carrier, centred on the carrier at the possession start, +x towards the opponent goal.
``load_clip`` returns the possession row of index.json (plus t_contact) and a list of (t, ball, players), with
players = [(role, x, y, joints)], role 0 = carrier, 1 = teammate, 2 = opponent, joints (23, 3) in metres or None.
"""
from __future__ import annotations

import argparse
import base64
import functools
import http.server
import json
import math
import os
import shutil
import socketserver
import webbrowser

import numpy as np
import pandas as pd
from scipy.signal import medfilt, savgol_filter

from analytics_cup import analysis as an
from analytics_cup.signals import find_pose_file, iter_pose_records, load_match

TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "viewer_template.html")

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


# --- Export of the clips (from the raw pose files) ---

FEET = [J.index(n) for n in ["lAnkle", "rAnkle", "lHeel", "rHeel", "lBigToe", "rBigToe"]]
RADIUS = 9.0                   # players kept around the carrier (m)
BEFORE, AFTER = 30, 15         # clip margins, in event frames (10 fps): 3 s before the start, 1.5 s after the end
MED, SG = 5, 7                 # joints: rolling median, then Savitzky-Golay (order 2), in frames
BALL_SG = 9                    # ball smoothing window (frames, order 2)
JUMP_DEG = 15.0                # trunk jump between two frames flagged as suspect
CONTACT = (-0.2, 1.0)          # window (s) searched for the estimated contact
NECK, MIDHIP = J.index("neck"), J.index("midHip")


def smooth(track):
    """Rolling median then Savitzky-Golay along time, joint by joint; gaps stay gaps."""
    out = track.copy()
    for k in range(track.shape[1]):
        for d in range(3):
            v = track[:, k, d]; ok = ~np.isnan(v)
            if ok.sum() >= SG:
                w = medfilt(np.interp(np.arange(len(v)), np.flatnonzero(ok), v[ok]), MED)
                out[:, k, d] = np.where(ok, savgol_filter(w, SG, 2), np.nan)
    return out


def trunk_angle(arr):
    v = arr[NECK] - arr[MIDHIP]
    return np.degrees(np.arctan2(np.hypot(v[0], v[1]), v[2]))


def finish_clip(c, out_dir):
    """Smooth, find the estimated contact, encode and write one clip. ``c`` holds the raw frames of a possession."""
    pid, sign, f0, seq = c["pid"], c["sign"], c["f0"], c["seq"]
    ref = min(seq, key=lambda s: abs(s[0] - f0))
    cpl = next((p for p in ref[2] if p[0] == pid), None)
    if cpl is None:
        return False
    ox, oy = cpl[2], cpl[3]
    tr = lambda x, y: (sign * (x - ox), sign * (y - oy))
    rows, bdet = [], []
    for fnum, ball, pls in seq:
        bx, by = tr(ball[0], ball[1]) if ball[0] is not None else (None, None)
        fp = []
        for p_id, team, x, y, jj in pls:
            role = 0 if p_id == pid else (1 if team == c["team"] else 2)
            px, py = tr(x, y); arr = None
            if len(jj) >= 15:
                arr = np.full((len(J), 3), np.nan)
                for k, n in enumerate(J):
                    if n in jj:
                        jx, jy = tr(jj[n][0], jj[n][1]); arr[k] = [jx, jy, jj[n][2]]
            fp.append([int(p_id), role, px, py, arr])
        rows.append([round((fnum - f0) / 25, 3), bx, by, ball[2], fp, 0]); bdet.append(1 if ball[3] else 0)
    # ball: 10 fps tracking interpolated to 25 fps by SkillCorner (kinks every 2-3 frames); smooth the kinks,
    # keep the detection flag (an undetected ball is an estimate, drawn dashed by the viewer)
    bxyz = np.array([[np.nan if v is None else v for v in r[1:4]] for r in rows], float)
    ok = ~np.isnan(bxyz[:, 0])
    if ok.sum() >= BALL_SG:
        for k in range(3):
            v = bxyz[:, k]
            if np.isnan(v[ok]).any():
                continue
            filled = np.interp(np.arange(len(v)), np.flatnonzero(ok), v[ok])
            bxyz[:, k] = np.where(ok, savgol_filter(filled, BALL_SG, 2), np.nan)
        for r, (x_, y_, z_) in zip(rows, bxyz):
            if r[1] is not None:
                r[1], r[2] = float(x_), float(y_)
                r[3] = None if np.isnan(z_) else max(float(z_), 0.11)
    # joints smoothed player by player over the clip; trunk jumps of the carrier flagged before smoothing
    for p_id in {p[0] for r in rows for p in r[4] if p[4] is not None}:
        idx = [(i, j) for i, r in enumerate(rows) for j, p in enumerate(r[4]) if p[0] == p_id and p[4] is not None]
        track = np.stack([rows[i][4][j][4] for i, j in idx])
        if p_id == pid:
            ang = np.array([trunk_angle(x) for x in track])
            for (i, _), jf in zip(idx, np.r_[False, np.abs(np.diff(ang)) > JUMP_DEG]):
                rows[i][5] = int(jf)
        for (i, j), arr in zip(idx, smooth(track)):
            rows[i][4][j][4] = arr
    # estimated contact: detected ball closest to the carrier's feet, -0.2 to +1.0 s around the start
    best = (np.inf, None)
    for r, det in zip(rows, bdet):
        me = next((p for p in r[4] if p[0] == pid and p[4] is not None), None)
        if me is None or r[1] is None or not det or not CONTACT[0] <= r[0] <= CONTACT[1]:
            continue
        d = np.nanmin(np.hypot(me[4][FEET, 0] - r[1], me[4][FEET, 1] - r[2]))
        if d < best[0]:
            best = (d, r[0])
    frames, flat = [], []
    for r, det in zip(rows, bdet):
        t, bx, by, bz, fp, jump = r
        enc = []
        for p_id, role, px, py, arr in fp:
            enc.append([p_id, role, int(arr is not None), round(px * 100), round(py * 100)])
            if arr is not None:
                arr = arr.copy(); fz = arr[FEET, 2]; fz = fz[~np.isnan(fz)]
                if len(fz):
                    arr[:, 2] -= max(min(fz.min(), 0.4), -0.3)     # feet on the ground
                flat.append(np.where(np.isnan(arr), -32768, np.round(arr * 100)).astype("<i2").ravel())
        frames.append([t, None if bx is None else round(bx * 100), None if by is None else round(by * 100),
                       None if bz is None else round(bz * 100), enc, jump, det])
    around = [f[6] for f in frames if abs(f[0] - (best[1] or 0)) <= 0.5]
    clip = {"id": c["id"], "t_contact": best[1], "contact_dist": None if best[1] is None else round(float(best[0]), 2),
            "ball_detected": round(float(np.mean(around or [0])), 2), "suspect_frames": int(sum(f[5] for f in frames)),
            "pitch": {"ox": round(float(ox), 2), "oy": round(float(oy), 2), "sign": int(sign)},
            "frames": frames, "joints": base64.b64encode(np.concatenate(flat).tobytes()).decode() if flat else ""}
    with open(os.path.join(out_dir, f"{c['id']}.json"), "w", encoding="utf-8") as fh:
        json.dump(clip, fh, separators=(",", ":"))
    return {"id": c["id"], "t_contact": best[1], "contact_dist": clip["contact_dist"], "ball_detected": clip["ball_detected"],
            "suspect_frames": clip["suspect_frames"]}


def export_match(m, poss, data_dir, pose_dir, out_dir, sign_of):
    """Stream the pose file of match ``m`` once and write a clip for each possession in ``poss`` (event ids)."""
    pp, players = load_match(data_dir, m)
    team_of = dict(zip(players.player_id, players.team_id))
    pp = pp[pp.event_id.isin(poss) & pp.event_id.map(lambda e: (m, e) in sign_of)].copy()
    pp["fs"] = ((pp.frame_start - BEFORE) * 2.5).round().astype(int)
    pp["fe"] = ((pp.frame_end + AFTER) * 2.5).round().astype(int)
    todo = pp.sort_values("fs").to_dict("records")
    active, k, done = {}, 0, []
    for rec in iter_pose_records(find_pose_file(pose_dir, m)):
        f = rec["frame"]
        while k < len(todo) and todo[k]["fs"] <= f:
            e = todo[k]; pid = int(e["player_id"])
            active[e["event_id"]] = {"id": f"{m}-{e['event_id']}", "pid": pid, "team": team_of.get(pid), "fe": e["fe"],
                                     "f0": int(round(e["frame_start"] * 2.5)), "sign": sign_of[(m, e["event_id"])], "seq": []}
            k += 1
        if active:
            pdata = [p for p in (rec.get("player_data") or []) if p.get("x") is not None]
            byid = {p["player_id"]: p for p in pdata}
            b = rec.get("ball_data") or {}
            ball = [b.get("x"), b.get("y"), b.get("z"), b.get("is_detected")]
            for eid in list(active):
                c = active[eid]
                if f > c["fe"]:
                    if c["seq"]:
                        r = finish_clip(c, out_dir)
                        if r:
                            done.append(r)
                    del active[eid]; continue
                me = byid.get(c["pid"])
                if me is None:
                    continue
                pl = [[p["player_id"], team_of.get(p["player_id"]), p["x"], p["y"],
                       {n: v["xyz"] for n, v in (p.get("joints") or {}).items()}]
                      for p in pdata if math.hypot(p["x"] - me["x"], p["y"] - me["y"]) <= RADIUS]
                c["seq"].append([f, ball, pl])
        if k >= len(todo) and not active:
            break
    for c in active.values():
        if c["seq"]:
            r = finish_clip(c, out_dir)
            if r:
                done.append(r)
    return done


def export_clips(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--possessions", default="all")
    ap.add_argument("--data-dir", default="data/skillcorner"); ap.add_argument("--pose-dir", default="data/bodypose")
    ap.add_argument("--frames", default="data/derived/pose_frames.parquet"); ap.add_argument("--out", default="data/derived/viewer")
    a = ap.parse_args(argv)
    fr = pd.read_parquet(a.frames, columns=["match_id", "event_id", "attack_sign"]).drop_duplicates(["match_id", "event_id"])
    sign_of = {(int(r.match_id), r.event_id): int(r.attack_sign) for r in fr.itertuples()}
    wanted = (fr[["match_id", "event_id"]] if a.possessions == "all" else pd.read_csv(a.possessions)[["match_id", "event_id"]])
    out_dir = os.path.join(a.out, "data", "clips"); os.makedirs(out_dir, exist_ok=True)
    done = []
    for m, g in wanted.groupby("match_id"):
        r = export_match(int(m), set(g.event_id), a.data_dir, a.pose_dir, out_dir, sign_of)
        print(f"match {m}: {len(r)} clips"); done += r
    pd.DataFrame(done).to_csv(os.path.join(a.out, "data", "clips.csv"), index=False)
    return pd.DataFrame(done)


# --- Page and server ---

def index_table(pose: pd.DataFrame, clips: pd.DataFrame) -> list[dict]:
    """One row per possession with a clip: what the list filters and sorts on."""
    d = pose.merge(clips, left_on=pose.match_id.astype(str) + "-" + pose.event_id, right_on="id")
    teams = pose.groupby("match_id").team_shortname.unique().map(lambda t: " v ".join(sorted(t)))
    num = lambda v, k=1: None if pd.isna(v) else round(float(v), k)
    return [{"id": r.id, "match": int(r.match_id), "fixture": teams[r.match_id], "period": int(r.period),
             "clock": f"{int(r.minute_start):02d}:{int(r.second_start):02d}", "player": r.player_name, "team": r.team_shortname,
             "pressure": r.overall_pressure_start, "start": r.start_type, "end": r.end_type,
             "pass": None if pd.isna(r.pass_outcome) else r.pass_outcome, "dir": None if pd.isna(r.pass_direction) else r.pass_direction,
             "kept": None if pd.isna(r.retained) else int(r.retained), "exp": num(r.exp, 3), "dur": num(r.dur, 2),
             "cov": num(r.pose_cov_at, 2), "lean": num(r.trunk_lean_t0), "hip": num(r.orient_goal_t0, 0), "span": num(r.arm_span_t0, 2),
             "scans": None if pd.isna(r.n_scans) else int(r.n_scans)} for r in d.itertuples()]


def serve(directory: str, port: int):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=directory)
    with socketserver.TCPServer(("127.0.0.1", port), handler) as httpd:
        url = f"http://localhost:{port}"
        print(f"Viewer on {url} (Ctrl+C to stop)")
        webbrowser.open(url)
        httpd.serve_forever()


def build(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data-dir", default="data/skillcorner"); ap.add_argument("--pose-dir", default="data/bodypose")
    ap.add_argument("--pose-out", default="data/derived"); ap.add_argument("--out", default="data/derived/viewer")
    ap.add_argument("--serve", action="store_true", help="open the viewer in the browser once built")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--skip-clips", action="store_true", help="keep the clips already exported (the slow part)")
    ap.add_argument("--skip-build", action="store_true", help="only serve an existing viewer")
    a = ap.parse_args(argv)
    data = os.path.join(a.out, "data")
    if not a.skip_build:
        os.makedirs(data, exist_ok=True)
        if a.skip_clips and os.path.exists(os.path.join(data, "clips.csv")):
            clips = pd.read_csv(os.path.join(data, "clips.csv"))
        else:
            clips = export_clips(["--data-dir", a.data_dir, "--pose-dir", a.pose_dir,
                                      "--frames", os.path.join(a.pose_out, "pose_frames.parquet"), "--out", a.out])
        rows = index_table(an.load_pose_sample(), clips)
        json.dump({"possessions": rows}, open(os.path.join(data, "index.json"), "w", encoding="utf-8"),
                  separators=(",", ":"), ensure_ascii=False)
        shutil.copy(TEMPLATE, os.path.join(a.out, "index.html"))
        print(f"{len(rows)} possessions -> {a.out}/index.html")
    if a.serve:
        serve(a.out, a.port)
    else:
        print("Open it with: uv run python scripts/build_viewer.py --skip-build --serve")
