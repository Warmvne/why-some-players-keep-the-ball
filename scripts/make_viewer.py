"""Export the 3D clips of the viewer from the raw pose files: one file per player possession.

    uv run python scripts/make_viewer.py            (from the repo root, after run_extraction.py)
    options: --possessions all | a CSV with match_id, event_id   (default: every possession with pose)
             --data-dir data/skillcorner --pose-dir data/bodypose --out data/derived/viewer

Each clip covers 3 s before the possession start to 1.5 s after its end, at 25 frames per second, with every
player within 9 m of the ball carrier. Coordinates are centred on the carrier at the possession start and
oriented to the attack (+x = opponent goal). The pose files are read once per match, as a stream.
Writes data/derived/viewer/data/clips/<match>-<event>.json (never committed: the viewer holds SkillCorner data).
Usually called by scripts/build_viewer.py.
"""
import argparse, base64, glob, json, math, os

import numpy as np
import pandas as pd
from scipy.signal import medfilt, savgol_filter

from pose_explore import load_match, iter_pose_records

J = ["nose", "lEye", "rEye", "lEar", "rEar", "neck", "lShoulder", "rShoulder", "lElbow", "rElbow", "lWrist", "rWrist",
     "midHip", "lHip", "rHip", "lKnee", "rKnee", "lAnkle", "rAnkle", "lHeel", "rHeel", "lBigToe", "rBigToe"]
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


def find_pose_file(pose_dir, m):
    for pat in [f"*{m}*.jsonl.gz", f"*{m}*.jsonl.zip", f"*{m}*.zip", f"*{m}*.jsonl"]:
        hits = glob.glob(os.path.join(pose_dir, "**", pat), recursive=True)
        if hits:
            return hits[0]
    raise FileNotFoundError(m)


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


def main(argv=None):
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


if __name__ == "__main__":
    main()
