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
    """Ball retention as defined for CIES Monthly Report 93: 1 kept, 0 lost, nan out of scope.

    The only retention label of the project. From the SkillCorner glossary behind the report
    (https://skillcorner.crunch.help/en/glossaries/overcoming-pressure):

    - kept: the player's *team* still has the ball afterwards, through a completed pass,
      a carry, or any action after which the same team possession goes on
      (``last_player_possession_in_team_possession`` is False);
    - lost: the team loses it, including when the ball goes out for the opponent;
    - out of scope: shots, situations ending with a foul, headers, goalkeepers.

    Two limits: aerial and loose-ball duels are not flagged in the open data, and pressure is
    SkillCorner's ``overall_pressure``, the report's "pressure intensity" was never published here.
    """
    after = poss["game_interruption_after"].fillna("").astype(str)
    completed = (poss["end_type"] == "pass") & (poss["pass_outcome"] == "successful")
    team_goes_on = (poss["last_player_possession_in_team_possession"] == False) & ~after.str.endswith("_against")  # noqa: E712
    foul = (poss["end_type"] == "foul_suffered") | (
        (poss["end_type"] != "pass") & after.str.match("free_kick|penalty")
    )
    out_of_scope = (
        poss["end_type"].isin(["shot", "unknown"])
        | foul
        | (poss["is_header"] == True)  # noqa: E712
        | (poss["player_position"] == "GK")
    )
    return (completed | team_goes_on).astype(float).where(~out_of_scope)


def load_possessions(match_id: int) -> pd.DataFrame:
    """One row per ``player_possession`` event, with outcome and pitch direction.

    Added columns:
    - ``retained``: CIES retention, see :func:`cies_retention` (nan = out of scope)
    - ``pressure``: ordered category from ``overall_pressure_start``
    - ``pose_frame``: pose frame of the possession start
    - ``attack_sign``, ``x_att``, ``y_att``: coordinates with the team attacking to +x
    - ``third``: defensive / middle / attacking, on normalised coordinates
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
    poss["x_att"] = poss["x_start"] * poss["attack_sign"]
    poss["y_att"] = poss["y_start"] * poss["attack_sign"]
    poss["third"] = pd.cut(poss["x_att"], [-60, -17.5, 17.5, 60],
                           labels=["defensive", "middle", "attacking"])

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
