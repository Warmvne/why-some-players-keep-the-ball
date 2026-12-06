"""Download and load SkillCorner open data (A-League 2024/25) from GitHub.

    uv run download-skillcorner                 # all 20 matches + aggregates
    uv run download-skillcorner --matches 1925299 1996435
    uv run download-skillcorner --no-tracking   # skip the ~100 MB tracking files
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Iterable, Iterator
from pathlib import Path

import pandas as pd
import requests
from tqdm import tqdm

from analytics_cup.config import (
    AGGREGATE_FILES,
    LFS_URL,
    MATCH_FILES,
    MATCH_IDS,
    POSE_SAMPLE_REPO_PATH,
    RAW_URL,
    SKILLCORNER_DIR,
)

_LFS_POINTER_PREFIX = b"version https://git-lfs"
_CHUNK = 1 << 20


def _stream_to(url: str, dest: Path, desc: str) -> bool:
    """Stream ``url`` to ``dest`` atomically. Returns False on 404."""
    with requests.get(url, stream=True, timeout=60) as r:
        if r.status_code == 404:
            return False
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0)) or None
        tmp = dest.with_suffix(dest.suffix + ".part")
        with open(tmp, "wb") as fh, tqdm(
            total=total, unit="B", unit_scale=True, desc=desc, leave=False
        ) as bar:
            for chunk in r.iter_content(_CHUNK):
                fh.write(chunk)
                bar.update(len(chunk))
    tmp.replace(dest)
    return True


def _is_lfs_pointer(path: Path) -> bool:
    if path.stat().st_size > 1024:
        return False
    return path.read_bytes().startswith(_LFS_POINTER_PREFIX)


def download_file(repo_path: str, dest: Path, force: bool = False) -> Path:
    """Download one file of the SkillCorner repo, resolving Git LFS pointers."""
    if dest.exists() and not force and not _is_lfs_pointer(dest):
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not _stream_to(f"{RAW_URL}/{repo_path}", dest, dest.name):
        raise FileNotFoundError(repo_path)
    if _is_lfs_pointer(dest):
        _stream_to(f"{LFS_URL}/{repo_path}", dest, dest.name)
    return dest


def download(
    match_ids: Iterable[int] = MATCH_IDS,
    tracking: bool = True,
    aggregates: bool = True,
    force: bool = False,
) -> None:
    download_file("data/matches.json", SKILLCORNER_DIR / "matches.json", force)
    download_file(POSE_SAMPLE_REPO_PATH, pose_sample_path(), force)
    if aggregates:
        for name in AGGREGATE_FILES:
            download_file(f"data/aggregates/{name}", SKILLCORNER_DIR / "aggregates" / name, force)
    for mid in tqdm(list(match_ids), desc="matches", unit="match"):
        for pattern in MATCH_FILES:
            name = pattern.format(id=mid)
            if not tracking and "tracking" in name:
                continue
            download_file(f"data/matches/{mid}/{name}", match_dir(mid) / name, force)


# --- Loaders -----------------------------------------------------------------

def pose_sample_path() -> Path:
    """Local path of the official body pose sample (12.3 s of match 1925299)."""
    return SKILLCORNER_DIR / POSE_SAMPLE_REPO_PATH.removeprefix("data/")


def match_dir(match_id: int) -> Path:
    return SKILLCORNER_DIR / "matches" / str(match_id)


def _require(path: Path) -> Path:
    if not path.exists():
        raise FileNotFoundError(f"{path} not found - run `uv run download-skillcorner` first.")
    return path


def load_matches() -> pd.DataFrame:
    with open(_require(SKILLCORNER_DIR / "matches.json"), encoding="utf-8") as fh:
        return pd.json_normalize(json.load(fh))


def load_match_metadata(match_id: int) -> dict:
    with open(_require(match_dir(match_id) / f"{match_id}_match.json"), encoding="utf-8") as fh:
        return json.load(fh)


def load_players(match_id: int) -> pd.DataFrame:
    """One row per player in the match sheet (id, name, team, role...)."""
    return pd.json_normalize(load_match_metadata(match_id)["players"])


def load_dynamic_events(match_id: int) -> pd.DataFrame:
    return pd.read_csv(_require(match_dir(match_id) / f"{match_id}_dynamic_events.csv"), low_memory=False)


def load_phases_of_play(match_id: int) -> pd.DataFrame:
    return pd.read_csv(_require(match_dir(match_id) / f"{match_id}_phases_of_play.csv"))


def iter_tracking(match_id: int) -> Iterator[dict]:
    """Stream raw tracking frames (10 fps) one by one."""
    path = _require(match_dir(match_id) / f"{match_id}_tracking_extrapolated.jsonl")
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def load_tracking(match_id: int) -> pd.DataFrame:
    """Long-format tracking: one row per (frame, player), plus ball columns."""
    rows = []
    for fr in iter_tracking(match_id):
        ball = fr.get("ball_data") or {}
        poss = fr.get("possession") or {}
        base = {
            "frame": fr["frame"],
            "timestamp": fr.get("timestamp"),
            "period": fr.get("period"),
            "ball_x": ball.get("x"),
            "ball_y": ball.get("y"),
            "ball_z": ball.get("z"),
            "possession_player_id": poss.get("player_id"),
            "possession_group": poss.get("group"),
        }
        for p in fr.get("player_data") or []:
            rows.append({**base, "player_id": p["player_id"], "x": p["x"], "y": p["y"],
                         "is_detected": p.get("is_detected")})
    return pd.DataFrame(rows)


def load_aggregates(kind: str = "physical") -> pd.DataFrame:
    """kind in {'physical', 'passing', 'obr'}."""
    name = f"aus1league_{kind}aggregates_20242025.csv"
    return pd.read_csv(_require(SKILLCORNER_DIR / "aggregates" / name))


# --- CLI ---------------------------------------------------------------------

def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Download SkillCorner open data (football).")
    ap.add_argument("--matches", type=int, nargs="*", default=MATCH_IDS)
    ap.add_argument("--no-tracking", action="store_true", help="skip tracking files")
    ap.add_argument("--no-aggregates", action="store_true")
    ap.add_argument("--force", action="store_true", help="re-download existing files")
    a = ap.parse_args(argv)
    download(a.matches, tracking=not a.no_tracking, aggregates=not a.no_aggregates, force=a.force)
    print(f"SkillCorner data ready in {SKILLCORNER_DIR}")


if __name__ == "__main__":
    main()
