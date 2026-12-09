"""Generate the signal appendix (docs/appendix_all_signals.md): every pose signal against every outcome, one BH family.

Table 1 of the README is not written here: it comes from the level-of-evidence synthesis of notebook 09,
where each factor is tested on its own population (e.g. trunk lean under high pressure).
"""
from __future__ import annotations

import argparse
from pathlib import Path
import warnings

import numpy as np
import pandas as pd
from scipy.special import logit
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.stats.multitest import multipletests
from statsmodels.tools.sm_exceptions import PerfectSeparationError, PerfectSeparationWarning

from analytics_cup.possessions import cies_retention, pass_forward
from analytics_cup.signals import SIGNALS, deep_features, load_table

ROOT = Path(__file__).resolve().parents[1]
POSE_MATCHES = {1925299, 1996435}
POSITIONS = {
    "GK": "GK", "LCB": "CB", "RCB": "CB", "CB": "CB", "LB": "FB", "RB": "FB",
    "LWB": "FB", "RWB": "FB", "DM": "DM", "LDM": "DM", "RDM": "DM", "AM": "AM",
    "LM": "W", "RM": "W", "LW": "W", "RW": "W", "CF": "CF", "LF": "CF", "RF": "CF",
}
CONTEXT_NUMERIC = [
    "reception_difficulty_start_id", "space_constraint_start_id",
    "time_to_impact_start_id", "passing_option_ease_start_id", "n_opponents_ahead_start",
]
CONTEXT = "C(overall_pressure_start) + C(pos_group) + C(third_start) + C(start_grp) + " + " + ".join(CONTEXT_NUMERIC)
KEY = ["match_id", "event_id"]
MECHANISMS = {
    "lean_min_late": "Minimum lean just before t0",
    "com_forward": "Centre of mass ahead of the feet",
    "com_to_presser": "Centre of mass towards presser",
    "stagger_presser": "Feet staggered along presser axis",
    "approach_ball": "Moving to the ball (speed towards it)",
    "decel": "Braking before reception",
    "speed_pre": "Speed before reception",
    "head_body_offset": "Head turned away from hips",
    "touch_dist": "Ball far from foot after control",
    "ball_toward_presser": "Ball on the presser side",
}
FRAME_COLUMNS = KEY + [
    "rel_t", "pose_frame", "cx", "cy", "bx", "by", "trunk_lean", "arm_span",
    "head_ball", "head_down", "orient_goal", "midHip_x", "midHip_y", "o1_x",
    "o1_y", "ball_foot_dist", "head_heading", "hip_heading", "lAnkle_x",
    "lAnkle_y", "rAnkle_x", "rAnkle_y", "lWrist_z", "rWrist_z", "midHip_z",
]
OUTCOMES = {
    "retained": "Retention",
    "forward": "Forward pass",
    "epv": "Value (EPV)",
}
COLUMNS = ["signal", "label", "outcome", "n", "players", "effect", "CI low", "CI high", "p", "q (BH)", "status"]


def prepare(events_dir: Path, pose_dir: Path) -> pd.DataFrame:
    files = sorted(events_dir.glob("matches/*/*_dynamic_events.csv"))
    if not files:
        raise FileNotFoundError(f"No dynamic events file in {events_dir}")
    events = pd.concat((pd.read_csv(path, low_memory=False) for path in files), ignore_index=True)
    pp = events.loc[events.event_type.eq("player_possession") & events.end_type.notna()
                    & events.end_type.ne("unknown") & events.overall_pressure_start.notna()].copy()
    ids = set(pp.match_id.unique())
    if not POSE_MATCHES <= ids or len(ids - POSE_MATCHES) != 18:
        raise ValueError("The two pose matches and the 18 reference matches are required.")
    pp["pos_group"] = pp.player_position.map(POSITIONS).fillna("W")
    recovery = pp.start_type.eq("recovery") | pp.start_type.str.contains("interception", na=False)
    pp["start_grp"] = np.select([pp.start_type.eq("pass_reception"), recovery], ["reception", "recovery"], "other")
    for column in CONTEXT_NUMERIC:
        pp[column] = pp[column].fillna(pp.loc[~pp.match_id.isin(POSE_MATCHES), column].median())

    is_pass = pp.end_type.eq("pass")
    pp["retained"] = cies_retention(pp)          # the project's single retention label
    pp["forward"] = pass_forward(pp)              # completed or not, direction to the targeted teammate
    pp["epv"] = pp.possession_epv_delta_for
    other = pp.loc[~pp.match_id.isin(POSE_MATCHES)]
    pose = pp.loc[pp.match_id.isin(POSE_MATCHES)].copy()
    for outcome in OUTCOMES:
        training = other.dropna(subset=[outcome])
        formula = f"{outcome} ~ {CONTEXT}"
        if outcome == "epv":
            baseline = smf.ols(formula, training, missing="raise").fit()
            residual = pose.epv - baseline.predict(pose)
            pose["epv_z"] = residual / residual.std()
        else:
            baseline = smf.logit(formula, training, missing="raise").fit(disp=0)
            if not baseline.mle_retvals["converged"]:
                raise RuntimeError(f"The context model did not converge for {outcome}")
            pose[f"offset_{outcome}"] = logit(baseline.predict(pose).clip(1e-4, 1 - 1e-4))

    pose["duration"] = (pose.frame_end - pose.frame_start) / 10
    summary = load_table(pose_dir / "pose_possessions")
    if set(summary.match_id.unique()) != POSE_MATCHES:
        raise ValueError("The extraction must hold both body pose matches.")
    pose = pose.merge(summary, on=KEY, how="left", validate="one_to_one")
    frames = load_table(pose_dir / "pose_frames", columns=FRAME_COLUMNS)
    deep = deep_features(frames, pose[KEY + ["frame_start", "frame_end"]])
    return pose.merge(deep, on=KEY, how="left", validate="one_to_one")


def population(pose: pd.DataFrame, signal: str) -> pd.DataFrame:
    if signal in SIGNALS:
        _, family, moment = SIGNALS[signal]
        if moment in ("before", "timing") or signal == "back_foot_reception":
            pose = pose.loc[pose.start_type.eq("pass_reception")]
            if family == "Head":
                pose = pose.loc[pose.pose_cov_pre.ge(0.5)]
        if moment == "during":
            pose = pose.loc[pose.duration.ge(0.4)]
    return pose.loc[np.isfinite(pose[signal])]


def fit(data: pd.DataFrame, signal: str, outcome: str) -> dict:
    target = "epv_z" if outcome == "epv" else outcome
    columns = [target, "player_id", "team_shortname"]
    offset = f"offset_{outcome}"
    if outcome != "epv":
        columns.append(offset)
    subset = data.dropna(subset=columns).copy()
    result = dict(n=len(subset), players=subset.player_id.nunique())
    scale = data[signal].std()
    if (not np.isfinite(scale) or scale == 0 or subset[signal].nunique() < 2
            or result["players"] < 2 or subset[target].nunique() < 2):
        return {**result, "status": "Not enough data"}

    subset["x"] = (subset[signal] - data[signal].mean()) / scale
    formula = f"{target} ~ x + C(team_shortname)"
    if outcome == "epv":
        model = smf.ols(formula, subset, missing="raise")
    else:
        model = smf.glm(formula, subset, family=sm.families.Binomial(),
                        offset=subset[offset], missing="raise")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", PerfectSeparationWarning)
            model_fit = model.fit(cov_type="cluster", cov_kwds={"groups": subset.player_id})
    except (PerfectSeparationWarning, PerfectSeparationError, np.linalg.LinAlgError) as exc:
        return {**result, "status": type(exc).__name__}

    low, high = model_fit.conf_int().loc["x"]
    values = np.array([model_fit.params["x"], low, high])
    p_value = model_fit.pvalues["x"]
    if outcome != "epv":
        with np.errstate(over="ignore"):
            values = np.exp(values)
    if not getattr(model_fit, "converged", True) or not np.isfinite([*values, p_value]).all():
        return {**result, "status": "Unreliable estimate"}
    return {**result, "effect": values[0], "CI low": values[1], "CI high": values[2],
            "p": p_value, "status": "OK"}


def analyse(pose: pd.DataFrame) -> pd.DataFrame:
    catalogue = {**{key: value[0] for key, value in SIGNALS.items()}, **MECHANISMS}
    rows = []
    for signal, label in catalogue.items():
        data = population(pose, signal)
        for outcome in OUTCOMES:
            rows.append({"signal": signal, "label": label, "outcome": OUTCOMES[outcome], **fit(data, signal, outcome)})
    results = pd.DataFrame(rows).reindex(columns=COLUMNS)
    valid = results["p"].notna()
    if valid.any():
        results.loc[valid, "q (BH)"] = multipletests(results.loc[valid, "p"], method="fdr_bh")[1]
    return results


def format_number(value: float, probability: bool = False) -> str:
    if pd.isna(value):
        return "—"
    return f"{value:.4g}" if probability else f"{value:.3f}"


def table(headers, rows) -> str:
    return "\n".join("| " + " | ".join(map(str, row)) + " |" for row in (headers, ["---"] * len(headers), *rows))


def write_results(results: pd.DataFrame, root: Path) -> None:
    tested = int(results["p"].notna().sum())
    planned = len(results)
    rows = []
    for row in results.itertuples(index=False, name=None):
        formatted = [format_number(value, index >= 8) if 5 <= index <= 9 else value
                     for index, value in enumerate(row)]
        formatted[0] = f"`{formatted[0]}`"
        rows.append(formatted)
    appendix = root / "docs" / "appendix_all_signals.md"
    appendix.parent.mkdir(parents=True, exist_ok=True)
    appendix.write_text(
        f"""# Appendix: every body pose signal against every outcome

{len(results)} estimates: {len(SIGNALS) + len(MECHANISMS)} signals x {len(OUTCOMES)} outcomes. Benjamini-Hochberg correction over one family of **{tested} tests** with a computable p. 95% intervals are pointwise. Generated by `scripts/make_signal_appendix.py`.

- **Retention**: `possessions.cies_retention`. The team keeps the ball (completed pass, or the same team possession goes on), or the possession ends with a shot or a foul won; unknown ends are out of scope.
- **Forward pass**: `possessions.pass_forward`, among possessions ending with a pass, completed or not. SkillCorner's direction for completed passes; for failed and offside passes, the same 45 deg rule applied to the targeted teammate.
- **Value**: SkillCorner's `possession_epv_delta_for`, minus the context model prediction, in standard deviations.

Context models are fitted on the 18 matches without pose (start variables only) and used as offsets. Associations are estimated on the two body pose matches with a team fixed effect and errors clustered by player. Effects are per standard deviation of the signal: odds ratios for retention and forward passes, SD of residual EPV for value. All pressure levels are pooled here: factors that only matter under high pressure, such as trunk lean, are tested on their own population in notebook 09. A larger hip-to-goal angle means hips **less** open to the opponent goal.

{table(COLUMNS, rows)}
""",
        encoding="utf-8",
    )
    print(f"{tested} tests corrected / {len(results)} planned -> {appendix}")
    print(results["status"].value_counts().to_string())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data" / "skillcorner")
    parser.add_argument("--pose-dir", type=Path, default=ROOT / "data" / "derived")
    args = parser.parse_args()
    write_results(analyse(prepare(args.data_dir, args.pose_dir)), ROOT)


if __name__ == "__main__":
    main()
