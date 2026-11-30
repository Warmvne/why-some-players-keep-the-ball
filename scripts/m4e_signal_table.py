"""Generate the M4e appendix and Table 1 from the project extraction."""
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

from pose_explore import SIGNALS, deep_features, load_table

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
    "lean_min_late": "Inclinaison minimale autour de t0",
    "com_forward": "Bassin projeté devant les appuis",
    "com_to_presser": "Bassin projeté vers le presseur",
    "stagger_presser": "Appuis décalés dans l’axe du presseur",
    "approach_ball": "Vitesse vers le ballon",
    "decel": "Freinage à l’approche de la réception",
    "speed_pre": "Vitesse avant la réception",
    "head_body_offset": "Orientation de la tête par rapport au bassin",
    "touch_dist": "Distance ballon–pied après le contrôle",
    "ball_toward_presser": "Ballon placé côté presseur",
}
FRAME_COLUMNS = KEY + [
    "rel_t", "pose_frame", "cx", "cy", "bx", "by", "trunk_lean", "arm_span",
    "head_ball", "head_down", "orient_goal", "midHip_x", "midHip_y", "o1_x",
    "o1_y", "ball_foot_dist", "head_heading", "hip_heading", "lAnkle_x",
    "lAnkle_y", "rAnkle_x", "rAnkle_y", "lWrist_z", "rWrist_z", "midHip_z",
]
OUTCOMES = {
    "retained_cies": "Conservation · CIES",
    "retained_strict": "Conservation · strict",
    "forward": "Passe vers l’avant",
    "epv": "Valeur créée",
}
V1 = {
    "trunk_lean_t0": "Inclinaison du tronc",
    "arm_span_t0": "Envergure des bras",
    "orient_goal_t0": "Angle bassin–but (plus grand = moins orienté vers le but)",
    "lean_to_presser_t0": "Inclinaison du tronc vers le presseur",
    "shield_angle_t0": "Protection du ballon",
}
COLUMNS = ["signal", "libellé", "issue", "n", "joueurs", "effet", "IC 95 % bas", "IC 95 % haut", "p", "q BH", "statut"]


def prepare(events_dir: Path, pose_dir: Path) -> pd.DataFrame:
    files = sorted(events_dir.glob("matches/*/*_dynamic_events.csv"))
    if not files:
        raise FileNotFoundError(f"Aucun fichier Dynamic Events dans {events_dir}")
    events = pd.concat((pd.read_csv(path, low_memory=False) for path in files), ignore_index=True)
    pp = events.loc[events.event_type.eq("player_possession") & events.end_type.notna()
                    & events.end_type.ne("unknown") & events.overall_pressure_start.notna()].copy()
    ids = set(pp.match_id.unique())
    if not POSE_MATCHES <= ids or len(ids - POSE_MATCHES) != 18:
        raise ValueError("Les deux matchs avec pose et les 18 matchs de référence sont requis.")
    pp["pos_group"] = pp.player_position.map(POSITIONS).fillna("W")
    recovery = pp.start_type.eq("recovery") | pp.start_type.str.contains("interception", na=False)
    pp["start_grp"] = np.select([pp.start_type.eq("pass_reception"), recovery], ["reception", "recovery"], "other")
    for column in CONTEXT_NUMERIC:
        pp[column] = pp[column].fillna(pp.loc[~pp.match_id.isin(POSE_MATCHES), column].median())

    is_pass = pp.end_type.eq("pass")
    successful = is_pass & pp.pass_outcome.eq("successful")
    kept_strict = successful | pp.end_type.isin(["shot", "foul_suffered"])
    pp["retained_strict"] = kept_strict.astype(float)
    pp["retained_cies"] = (kept_strict | pp.last_player_possession_in_team_possession.eq(False)).astype(float)
    pp["forward"] = pp.pass_direction.eq("forward").astype(float).where(is_pass & pp.pass_direction.notna())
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
                raise RuntimeError(f"Le modèle de contexte n’a pas convergé pour {outcome}")
            pose[f"offset_{outcome}"] = logit(baseline.predict(pose).clip(1e-4, 1 - 1e-4))

    pose["duration"] = (pose.frame_end - pose.frame_start) / 10
    summary = load_table(pose_dir / "pose_possessions")
    if set(summary.match_id.unique()) != POSE_MATCHES:
        raise ValueError("L’extraction doit contenir les deux matchs Body Pose.")
    pose = pose.merge(summary, on=KEY, how="left", validate="one_to_one")
    frames = load_table(pose_dir / "pose_frames", columns=FRAME_COLUMNS)
    deep = deep_features(frames, pose[KEY + ["frame_start", "frame_end"]])
    return pose.merge(deep, on=KEY, how="left", validate="one_to_one")


def population(pose: pd.DataFrame, signal: str) -> pd.DataFrame:
    if signal in SIGNALS:
        _, family, moment = SIGNALS[signal]
        if moment in ("avant", "timing") or signal == "back_foot_reception":
            pose = pose.loc[pose.start_type.eq("pass_reception")]
            if family == "Tête":
                pose = pose.loc[pose.pose_cov_pre.ge(0.5)]
        if moment == "pendant":
            pose = pose.loc[pose.duration.ge(0.4)]
    return pose.loc[np.isfinite(pose[signal])]


def fit(data: pd.DataFrame, signal: str, outcome: str) -> dict:
    target = "epv_z" if outcome == "epv" else outcome
    columns = [target, "player_id", "team_shortname"]
    offset = f"offset_{outcome}"
    if outcome != "epv":
        columns.append(offset)
    subset = data.dropna(subset=columns).copy()
    result = dict(n=len(subset), joueurs=subset.player_id.nunique())
    scale = data[signal].std()
    if (not np.isfinite(scale) or scale == 0 or subset[signal].nunique() < 2
            or result["joueurs"] < 2 or subset[target].nunique() < 2):
        return {**result, "statut": "Données insuffisantes"}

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
        return {**result, "statut": type(exc).__name__}

    low, high = model_fit.conf_int().loc["x"]
    values = np.array([model_fit.params["x"], low, high])
    p_value = model_fit.pvalues["x"]
    if outcome != "epv":
        with np.errstate(over="ignore"):
            values = np.exp(values)
    if not getattr(model_fit, "converged", True) or not np.isfinite([*values, p_value]).all():
        return {**result, "statut": "Estimation non fiable"}
    return {**result, "effet": values[0], "IC 95 % bas": values[1], "IC 95 % haut": values[2],
            "p": p_value, "statut": "OK"}


def analyse(pose: pd.DataFrame) -> pd.DataFrame:
    catalogue = {**{key: value[0] for key, value in SIGNALS.items()}, **MECHANISMS}
    rows = []
    for signal, label in catalogue.items():
        data = population(pose, signal)
        for outcome in OUTCOMES:
            rows.append({"signal": signal, "libellé": label, "issue": OUTCOMES[outcome], **fit(data, signal, outcome)})
    results = pd.DataFrame(rows).reindex(columns=COLUMNS)
    valid = results["p"].notna()
    if valid.any():
        results.loc[valid, "q BH"] = multipletests(results.loc[valid, "p"], method="fdr_bh")[1]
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
    appendix = root / "docs" / "annexe_m4e.md"
    appendix.parent.mkdir(parents=True, exist_ok=True)
    appendix.write_text(
        f"""# Annexe M4e — Associations entre Body Pose et issues de possession

L’annexe présente {len(results)} estimations prévues pour 35 signaux et trois issues. La conservation est estimée sous deux labels, ce qui donne 35 × (2 + 1 + 1) = 140 tests prévus. La correction de Benjamini–Hochberg utilise une seule famille de **{tested} tests** avec p calculable. Les IC à 95 % sont individuels. Le tableau 1 reprend cinq signaux issus de la synthèse du notebook 09 et leurs résultats ci-dessous, sans tests supplémentaires.

- **Conservation, proxy CIES**. Passe réussie, possession individuelle suivie d’une autre possession de la même équipe selon le marqueur SkillCorner, tir ou faute obtenue. Il s’agit du proxy du notebook 08, fondé sur la possession individuelle. Le CIES MR 93 étudie des épisodes de pression.
- **Conservation, strict**. Passe réussie, tir ou faute obtenue, selon le notebook 01.
- **Passe vers l’avant**. Passe dont `pass_direction` vaut `forward`, parmi les possessions terminées par une passe de direction connue.
- **Valeur créée**. Variation d’EPV pour l’équipe en possession, `possession_epv_delta_for`, après retrait de la prédiction du modèle de contexte.

Les modèles de contexte sont ajustés sur les 18 matchs sans pose avec les variables initiales des notebooks 08 et 09. Les associations sont estimées dans les deux matchs Body Pose, avec effet fixe équipe et erreurs-types groupées par joueur. Pour la conservation et les passes vers l’avant, l’effet est un odds ratio pour une hausse d’un écart-type du signal. Pour la valeur, l’effet est exprimé en écarts-types du résidu d’EPV pour la même hausse. Un rapport de 1 ou un effet EPV de 0 correspond à l’absence d’association dans le modèle. L’effectif correspond à l’échantillon effectivement ajusté.

Le catalogue combine les 25 signaux de 08 avec les 10 nouveaux signaux de 09. On conserve les filtres de population du notebook 08 pour ses 25 signaux. Pour les 10 autres, on utilise les valeurs exploitables des fenêtres calculées dans 09. Les estimations regroupent les niveaux de pression et contrôlent le niveau initial. Elles sont exploratoires, en particulier pour les mesures prises pendant la possession. Un angle plus élevé vers le but traduit un bassin **moins** orienté vers le but.

{table(COLUMNS, rows)}
""",
        encoding="utf-8",
    )

    selected = results.set_index(["signal", "issue"])
    summary = []
    for signal, label in V1.items():
        cells = [label]
        for issue in OUTCOMES.values():
            row = selected.loc[signal, issue]
            if row["statut"] != "OK":
                cells.append("—")
                continue
            effect, low, high = (format_number(row[k]) for k in ["effet", "IC 95 % bas", "IC 95 % haut"])
            cells.append(f"{effect} [{low} ; {high}], q={format_number(row['q BH'], True)}")
        summary.append(cells)
    start, end = "<!-- M4e:start -->", "<!-- M4e:end -->"
    block = f"""{start}

### Tableau 1 — Cinq signaux Body Pose retenus pour V1

**{tested} tests** corrigés ensemble par Benjamini–Hochberg ({planned} prévus). Les deux labels concernent uniquement la conservation. Le tableau présente l’effet pour un écart-type du signal, l’IC à 95 % et q. Les effets sont des odds ratios pour la conservation et la passe vers l’avant, et des écarts-types d’EPV résiduelle pour la valeur. Les estimations regroupent les niveaux de pression, avec ajustement pour la pression initiale.

{table(("Facteur", *OUTCOMES.values()), summary)}

Les valeurs de p, les effectifs, les définitions et le catalogue complet figurent dans l’[annexe M4e](docs/annexe_m4e.md).

Commandes de reproduction depuis la racine du dépôt.

```sh
uv sync --frozen
uv run --frozen python scripts/download_data.py --no-tracking
uv run --frozen python scripts/run_extraction.py
uv run --frozen python scripts/m4e_signal_table.py
```

Les deux dernières commandes acceptent des chemins de données personnalisés. L’extraction et les données restent dans des dossiers ignorés par Git.

{end}"""
    readme = root / "README.md"
    old = readme.read_text(encoding="utf-8")
    if old.count(start) != old.count(end) or old.count(start) > 1:
        raise ValueError("Délimiteurs M4e incohérents dans le README.")
    if start in old:
        before, rest = old.split(start, 1)
        _, after = rest.split(end, 1)
        new = before + block + after
    else:
        new = old.rstrip() + "\n\n" + block + "\n"
    readme.write_text(new, encoding="utf-8")
    print(f"{tested} tests corrigés / {len(results)} estimations prévues")
    print(results["statut"].value_counts().to_string())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data" / "skillcorner")
    parser.add_argument("--pose-dir", type=Path, default=ROOT / "data" / "derived")
    args = parser.parse_args()
    write_results(analyse(prepare(args.data_dir, args.pose_dir)), ROOT)


if __name__ == "__main__":
    main()
