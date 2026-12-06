"""Checks on the official SkillCorner body pose sample (one 12.3 s phase of play of match 1925299, about 2 MB).

``scripts/download_data.py`` fetches it with the open data (``analytics_cup.skillcorner.pose_sample_path``).
Skipped when it is not there. The counts come from the SkillCorner README of the sample.
"""
import numpy as np
import pytest

from analytics_cup import signals
from analytics_cup.skillcorner import pose_sample_path

SAMPLE = pose_sample_path()
pytestmark = pytest.mark.skipif(not SAMPLE.exists(), reason="official pose sample not downloaded")


@pytest.fixture(scope="module")
def records():
    return list(signals.iter_pose_records(str(SAMPLE)))


def test_sample_reads_as_documented(records):
    assert len(records) == 309                                   # pose frames
    joints = sum(len(p.get("joints") or {}) for r in records for p in r.get("player_data") or [])
    assert joints == 143_637                                     # joint observations
    assert {r["period"] for r in records} == {2}
    names = {n for r in records for p in r["player_data"] for n in (p.get("joints") or {})}
    assert set(signals.JOINTS) <= names


def test_trunk_lean_and_facing_on_real_skeletons(records):
    leans, norms = [], []
    for r in records:
        for p in r["player_data"]:
            if p.get("joints"):
                leans.append(signals.trunk_lean(p["joints"]))
                f = signals.facing_vector(p["joints"])
                if np.isfinite(f).all():
                    norms.append(np.linalg.norm(f))
    leans = np.array(leans)
    ok = leans[np.isfinite(leans)]
    assert len(ok) > 0.5 * len(leans)                            # most skeletons have a precise neck and mid-hip
    assert 0 <= ok.min() and ok.max() < 90                       # degrees from the vertical
    assert np.median(ok) < 30                                    # mostly upright players
    assert np.allclose(norms, 1.0)                               # facing direction is a unit vector
