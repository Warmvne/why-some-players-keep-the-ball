"""Exploration Body Pose × conservation du ballon (Analytics Cup 2.0).

Deux étapes :
1. ``extract_windows`` lit le JSONL brut de la pose (zip, gz ou texte) en streaming et garde, pour chaque
   possession (``player_possession``), le porteur de -PRE_S à +POST_S autour de sa possession :
   29 articulations (xyz + erreur), ballon, position du porteur et des 3 adversaires les plus proches.
   Sortie : un parquet compact (quelques dizaines de Mo par match).
2. ``frame_features`` puis ``possession_features`` transforment ces fenêtres en signaux football.

Conventions : x, y au sol (m) ; z relatif au centroïde du joueur (on n'utilise z qu'en différences internes
au squelette) ; angles en degrés dans (-180, 180]. Pose à 25 i/s, events à 10 i/s.
"""
from __future__ import annotations

import gzip, io, json, math, os, zipfile
from collections import defaultdict

import numpy as np
import pandas as pd

POSE_FPS, TRACK_FPS = 25, 10
PRE_S, POST_S = 3.0, 1.0
JOINTS = ["nose", "neck", "lEye", "rEye", "lEar", "rEar", "lShoulder", "rShoulder", "lElbow", "rElbow",
          "lWrist", "rWrist", "lThumb", "rThumb", "lPinky", "rPinky", "midHip", "lHip", "rHip", "lKnee", "rKnee",
          "lAnkle", "rAnkle", "lHeel", "rHeel", "lBigToe", "rBigToe", "lSmallToe", "rSmallToe"]
N_OPP = 3


# ----------------------------------------------------------------------------------------------- lecture
def iter_pose_records(path):
    """Itère les frames du JSONL brut (.jsonl, .jsonl.gz ou .zip contenant un .jsonl)."""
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
    """Fenêtres pose du porteur pour chaque possession (lecture en streaming du JSONL brut).
    Une ligne par (possession, frame pose). Renvoie aussi le sens d'attaque par équipe et période."""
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


# ------------------------------------------------------------------------------------------- géométrie
def _wrap(a):
    return (np.asarray(a, float) + 180.0) % 360.0 - 180.0


def _heading(dx, dy):
    return np.degrees(np.arctan2(dy, dx))


def _perp_heading(lx, ly, rx, ry):
    """Direction « face » d'un segment gauche→droite (épaules ou hanches) : axe tourné de +90°."""
    return _heading(-(ry - ly), rx - lx)


def _angle3(ax, ay, az, bx, by, bz, cx, cy, cz):
    """Angle ABC en degrés (3D)."""
    u = np.stack([ax - bx, ay - by, az - bz]); v = np.stack([cx - bx, cy - by, cz - bz])
    num = (u * v).sum(0); den = np.linalg.norm(u, axis=0) * np.linalg.norm(v, axis=0)
    return np.degrees(np.arccos(np.clip(num / den, -1, 1)))


def frame_features(fr, attack, possessions, players, max_err_cm=15.0):
    """Signaux par frame. ``attack`` : sens d'attaque (+1 vers x croissants) par équipe et période."""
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
    # Tête : direction oreilles → nez ; écart avec la direction du ballon
    emx, emy = (g("lEar_x") + g("rEar_x")) / 2, (g("lEar_y") + g("rEar_y")) / 2
    head_h = _heading(g("nose_x") - emx, g("nose_y") - emy)
    f["head_heading"] = head_h
    to_ball = _heading(g("bx") - g("cx"), g("by") - g("cy"))
    f["head_ball"] = np.abs(_wrap(head_h - to_ball))
    f["head_goal"] = np.abs(_wrap(head_h - goal_h))
    f["head_down"] = (g("lEar_z") + g("rEar_z")) / 2 - g("nose_z")             # > 0 : nez sous les oreilles
    # Tronc : inclinaison (3D) et sens par rapport au presseur
    lx, ly, lz = g("neck_x") - g("midHip_x"), g("neck_y") - g("midHip_y"), g("neck_z") - g("midHip_z")
    horiz = np.hypot(lx, ly)
    f["trunk_lean"] = np.degrees(np.arctan2(horiz, lz))
    ux, uy = (g("o1_x") - g("cx")), (g("o1_y") - g("cy"))
    un = np.hypot(ux, uy)
    f["lean_to_presser"] = (lx * ux + ly * uy) / (un + 1e-9)                   # m, > 0 : penché vers le presseur
    hr = np.radians(hip_h)
    f["lean_fwd"] = lx * np.cos(hr) + ly * np.sin(hr)                         # m, > 0 : penché vers l'avant du corps
    f["lean_side"] = np.abs(-lx * np.sin(hr) + ly * np.cos(hr))               # m, inclinaison latérale
    # Jambes
    kl = _angle3(g("lHip_x"), g("lHip_y"), g("lHip_z"), g("lKnee_x"), g("lKnee_y"), g("lKnee_z"), g("lAnkle_x"), g("lAnkle_y"), g("lAnkle_z"))
    kr = _angle3(g("rHip_x"), g("rHip_y"), g("rHip_z"), g("rKnee_x"), g("rKnee_y"), g("rKnee_z"), g("rAnkle_x"), g("rAnkle_y"), g("rAnkle_z"))
    f["knee_flex"] = 180 - np.fmax(kl, kr)                                     # flexion de la jambe d'appui (la moins pliée)
    leg = (np.hypot(np.hypot(g("lHip_x") - g("lKnee_x"), g("lHip_y") - g("lKnee_y")), g("lHip_z") - g("lKnee_z"))
           + np.hypot(np.hypot(g("lKnee_x") - g("lAnkle_x"), g("lKnee_y") - g("lAnkle_y")), g("lKnee_z") - g("lAnkle_z")))
    f["crouch"] = (g("midHip_z") - (g("lAnkle_z") + g("rAnkle_z")) / 2) / leg  # hauteur du bassin / longueur de jambe
    f["stance_width"] = np.hypot(g("lAnkle_x") - g("rAnkle_x"), g("lAnkle_y") - g("rAnkle_y")) / leg
    # Bras côté presseur (« bras de protection »)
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
    # Masquage qualité
    trunk_cols = ["hip_heading", "shoulder_heading", "torso_twist", "orient_goal", "orient_presser", "trunk_lean",
                  "lean_to_presser", "lean_fwd", "lean_side", "knee_flex", "crouch", "stance_width", "arm_to_presser", "arm_span", "shield_angle"]
    f.loc[~f.trunk_ok, trunk_cols] = np.nan
    f.loc[~f.head_ok, ["head_heading", "head_ball", "head_goal", "head_down"]] = np.nan
    return f


def _episodes(mask, min_len):
    """Nombre d'épisodes consécutifs True d'au moins min_len frames, et fin du dernier (index)."""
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
    """Agrège les frames en signaux par possession (avant, à et pendant la réception)."""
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
        # Ouverture : moment où le bassin passe face au but (< 90°) entre -1 s et +1 s
        win = w[(w.rel_t >= -1) & (w.rel_t <= 1)]
        opened = win[win.orient_goal < 90]
        r["open_time"] = opened.rel_t.iloc[0] if len(opened) else np.nan
        # Pied de réception : pied le plus proche du ballon à t0 ; pied arrière = le plus en aval de la passe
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
        # Vitesse du porteur à la réception (tracking interpolé)
        sp = w[(w.rel_t >= -0.4) & (w.rel_t <= 0.4)]
        if len(sp) >= 5:
            r["carrier_speed_t0"] = np.hypot(np.diff(sp.cx.values), np.diff(sp.cy.values)).mean() * POSE_FPS
        o = w[(w.rel_t >= -0.6) & (w.rel_t <= 0)].dropna(subset=["o1_d"])
        if len(o) >= 5:
            r["presser_closing"] = -(o.o1_d.values[-1] - o.o1_d.values[0]) / (o.rel_t.values[-1] - o.rel_t.values[0] + 1e-9)
        # Presseur dans le dos à t0 : angle entre la direction du regard (bassin) et le presseur
        r["presser_behind"] = float(r["orient_presser_t0"] > 120) if np.isfinite(r.get("orient_presser_t0", np.nan)) else np.nan
        out.append(r)
    return pd.DataFrame(out)


SIGNALS = {
    # nom : (libellé, famille, moment)
    "n_scans": ("Scans (3 s avant)", "Tête", "avant"),
    "last_scan_age": ("Âge du dernier scan", "Tête", "avant"),
    "scan_amplitude": ("Amplitude des rotations de tête", "Tête", "avant"),
    "head_down_last1s": ("Tête baissée (dernière seconde)", "Tête", "avant"),
    "hip_turn_last1s": ("Rotation du bassin (dernière seconde)", "Tronc", "avant"),
    "orient_goal_t0": ("Angle bassin / but adverse", "Tronc", "réception"),
    "orient_presser_t0": ("Angle bassin / presseur", "Tronc", "réception"),
    "torso_twist_t0": ("Torsion épaules / bassin", "Tronc", "réception"),
    "trunk_lean_t0": ("Inclinaison du tronc", "Tronc", "réception"),
    "lean_to_presser_t0": ("Tronc penché vers le presseur", "Tronc", "réception"),
    "lean_fwd_t0": ("Tronc penché vers l'avant", "Tronc", "réception"),
    "lean_side_t0": ("Tronc penché sur le côté", "Tronc", "réception"),
    "knee_flex_t0": ("Flexion du genou d'appui", "Appuis", "réception"),
    "crouch_t0": ("Hauteur du bassin", "Appuis", "réception"),
    "stance_width_t0": ("Largeur d'appui", "Appuis", "réception"),
    "back_foot_reception": ("Réception pied arrière", "Appuis", "réception"),
    "arm_to_presser_t0": ("Bras vers le presseur", "Bras", "réception"),
    "arm_span_t0": ("Envergure des bras", "Bras", "réception"),
    "shield_angle_t0": ("Corps entre ballon et presseur", "Protection", "réception"),
    "ball_foot_dist_t0": ("Distance ballon – pied", "Protection", "réception"),
    "shield_angle_during": ("Protection pendant la possession", "Protection", "pendant"),
    "crouch_during": ("Hauteur du bassin (pendant)", "Appuis", "pendant"),
    "arm_to_presser_during": ("Bras vers le presseur (pendant)", "Bras", "pendant"),
    "hip_turn_during": ("Rotation du bassin (pendant)", "Tronc", "pendant"),
    "open_time": ("Moment d'ouverture du corps", "Tronc", "timing"),
}


def extract_from_compact(path, possessions, players, gk_x=None, pre_s=PRE_S, post_s=POST_S):
    """Même sortie que ``extract_windows``, à partir d'un fichier filtré (pw_<match>_partNN.jsonl.gz)."""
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


# ------------------------------------------------------------------------------------------ entrées / sorties
def save_table(df, stem, **kw):
    """Parquet si pyarrow est installé, sinon pickle compressé (pandas natif). Renvoie le chemin écrit."""
    try:
        import pyarrow  # noqa: F401
        path = f"{stem}.parquet"; df.to_parquet(path, index=False, **kw)
    except ImportError:
        path = f"{stem}.pkl.gz"; df.to_pickle(path)
    return path


def load_table(stem, columns=None):
    stem = str(stem)
    if os.path.exists(f"{stem}.parquet"):
        try:
            return pd.read_parquet(f"{stem}.parquet", columns=columns)
        except ImportError:
            pass
    df = pd.read_pickle(f"{stem}.pkl.gz")
    return df[columns] if columns else df


# ------------------------------------------------------------------------------- signaux de mécanisme (notebook 09)

def _wrap(a): return (np.asarray(a, float) + 180) % 360 - 180

def deep_features(ff, possessions):
    dur = dict(zip(zip(possessions.match_id, possessions.event_id), (possessions.frame_end - possessions.frame_start) / 10))
    ff = ff.sort_values(["match_id", "event_id", "rel_t"]).copy()
    g = ff.groupby(["match_id", "event_id"], sort=False)
    ff["vx"] = g.cx.diff() * 25; ff["vy"] = g.cy.diff() * 25
    # lissage léger de la vitesse (5 frames)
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
            r["lean_delta"] = np.nanmean(at.trunk_lean) - np.nanmean(pre.trunk_lean)        # < 0 : se redresse
            r["lean_min_late"] = np.nanmin(late.trunk_lean)
        # aller au ballon : vitesse du porteur vers le ballon dans la dernière demi-seconde
        a = win(-0.5, 0.0).dropna(subset=["vx", "bx"])
        if len(a) >= 5:
            ux, uy = a.bx - a.cx, a.by - a.cy; n = np.hypot(ux, uy) + 1e-9
            r["approach_ball"] = np.nanmean((a.vx * ux + a.vy * uy) / n)
            r["speed_pre"] = np.nanmean(np.hypot(a.vx, a.vy))
        s0 = win(-0.1, 0.2).dropna(subset=["vx"]); s1 = win(-0.7, -0.3).dropna(subset=["vx"])
        if len(s0) >= 3 and len(s1) >= 3:
            r["decel"] = np.nanmean(np.hypot(s1.vx, s1.vy)) - np.nanmean(np.hypot(s0.vx, s0.vy))   # > 0 : freine
        # après le contrôle (possessions d'au moins 0,6 s) : contrôle long, ballon côté opposé au presseur
        if d >= 0.6:
            post = win(0.2, 0.6).dropna(subset=["bx", "midHip_x", "o1_x"])
            if len(post) >= 4:
                r["touch_dist"] = np.nanmedian(post.ball_foot_dist)
                px, py = post.o1_x - post.midHip_x, post.o1_y - post.midHip_y; pn = np.hypot(px, py) + 1e-9
                r["ball_toward_presser"] = np.nanmedian(((post.bx - post.midHip_x) * px + (post.by - post.midHip_y) * py) / pn)
        # regard décalé : tête vs bassin à la réception
        if at.head_heading.notna().any() and at.hip_heading.notna().any():
            r["head_body_offset"] = np.nanmean(np.abs(_wrap(at.head_heading - at.hip_heading)))
        # centre de gravité devant les appuis, vers le presseur (« s'arc-bouter »)
        b = at.dropna(subset=["midHip_x", "lAnkle_x", "rAnkle_x", "o1_x"])
        if len(b):
            mx, my = (b.lAnkle_x + b.rAnkle_x) / 2, (b.lAnkle_y + b.rAnkle_y) / 2
            px, py = b.o1_x - b.cx, b.o1_y - b.cy; pn = np.hypot(px, py) + 1e-9
            r["com_to_presser"] = np.nanmean(((b.midHip_x - mx) * px + (b.midHip_y - my) * py) / pn)
            hx = np.radians(b.hip_heading)
            r["com_forward"] = np.nanmean((b.midHip_x - mx) * np.cos(hx) + (b.midHip_y - my) * np.sin(hx))
            # appuis décalés vers le presseur (un pied devant l'autre dans l'axe du presseur)
            r["stagger_presser"] = np.nanmean(np.abs(((b.lAnkle_x - b.rAnkle_x) * px + (b.lAnkle_y - b.rAnkle_y) * py) / pn))
        rows.append(r)
    return pd.DataFrame(rows)
