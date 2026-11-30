"""Génère le viewer 3D (data/derived/viewer/) à partir des fichiers pose bruts et d'une liste de cas.

    uv run python scripts/make_viewer.py            (depuis la racine du repo)
    options : --cases data/derived/viewer_cases.csv  (exporté par le notebook 09)
              --data-dir data/skillcorner --pose-dir data/bodypose --gk data/derived/gk.json

Ouvre ensuite data/derived/viewer/index.html via un petit serveur local :
    uv run python -m http.server 8000 -d data/derived/viewer     puis http://localhost:8000
(le dossier data/ n'est jamais commité : le viewer contient des données SkillCorner)
"""
import argparse, base64, glob, json, math, os, shutil
import numpy as np, pandas as pd
from scipy.signal import medfilt, savgol_filter
from pose_explore import load_match, iter_pose_records, load_table

J = ["nose", "lEye", "rEye", "lEar", "rEar", "neck", "lShoulder", "rShoulder", "lElbow", "rElbow", "lWrist", "rWrist",
     "midHip", "lHip", "rHip", "lKnee", "rKnee", "lAnkle", "rAnkle", "lHeel", "rHeel", "lBigToe", "rBigToe"]
FEET = [J.index(n) for n in ["lAnkle", "rAnkle", "lHeel", "rHeel", "lBigToe", "rBigToe"]]
STEP, RADIUS = 1, 9.0          # every pose frame (25 fps)
MED, SG = 5, 7                 # rolling median, then Savitzky-Golay (order 2), in frames
JUMP_DEG = 15.0                # trunk jump between two frames flagged as suspect
CONTACT = (-0.2, 1.0)
BALL_SG = 9                    # ball smoothing window (frames, order 2)          # window (s) searched for the estimated contact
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
HERE = os.path.dirname(os.path.abspath(__file__))


def find_pose_file(pose_dir, m):
    for pat in [f"*{m}*.jsonl.gz", f"*{m}*.jsonl.zip", f"*{m}*.zip", f"*{m}*.jsonl"]:
        hits = glob.glob(os.path.join(pose_dir, "**", pat), recursive=True)
        if hits:
            return hits[0]
    raise FileNotFoundError(m)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default="data/derived/viewer_cases.csv")
    ap.add_argument("--data-dir", default="data/skillcorner"); ap.add_argument("--pose-dir", default="data/bodypose")
    ap.add_argument("--frames", default="data/derived/pose_frames"); ap.add_argument("--out", default="data/derived/viewer")
    a = ap.parse_args()
    cases = pd.read_csv(a.cases)
    fr = load_table(a.frames, columns=["match_id", "event_id", "pose_frame", "trunk_lean", "arm_span", "head_ball", "orient_goal", "head_down"])
    out = []
    for m, cm in cases.groupby("match_id"):
        pp, players = load_match(a.data_dir, m)
        team_of = dict(zip(players.player_id, players.team_id)); gk_ids = set(players.loc[players.role == "GK", "player_id"])
        ev = pp.set_index("event_id")
        want = {}
        for r in cm.itertuples():
            e = ev.loc[r.event_id]
            for f in range(round((e.frame_start - 30) * 2.5), round((e.frame_end + 15) * 2.5) + 1):
                want.setdefault(f, []).append((r.event_id, int(e.player_id)))
        raw, gkx = {}, {}
        last = max(want)
        for rec in iter_pose_records(find_pose_file(a.pose_dir, m)):
            f = rec["frame"]; pdata = rec.get("player_data") or []
            if f % 25 == 0:
                for p in pdata:
                    if p["player_id"] in gk_ids and p.get("x") is not None:
                        gkx.setdefault((team_of[p["player_id"]], rec.get("period")), []).append(p["x"])
            for eid, pid in want.get(f, []):
                byid = {p["player_id"]: p for p in pdata}; c = byid.get(pid)
                if not c or c.get("x") is None:
                    continue
                pl = [[p["player_id"], team_of.get(p["player_id"]), p["x"], p["y"],
                       {k: v["xyz"] for k, v in (p.get("joints") or {}).items()}]
                      for p in pdata if p.get("x") is not None and math.hypot(p["x"] - c["x"], p["y"] - c["y"]) <= RADIUS]
                b = rec.get("ball_data") or {}
                raw.setdefault(eid, []).append([f, [b.get("x"), b.get("y"), b.get("z"), b.get("is_detected")], pl])
            if f > last and len(gkx) >= 4:
                break
        for r in cm.itertuples():
            e = ev.loc[r.event_id]; pid = int(e.player_id); tc = team_of[pid]
            sign = -np.sign(np.mean(gkx[(tc, int(e.period))]))
            f0 = int(round(e.frame_start * 2.5))
            seq = [s for s in sorted(raw.get(r.event_id, []), key=lambda s: s[0]) if (s[0] - f0) % STEP == 0]
            if not seq:
                continue
            ref = min(seq, key=lambda s: abs(s[0] - f0)); cpl = next(p for p in ref[2] if p[0] == pid)
            ox, oy = cpl[2], cpl[3]
            tr = lambda x, y: (sign * (x - ox), sign * (y - oy))
            # 1. raw frames, joints per player as (n_joints, 3) arrays
            rows, bdet = [], []
            for fnum, ball, pls in seq:
                t = round((fnum - f0) / 25, 3)
                bx, by = tr(ball[0], ball[1]) if ball[0] is not None else (None, None)
                fp = []
                for p_id, team, x, y, jj in pls:
                    role = 0 if p_id == pid else (1 if team == tc else 2)
                    px, py = tr(x, y); arr = None
                    if len(jj) >= 15:
                        arr = np.full((len(J), 3), np.nan)
                        for k, n in enumerate(J):
                            if n in jj:
                                jx, jy = tr(jj[n][0], jj[n][1]); arr[k] = [jx, jy, jj[n][2]]
                    fp.append([int(p_id), role, px, py, arr])
                rows.append([t, bx, by, ball[2], fp]); bdet.append(1 if ball[3] else 0)
            # ball: SkillCorner gives it at 10 fps, linearly interpolated to 25 fps (kinks every 2-3 frames),
            # and keeps an estimated position when it is not detected (is_detected = False). Smooth the kinks;
            # the detection flag is kept and shown by the viewer.
            bxyz = np.array([[np.nan if v is None else v for v in r_[1:4]] for r_ in rows], float)
            ok = ~np.isnan(bxyz[:, 0])
            if ok.sum() >= BALL_SG:
                for k in range(3):
                    v = bxyz[:, k]
                    if np.isnan(v[ok]).any():
                        continue
                    filled = np.interp(np.arange(len(v)), np.flatnonzero(ok), v[ok])
                    bxyz[:, k] = np.where(ok, savgol_filter(filled, BALL_SG, 2), np.nan)
                for r_, (x_, y_, z_) in zip(rows, bxyz):
                    if r_[1] is not None:
                        r_[1], r_[2] = float(x_), float(y_)
                        r_[3] = None if np.isnan(z_) else max(float(z_), 0.11)
            # 2. smoothing, player by player, over the whole sequence
            for p_id in {p[0] for r_ in rows for p in r_[4] if p[4] is not None}:
                idx = [(i, j) for i, r_ in enumerate(rows) for j, p in enumerate(r_[4]) if p[0] == p_id and p[4] is not None]
                track = np.stack([rows[i][4][j][4] for i, j in idx])
                if p_id == pid:
                    ang = np.array([trunk_angle(x) for x in track])
                    jump = np.r_[False, np.abs(np.diff(ang)) > JUMP_DEG]
                    for (i, _), jf in zip(idx, jump):
                        rows[i].append(int(jf))
                for (i, j), arr in zip(idx, smooth(track)):
                    rows[i][4][j][4] = arr
            # 3. estimated contact: ball closest to the carrier's feet
            best = (np.inf, None)
            for r_ in rows:
                me = next((p for p in r_[4] if p[0] == pid and p[4] is not None), None)
                if me is None or r_[1] is None or not bdet[rows.index(r_)] or not CONTACT[0] <= r_[0] <= CONTACT[1]:
                    continue
                d = np.nanmin(np.hypot(me[4][FEET, 0] - r_[1], me[4][FEET, 1] - r_[2]))
                if d < best[0]:
                    best = (d, r_[0])
            # 4. encoding
            frames, flat = [], []
            for r_, det in zip(rows, bdet):
                t, bx, by, bz, fp = r_[:5]
                enc = []
                for p_id, role, px, py, arr in fp:
                    enc.append([p_id, role, int(arr is not None), round(px * 100), round(py * 100)])
                    if arr is not None:
                        arr = arr.copy(); fz = arr[FEET, 2]; fz = fz[~np.isnan(fz)]
                        if len(fz):
                            arr[:, 2] -= max(min(fz.min(), 0.4), -0.3)
                        flat.append(np.where(np.isnan(arr), -32768, np.round(arr * 100)).astype("<i2").ravel())
                frames.append([t, None if bx is None else round(bx * 100), None if by is None else round(by * 100),
                               None if bz is None else round(bz * 100), enc, r_[5] if len(r_) > 5 else 0, det])
            mt = fr[(fr.match_id == m) & (fr.event_id == r.event_id)].sort_values("pose_frame")
            mt = mt.assign(t=((mt.pose_frame - f0) / 25).round(3))
            met = {k: [None if pd.isna(v) else round(float(v), 2) for v in mt[col]] for k, col in
                   [("lean", "trunk_lean"), ("span", "arm_span"), ("headball", "head_ball"), ("orient", "orient_goal"), ("headdown", "head_down")]}
            met["t"] = mt.t.tolist()
            meta = {k: (None if pd.isna(getattr(r, k)) else getattr(r, k)) for k in
                    ["group", "label", "why", "retained", "expected", "trunk_lean", "arm_span", "orient_goal", "back_foot", "dur"]}
            meta.update(id=f"{m}-{r.event_id}", match=int(m), event=r.event_id, period=int(e.period), player=e.player_name,
                        team=e.team_shortname, pressure=e.overall_pressure_start, end_type=e.end_type,
                        pass_outcome=None if pd.isna(e.pass_outcome) else e.pass_outcome,
                        pass_direction=None if pd.isna(e.pass_direction) else e.pass_direction,
                        start_type=e.start_type,
                        t_contact=None if best[1] is None else best[1],
                        contact_dist=None if best[1] is None else round(float(best[0]), 2),
                        suspect_frames=sum(f[5] for f in frames),
                        ball_detected=round(float(np.mean([f[6] for f in frames if abs(f[0] - (best[1] or 0)) <= 0.5] or [0])), 2))
            out.append({"meta": meta, "frames": frames, "metrics": met,
                        "joints": base64.b64encode(np.concatenate(flat).tobytes()).decode() if flat else ""})
    os.makedirs(os.path.join(a.out, "data"), exist_ok=True)
    json.dump({"joints": J, "fps": 25 / STEP, "smoothing": f"median {MED} + Savitzky-Golay {SG} frames", "cases": out}, open(os.path.join(a.out, "data", "cases.json"), "w", encoding="utf-8"),
              separators=(",", ":"), ensure_ascii=False)
    shutil.copy(os.path.join(HERE, "viewer_template.html"), os.path.join(a.out, "index.html"))
    print(f"{len(out)} possessions -> {a.out}/index.html")


if __name__ == "__main__":
    main()
