"""End-to-end checks on the real data. Skipped when the data or the extraction are not there (they are never
committed): run scripts/download_data.py and scripts/run_extraction.py first."""
import os

import pytest

from analytics_cup import analysis as an
from analytics_cup import signals

DERIVED = "data/derived/pose_possessions.parquet"
POSE = "data/bodypose"

needs_extraction = pytest.mark.skipif(not os.path.exists(DERIVED), reason="pose extraction not found")


@pytest.mark.skipif(not os.path.isdir(POSE), reason="body pose files not found")
def test_extraction_runs_on_the_first_frames():
    pf, ff = signals.extract_match("data/skillcorner", POSE, 1925299, max_frames=2000)
    assert len(ff) > 0 and {"match_id", "event_id", "trunk_lean"} <= set(ff.columns)
    assert (pf.match_id == 1925299).all()


@needs_extraction
def test_pose_sample_size():
    pose = an.load_pose_sample()
    assert len(pose) == 1832
    assert int(pose.hp.sum()) == 419


@needs_extraction
def test_trunk_factor_matches_the_write_up():
    pose = an.load_pose_sample()
    r = an.factor_effect(an.population(pose, "high_pressure"), "trunk_lean_t0")
    assert r["n"] == 411
    assert r["OR"] == pytest.approx(1.394, abs=0.002)
