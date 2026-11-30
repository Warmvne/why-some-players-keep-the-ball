"""Ball-carrier possessions joined to body pose.

The join key is ``(pose_frame, player_id)`` with
``pose_frame = floor(frame_start * 2.5)`` (events are 10 fps, pose is 25 fps).
The time alignment is checked in ``notebooks/quality_control.ipynb``.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from analytics_cup import bodypose as bp
from analytics_cup import skillcorner as sc

PRESSURE_LEVELS = ["no_pressure", "low_pressure", "medium_pressure", "high_pressure", "very_high_pressure"]


def attack_signs(meta: dict) -> dict[tuple[int, int], int]:
    """``{(team_id, period): +1 or -1}``: +1 when the team attacks towards +x."""
    home_id, away_id = meta["home_team"]["id"], meta["away_team"]["id"]
    signs = {}
    for period, side in enumerate(meta["home_team_side"], start=1):
        home = 1 if side == "left_to_right" else -1
        signs[(home_id, period)] = home
        signs[(away_id, period)] = -home
    return signs


def cies_retention(poss: pd.DataFrame) -> pd.Series:
    """Ball retention, CIES-style: 1 kept, 0 lost, nan out of scope.

    The only retention label of the project, the one behind the 18/11 results. Close to the
    SkillCorner glossary used by CIES Monthly Report 93
    (https://skillcorner.crunch.help/en/glossaries/overcoming-pressure): the ball counts as
    kept when the team keeps it.

    - kept: completed pass, or the same team possession goes on afterwards
      (``last_player_possession_in_team_possession`` is False), or a shot, or a foul won;
    - lost: anything else;
    - out of scope: possessions whose end is ``unknown``.

    Pressure is SkillCorner's ``overall_pressure``: the report's "pressure intensity" was never
    published in the open data.
    """
    completed = (poss["end_type"] == "pass") & (poss["pass_outcome"] == "successful")
    team_goes_on = poss["last_player_possession_in_team_possession"] == False  # noqa: E712
    kept = completed | team_goes_on | poss["end_type"].isin(["shot", "foul_suffered"])
    return kept.astype(float).where(poss["end_type"] != "unknown")


def pass_forward(poss: pd.DataFrame) -> pd.Series:
    """1 if the possession ends with a forward pass, completed or not; 0 other passes; nan no pass.

    SkillCorner's ``pass_direction`` is only filled for completed passes (forward = the receiver
    lies within 45 deg of the attacking direction, seen from the passer). Failed and offside
    passes get the same rule with the targeted teammate's position when the pass is played
    (``player_targeted_x_pass`` / ``_y_pass``), which matches ``pass_direction`` on 93% of
    completed passes. Event coordinates are already oriented to the attack.
    """
    is_pass = poss["end_type"] == "pass"
    angle = np.degrees(np.arctan2(poss["player_targeted_y_pass"] - poss["y_end"],
                                  poss["player_targeted_x_pass"] - poss["x_end"]))
    fwd = np.where(poss["pass_direction"].notna(), poss["pass_direction"] == "forward", angle.abs() <= 45)
    known = poss["pass_direction"].notna() | angle.notna()
    return pd.Series(np.where(is_pass & known, fwd.astype(float), np.nan), index=poss.index)


def load_possessions(match_id: int) -> pd.DataFrame:
    """One row per ``player_possession`` event, with outcome and pitch direction.

    Added columns:
    - ``retained``: CIES retention, see :func:`cies_retention` (nan = out of scope)
    - ``pressure``: ordered category from ``overall_pressure_start``
    - ``pose_frame``: pose frame of the possession start
    - ``x_att``, ``y_att``: coordinates with the team attacking to +x. Dynamic events are
      already oriented that way: these are ``x_start`` / ``y_start`` unchanged
    - ``attack_sign``, ``x_abs``, ``y_abs``: the same point in tracking / pose coordinates,
      which do not change direction with the team in possession
    - ``third``: defensive / middle / attacking, from ``third_start``
    """
    events = sc.load_dynamic_events(match_id)
    meta = sc.load_match_metadata(match_id)

    poss = events[events["event_type"] == "player_possession"].copy()
    poss["match_id"] = match_id
    poss["retained"] = cies_retention(poss)
    poss["pressure"] = pd.Categorical(poss["overall_pressure_start"], PRESSURE_LEVELS, ordered=True)
    poss["pose_frame"] = np.floor(poss["frame_start"] * 2.5).astype(int)

    signs = attack_signs(meta)
    poss["attack_sign"] = [signs[(t, p)] for t, p in zip(poss["team_id"], poss["period"])]
    poss["x_att"], poss["y_att"] = poss["x_start"], poss["y_start"]
    poss["x_abs"] = poss["x_start"] * poss["attack_sign"]
    poss["y_abs"] = poss["y_start"] * poss["attack_sign"]
    poss["third"] = pd.Categorical(poss["third_start"].str.replace("_third", ""),
                                   ["defensive", "middle", "attacking"], ordered=True)

    roles = {p["id"]: p["player_role"]["position_group"] for p in meta["players"]}
    poss["position_group"] = poss["player_id"].map(roles)
    return poss.reset_index(drop=True)


def carrier_pose(poss: pd.DataFrame, match_id: int, window: int = 12) -> pd.DataFrame:
    """Carrier pose on every frame of ``[pose_frame - window, pose_frame + window]``.

    One streaming pass over the pose file. Returns one row per
    (event_id, offset) where the carrier is listed, with ``joints`` set to
    ``None`` when pose was not resolved.
    """
    wanted: dict[int, set[int]] = {}
    for f, pid in zip(poss["pose_frame"], poss["player_id"]):
        for k in range(f - window, f + window + 1):
            wanted.setdefault(k, set()).add(pid)

    found = {}
    for fr in bp.iter_pose(match_id):
        ids = wanted.get(fr["frame"])
        if not ids:
            continue
        ball = fr.get("ball_data") or {}
        bx, by = ball.get("x"), ball.get("y")
        for p in fr["player_data"]:
            if p["player_id"] in ids:
                found[(fr["frame"], p["player_id"])] = (p["x"], p["y"], bx, by, p["joints"])

    rows = []
    for ev, f, pid in zip(poss["event_id"], poss["pose_frame"], poss["player_id"]):
        for off in range(-window, window + 1):
            hit = found.get((f + off, pid))
            if hit is not None:
                rows.append((ev, off, f + off, pid, *hit))
    return pd.DataFrame(rows, columns=["event_id", "offset", "pose_frame", "player_id",
                                       "x", "y", "ball_x", "ball_y", "joints"])


def nearest_opponent(poss: pd.DataFrame, match_id: int) -> pd.DataFrame:
    """Position and distance of the closest opponent at the possession start (tracking, 10 fps)."""
    meta = sc.load_match_metadata(match_id)
    team_of = {p["id"]: p["team_id"] for p in meta["players"]}

    trk = sc.load_tracking(match_id)
    trk = trk[trk["frame"].isin(set(poss["frame_start"]))]
    trk = trk.assign(team_id=trk["player_id"].map(team_of))

    out = []
    for r in poss[["event_id", "frame_start", "player_id", "team_id"]].itertuples(index=False):
        fr = trk[trk["frame"] == r.frame_start]
        me = fr[fr["player_id"] == r.player_id]
        opp = fr[fr["team_id"] != r.team_id]
        if me.empty or opp.empty:
            out.append((r.event_id, np.nan, np.nan, np.nan))
            continue
        mx, my = me.iloc[0][["x", "y"]]
        d = np.hypot(opp["x"] - mx, opp["y"] - my)
        i = d.idxmin()
        out.append((r.event_id, opp.at[i, "x"], opp.at[i, "y"], d[i]))
    return pd.DataFrame(out, columns=["event_id", "opp_x", "opp_y", "opp_dist"])
