"""Paths and pinned data sources.

Data never lives in git: everything is written under ``DATA_DIR`` (``./data`` by
default, ignored by .gitignore). Override with the ``ANALYTICS_CUP_DATA``
environment variable to store it elsewhere (e.g. an external drive).
"""

from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("ANALYTICS_CUP_DATA", REPO_ROOT / "data")).resolve()

SKILLCORNER_DIR = DATA_DIR / "skillcorner"
BODYPOSE_DIR = DATA_DIR / "bodypose"

# --- SkillCorner open data (GitHub) -----------------------------------------
# Pinned to a commit so results are reproducible even if upstream changes.
SKILLCORNER_REPO = "SkillCorner/opendata"
SKILLCORNER_REF = "4340d274572876239c154c90bc507a9b3250a656"
RAW_URL = f"https://raw.githubusercontent.com/{SKILLCORNER_REPO}/{SKILLCORNER_REF}"
# Tracking files are stored with Git LFS: raw.githubusercontent only serves the
# pointer, the actual content is on media.githubusercontent.
# Official body pose sample of SkillCorner (one phase of play of 1925299, about 2 MB): used by the unit tests.
POSE_SAMPLE_REPO_PATH = "data/bodypose/sample_1925299_phase406.jsonl.gz"
LFS_URL = f"https://media.githubusercontent.com/media/{SKILLCORNER_REPO}/{SKILLCORNER_REF}"

# A-League 2024/25 matches with tracking + dynamic events + phases of play.
MATCH_IDS: list[int] = [
    1874553, 1886347, 1899585, 1925299, 1927964,
    1953632, 1959846, 1986691, 1996435, 1996436,
    2006229, 2006363, 2007448, 2007721, 2010085,
    2011166, 2013725, 2015213, 2016236, 2017461,
]

MATCH_FILES = [
    "{id}_match.json",
    "{id}_dynamic_events.csv",
    "{id}_phases_of_play.csv",
    "{id}_tracking_extrapolated.jsonl",
]

AGGREGATE_FILES = [
    "aus1league_physicalaggregates_20242025.csv",
    "aus1league_passingaggregates_20242025.csv",
    "aus1league_obraggregates_20242025.csv",
]

# --- Body Pose (Hugging Face) -----------------------------------------------
HF_DATASET = "SkillCorner/opendata-bodypose"
HF_REVISION = "main"
BODYPOSE_FPS = 25
TRACKING_FPS = 10

# sha256 / sizes from SkillCorner/opendata data/bodypose/MANIFEST.json
BODYPOSE_FILES: dict[int, dict] = {
    1925299: {
        "file": "raw/1925299.jsonl.zip",
        "size_bytes": 623408231,
        "sha256": "0415665098d594fb5681815000f7a6312037788a3237910a9f41bb8de5c336a0",
        "fixture": "Brisbane Roar v Perth Glory",
    },
    1996435: {
        "file": "raw/1996435.jsonl.zip",
        "size_bytes": 644327811,
        "sha256": "64bcab2be9776172d062521d9a97e0e6f391fc9cacb331f9e42a6fe88cf8434b",
        "fixture": "Sydney FC v Adelaide United",
    },
}
BODYPOSE_MATCH_IDS = list(BODYPOSE_FILES)

JOINTS = [
    "nose", "neck", "lEye", "rEye", "lEar", "rEar",
    "lShoulder", "rShoulder", "lElbow", "rElbow", "lWrist", "rWrist",
    "lThumb", "rThumb", "lPinky", "rPinky",
    "midHip", "lHip", "rHip", "lKnee", "rKnee", "lAnkle", "rAnkle",
    "lHeel", "rHeel", "lBigToe", "rBigToe", "lSmallToe", "rSmallToe",
]


def pose_frame_to_tracking(pose_frame: int) -> float:
    """Pose is 25 fps, tracking 10 fps: tracking_frame = pose_frame / 2.5."""
    return pose_frame / 2.5


def tracking_frame_to_pose(tracking_frame: int) -> float:
    return tracking_frame * 2.5
