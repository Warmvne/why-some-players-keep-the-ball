"""Unit tests of the body pose signals and labels, on hand-made inputs (no data needed)."""
import numpy as np
import pandas as pd
import pytest

from analytics_cup import posture
from analytics_cup.possessions import cies_retention, pass_forward
from analytics_cup.signals import _angle3, _episodes, _perp_heading, _wrap


def joint(x, y, z, err=5.0):
    return {"xyz": [x, y, z], "p90_mae_cm": err}


def test_trunk_lean_upright_and_tilted():
    upright = {"neck": joint(0, 0, 0.5), "midHip": joint(0, 0, 0)}
    tilted = {"neck": joint(0.5 * np.sin(np.radians(30)), 0, 0.5 * np.cos(np.radians(30))), "midHip": joint(0, 0, 0)}
    assert posture.trunk_lean(upright) == pytest.approx(0.0)
    assert posture.trunk_lean(tilted) == pytest.approx(30.0)


def test_trunk_lean_ignores_imprecise_joints():
    noisy = {"neck": joint(0.2, 0, 0.5, err=40), "midHip": joint(0, 0, 0)}
    assert np.isnan(posture.trunk_lean(noisy))


def test_hip_heading_faces_forward():
    # left hip at +y, right hip at -y: the player faces +x (the opponent goal after orientation)
    assert _perp_heading(0.0, 0.15, 0.0, -0.15) == pytest.approx(0.0)
    # turned to face their own goal
    assert abs(_perp_heading(0.0, -0.15, 0.0, 0.15)) == pytest.approx(180.0)


def test_wrap_and_angle3():
    assert _wrap(190) == pytest.approx(-170)
    assert _wrap(-180) == pytest.approx(-180)
    right = _angle3(*np.array([[1.0], [0.0], [0.0]]), *np.array([[0.0], [0.0], [0.0]]), *np.array([[0.0], [1.0], [0.0]]))
    assert float(np.squeeze(right)) == pytest.approx(90.0)


def test_scans_need_three_frames_away_from_the_ball():
    head_to_ball = [10, 70, 75, 80, 20, 65, 66, 15, 90, 95, 100, 110]
    assert posture.count_scans(head_to_ball) == 2           # the 2-frame turn does not count
    assert _episodes(np.abs(head_to_ball) >= 60, 3) == (2, 11)


def test_cies_retention_label():
    poss = pd.DataFrame({
        "end_type": ["pass", "pass", "possession_loss", "shot", "foul_suffered", "unknown", "clearance"],
        "pass_outcome": ["successful", "unsuccessful", None, None, None, None, None],
        "last_player_possession_in_team_possession": [True, True, True, True, True, True, False],
    })
    assert cies_retention(poss).tolist()[:5] == [1.0, 0.0, 0.0, 1.0, 1.0]
    assert np.isnan(cies_retention(poss).iloc[5])          # unknown end: out of scope
    assert cies_retention(poss).iloc[6] == 1.0              # the team possession goes on


def test_pass_forward_uses_target_for_failed_passes():
    poss = pd.DataFrame({
        "end_type": ["pass", "pass", "pass", "shot"],
        "pass_direction": ["forward", None, None, None],
        "x_end": [0.0, 0.0, 0.0, 0.0], "y_end": [0.0, 0.0, 0.0, 0.0],
        "player_targeted_x_pass": [np.nan, 10.0, -10.0, np.nan],
        "player_targeted_y_pass": [np.nan, 2.0, 0.0, np.nan],
    })
    out = pass_forward(poss)
    assert out.tolist()[:3] == [1.0, 1.0, 0.0]
    assert np.isnan(out.iloc[3])
