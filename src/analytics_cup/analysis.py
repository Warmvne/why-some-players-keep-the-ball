"""The analysis behind the results: context model, the four body factors and their robustness checks.

Same conventions as notebooks 09 and 10:

- retention is :func:`analytics_cup.possessions.cies_retention`, forward passes
  :func:`analytics_cup.possessions.pass_forward` (completed or not);
- a context model is fitted on the 18 open matches **without** pose (start variables only)
  and used as an offset on the two pose matches, so a pose signal is judged on what context
  does not explain (the possession-level version of the CIES residual);
- each factor is fitted with a team fixed effect and errors clustered by player, per standard
  deviation of the signal.

Typical use::

    from analytics_cup import analysis as an
    pose = an.load_pose_sample()
    an.factor_table(pose)

``load_pose_sample`` needs the open data (``scripts/download_data.py``) and the pose extraction
(``scripts/run_extraction.py``, which writes ``data/derived/pose_possessions.parquet``).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy.special import expit, logit
from statsmodels.discrete.conditional_models import ConditionalLogit

from analytics_cup.config import DATA_DIR, SKILLCORNER_DIR
from analytics_cup.possessions import cies_retention, pass_forward

POSE_MATCHES = (1925299, 1996435)
HIGH_PRESSURE = ("high_pressure", "very_high_pressure")
PRESSURE_LEVELS = ("no_pressure", "low_pressure", "medium_pressure", "high_pressure", "very_high_pressure")
POSITION_GROUP = {"GK": "GK", "LCB": "CB", "RCB": "CB", "CB": "CB", "LB": "FB", "RB": "FB", "LWB": "FB", "RWB": "FB",
                  "DM": "DM", "LDM": "DM", "RDM": "DM", "AM": "AM", "LM": "W", "RM": "W", "LW": "W", "RW": "W",
                  "CF": "CF", "LF": "CF", "RF": "CF"}
CONTEXT_IDS = ["reception_difficulty_start_id", "space_constraint_start_id", "time_to_impact_start_id",
               "passing_option_ease_start_id"]
CONTEXT = ("C(overall_pressure_start) + C(pos_group) + C(third_start) + C(start_grp) + "
           + " + ".join(CONTEXT_IDS) + " + opp_ahead")

# The four factors: signal, outcome, population (see notebook 09, section 11)
FACTORS = {
    "Trunk lean under high pressure": ("trunk_lean_t0", "retained", "high_pressure"),
    "Open hips (angle to goal)": ("orient_goal_t0", "forward", "all"),
    "Arm span": ("arm_span_t0", "retained", "all"),
    "Scans (3 s before reception)": ("n_scans", "retained", "high_pressure_receptions"),
}


def load_possessions_20(data_dir: Path = SKILLCORNER_DIR) -> pd.DataFrame:
    """All player possessions of the 20 open matches, with labels and context variables."""
    files = sorted(Path(data_dir).glob("matches/*/*_dynamic_events.csv"))
    if not files:
        raise FileNotFoundError(f"no dynamic events under {data_dir}: run scripts/download_data.py")
    de = pd.concat([pd.read_csv(f, low_memory=False) for f in files], ignore_index=True)
    pp = de[de.event_type == "player_possession"].copy()
    pp["pose_match"] = pp.match_id.isin(POSE_MATCHES)
    pp["pos_group"] = pp.player_position.map(POSITION_GROUP).fillna("W")
    pp["retained"] = cies_retention(pp)
    pp = pp[pp.retained.notna() & pp.overall_pressure_start.notna()].copy()
    pp["hp"] = pp.overall_pressure_start.isin(HIGH_PRESSURE)
    recovery = pp.start_type.isin(["recovery"]) | pp.start_type.str.contains("interception", na=False)
    pp["start_grp"] = np.select([pp.start_type.eq("pass_reception"), recovery], ["reception", "recovery"], "other")
    for c in CONTEXT_IDS:
        pp[c] = pp[c].fillna(pp[c].median())
    pp["opp_ahead"] = pp.n_opponents_ahead_start.fillna(pp.n_opponents_ahead_start.median())
    pp["forward"] = pass_forward(pp)
    return pp


def add_context_offsets(pp: pd.DataFrame) -> pd.DataFrame:
    """Fit the context models on the 18 matches without pose; return the pose matches with offsets.

    Adds ``off_ret`` / ``exp`` (expected retention) and ``off_fwd`` (expected forward pass), on the logit scale.
    """
    other = pp[~pp.pose_match]
    b_ret = smf.logit("retained ~ " + CONTEXT, other).fit(disp=0)
    b_fwd = smf.logit("forward ~ " + CONTEXT, other[other.forward.notna()]).fit(disp=0)
    pose = pp[pp.pose_match].copy()
    pose["off_ret"] = logit(b_ret.predict(pose).clip(1e-4, 1 - 1e-4))
    pose["exp"] = expit(pose.off_ret)
    pose["off_fwd"] = logit(b_fwd.predict(pose).clip(1e-4, 1 - 1e-4))
    pose["dur"] = (pose.frame_end - pose.frame_start) / 10
    return pose


def load_pose_sample(data_dir: Path = SKILLCORNER_DIR, pose_out: Path = DATA_DIR / "derived") -> pd.DataFrame:
    """Possessions of the two pose matches with labels, context offsets and the pose signals."""
    pose = add_context_offsets(load_possessions_20(data_dir))
    signals = pd.read_parquet(Path(pose_out) / "pose_possessions.parquet")
    return pose.merge(signals, on=["match_id", "event_id"], how="left")


def population(pose: pd.DataFrame, name: str) -> pd.DataFrame:
    """``all``, ``high_pressure`` or ``high_pressure_receptions`` (pass receptions, pose on half the 3 s window)."""
    if name == "all":
        return pose
    if name == "high_pressure":
        return pose[pose.hp]
    if name == "high_pressure_receptions":
        return pose[pose.hp & (pose.start_type == "pass_reception") & (pose.pose_cov_pre >= 0.5)]
    raise ValueError(name)


def _prepare(d: pd.DataFrame, signal: str, outcome: str) -> tuple[pd.DataFrame, str]:
    d = d[d[signal].notna() & d[outcome].notna()].copy()
    d["x"] = (d[signal] - d[signal].mean()) / d[signal].std()
    return d, ("off_ret" if outcome == "retained" else "off_fwd")


def factor_effect(d: pd.DataFrame, signal: str, outcome: str = "retained", extra: tuple[str, ...] = ()) -> dict:
    """Odds ratio per SD of ``signal`` at equal context, with team effect and player-clustered errors.

    Also returns the effect in points: mean change in predicted probability from -0.5 to +0.5 SD.
    """
    d, off = _prepare(d, signal, outcome)
    for e in extra:
        d[e] = d[e].fillna(d[e].median())
    rhs = "x + C(team_shortname)" + "".join(" + " + e for e in extra)
    m = smf.glm(f"{outcome} ~ {rhs}", d, family=sm.families.Binomial(), offset=d[off]).fit(
        cov_type="cluster", cov_kwds={"groups": d.player_id})
    X, k = m.model.exog, list(m.params.index).index("x")
    lo, hi = X.copy(), X.copy(); lo[:, k] = -0.5; hi[:, k] = 0.5
    points = (expit(hi @ m.params.values + m.model.offset) - expit(lo @ m.params.values + m.model.offset)).mean() * 100
    ci = m.conf_int().loc["x"]
    return {"n": int(m.nobs), "OR": float(np.exp(m.params["x"])), "CI low": float(np.exp(ci[0])),
            "CI high": float(np.exp(ci[1])), "p": float(m.pvalues["x"]), "points per SD": float(points)}


def same_player(d: pd.DataFrame, signal: str, outcome: str = "retained") -> tuple[float, float]:
    """Conditional logit by player, keeping the context offset: (OR per SD, p). Compares each player with himself."""
    d, off = _prepare(d, signal, outcome)
    d = d[d.groupby("player_id")[outcome].transform(lambda s: s.nunique() > 1)]
    cm = ConditionalLogit(d[outcome].values, d[["x"]].values, groups=d.player_id.values, offset=d[off].values).fit(disp=0)
    return float(np.exp(cm.params[0])), float(cm.pvalues[0])


def one_team_out(d: pd.DataFrame, signal: str, outcome: str = "retained") -> pd.DataFrame:
    """The factor refitted without each team in turn."""
    rows = [{"without": "none", **factor_effect(d, signal, outcome)}]
    for team in sorted(d.team_shortname.unique()):
        rows.append({"without": team, **factor_effect(d[d.team_shortname != team], signal, outcome)})
    return pd.DataFrame(rows)


def permutation_p(d: pd.DataFrame, signal: str, outcome: str = "retained", n: int = 500, seed: int = 0) -> float:
    """Share of within-match shuffles of the signal giving an effect at least as large."""
    rng = np.random.default_rng(seed)
    d, off = _prepare(d, signal, outcome)

    def stat(dd):
        return smf.glm(f"{outcome} ~ x + C(team_shortname)", dd, family=sm.families.Binomial(), offset=dd[off]).fit().params["x"]

    obs, null = stat(d), []
    for _ in range(n):
        s = d.copy()
        s["x"] = s.groupby("match_id").x.transform(lambda v: rng.permutation(v.values))
        null.append(stat(s))
    return float((np.abs(null) >= abs(obs)).mean())


def dose_response(d: pd.DataFrame, signal: str, outcome: str = "retained") -> dict:
    """Does the effect grow with pressure? Interaction of the signal with the ordinal pressure level (0 to 4)."""
    d, off = _prepare(d, signal, outcome)
    d["plevel"] = d.overall_pressure_start.map({lvl: k for k, lvl in enumerate(PRESSURE_LEVELS)})
    m = smf.glm(f"{outcome} ~ x * plevel + C(team_shortname)", d, family=sm.families.Binomial(), offset=d[off]).fit(
        cov_type="cluster", cov_kwds={"groups": d.player_id})
    ci = m.conf_int().loc["x:plevel"]
    return {"n": int(m.nobs), "OR change per level": float(np.exp(m.params["x:plevel"])),
            "CI low": float(np.exp(ci[0])), "CI high": float(np.exp(ci[1])), "p": float(m.pvalues["x:plevel"])}


def by_match(d: pd.DataFrame, signal: str, outcome: str = "retained") -> pd.DataFrame:
    """The factor fitted on each pose match separately."""
    return pd.DataFrame([{"match_id": m, **factor_effect(g, signal, outcome)} for m, g in d.groupby("match_id")])


# Talent of CIES Monthly Report 93 and level of evidence of each factor (notebook 09, section 11)
TALENT = {"Trunk lean under high pressure": "Technique", "Open hips (angle to goal)": "Orientation",
          "Arm span": "Technique", "Scans (3 s before reception)": "Perception"}
EVIDENCE = {"Trunk lean under high pressure": "Main lead, exploratory",
            "Open hips (angle to goal)": "Solid association, not causal",
            "Arm span": "Lead with a measurement caveat", "Scans (3 s before reception)": "Hypothesis"}


def table1(pose: pd.DataFrame) -> pd.DataFrame:
    """Table 1 of the write-up: the four factors by CIES talent, effect at equal context, robustness, evidence.

    The hip angle is turned into an opening (a smaller angle to the goal = more open), so every effect reads in the
    direction named in the factor column.
    """
    ft = factor_table(pose)
    rows = []
    for name, r in ft.iterrows():
        orr, lo, hi, pts, sp = r["OR"], r["CI low"], r["CI high"], r["points per SD"], r["same player OR"]
        loo = (r["one team out, min OR"], r["one team out, max OR"])
        label = name
        if name.startswith("Open hips"):
            orr, lo, hi, pts, sp, loo, label = 1 / orr, 1 / hi, 1 / lo, -pts, 1 / sp, (1 / loo[1], 1 / loo[0]), "Hips open to goal"
        rows.append({"Talent (CIES)": TALENT[name], "Factor": label,
                     "Outcome": "forward pass" if r["outcome"] == "forward" else "ball kept", "n": int(r["n"]),
                     "OR per SD [95% CI]": f"{orr:.2f} [{lo:.2f}; {hi:.2f}]", "Points per SD": f"{pts:+.1f}",
                     "Same player OR": f"{sp:.2f}", "One team out": f"{loo[0]:.2f} to {loo[1]:.2f}",
                     "Evidence": EVIDENCE[name]})
    return pd.DataFrame(rows)


def factor_table(pose: pd.DataFrame) -> pd.DataFrame:
    """The four factors with their effect, same-player check and one-team-out range."""
    rows = []
    for name, (signal, outcome, popn) in FACTORS.items():
        d = population(pose, popn)
        r = factor_effect(d, signal, outcome)
        sp = same_player(d, signal, outcome)
        loo = one_team_out(d, signal, outcome).iloc[1:]
        rows.append({"factor": name, "outcome": outcome, "population": popn, **r,
                     "same player OR": sp[0], "same player p": sp[1],
                     "one team out, min OR": loo.OR.min(), "one team out, max OR": loo.OR.max()})
    return pd.DataFrame(rows).set_index("factor")
