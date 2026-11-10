"""Download the SkillCorner Body Pose (Hugging Face) and read it in streaming.

Two matches, ~620 MB zipped / ~3.3 GB of JSONL each (~6.6 GB total).
The data is never committed: it lives under ``data/bodypose/``.

    uv run download-bodypose                    # both matches
    uv run download-bodypose --matches 1925299
    uv run download-bodypose --keep-zip         # keep the downloaded archive

Each archive is checked against its sha256, then its JSONL is streamed out of
the zip into ``<match_id>.jsonl.gz`` (constant memory, never 3.3 GB on disk),
and the zip is deleted. Read it back frame by frame with :func:`iter_pose`.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import shutil
import zipfile
from collections.abc import Iterable, Iterator
from pathlib import Path

import pandas as pd
from huggingface_hub import hf_hub_download
from tqdm import tqdm

from analytics_cup.config import (
    BODYPOSE_DIR,
    BODYPOSE_FILES,
    BODYPOSE_MATCH_IDS,
    HF_DATASET,
    HF_REVISION,
)

_CHUNK = 1 << 20


def gz_path(match_id: int) -> Path:
    return BODYPOSE_DIR / f"{match_id}.jsonl.gz"


def zip_path(match_id: int) -> Path:
    return BODYPOSE_DIR / BODYPOSE_FILES[match_id]["file"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh, tqdm(
        total=path.stat().st_size, unit="B", unit_scale=True, desc=f"sha256 {path.name}", leave=False
    ) as bar:
        while chunk := fh.read(_CHUNK):
            h.update(chunk)
            bar.update(len(chunk))
    return h.hexdigest()


def download_zip(match_id: int, force: bool = False) -> Path:
    """Fetch the archive from Hugging Face (resumable) and verify its checksum."""
    meta = BODYPOSE_FILES[match_id]
    path = zip_path(match_id)
    if force or not (path.exists() and path.stat().st_size == meta["size_bytes"]):
        path = Path(
            hf_hub_download(
                repo_id=HF_DATASET,
                repo_type="dataset",
                filename=meta["file"],
                revision=HF_REVISION,
                local_dir=BODYPOSE_DIR,
                force_download=force,
            )
        )
    if sha256(path) != meta["sha256"]:
        raise RuntimeError(f"Checksum mismatch for {path}: delete it and re-run.")
    return path


def extract_to_gz(archive: Path, dest: Path, compresslevel: int = 5) -> Path:
    """Stream the single .jsonl inside ``archive`` into a gzip file."""
    tmp = dest.with_suffix(dest.suffix + ".part")
    with zipfile.ZipFile(archive) as zf:
        member = next(m for m in zf.infolist() if m.filename.endswith(".jsonl"))
        with zf.open(member) as src, gzip.open(tmp, "wb", compresslevel=compresslevel) as out, tqdm(
            total=member.file_size, unit="B", unit_scale=True, desc=f"extract {member.filename}"
        ) as bar:
            while chunk := src.read(_CHUNK):
                out.write(chunk)
                bar.update(len(chunk))
    tmp.replace(dest)
    return dest


def download(match_ids: Iterable[int] = BODYPOSE_MATCH_IDS, keep_zip: bool = False,
             force: bool = False) -> None:
    BODYPOSE_DIR.mkdir(parents=True, exist_ok=True)
    for mid in match_ids:
        if mid not in BODYPOSE_FILES:
            raise ValueError(f"No body pose for match {mid}; available: {BODYPOSE_MATCH_IDS}")
        dest = gz_path(mid)
        if dest.exists() and not force:
            print(f"[{mid}] already extracted: {dest}")
            continue
        print(f"[{mid}] {BODYPOSE_FILES[mid]['fixture']}")
        archive = download_zip(mid, force=force)
        extract_to_gz(archive, dest)
        if not keep_zip:
            archive.unlink()
            shutil.rmtree(BODYPOSE_DIR / ".cache", ignore_errors=True)
        print(f"[{mid}] ready: {dest}")


# --- Readers -----------------------------------------------------------------

def iter_pose(match_id: int) -> Iterator[dict]:
    """Stream pose frames (25 fps) one by one, in constant memory.

    Reads ``<match_id>.jsonl.gz``, or falls back to the zip if it was kept.
    """
    gz = gz_path(match_id)
    if gz.exists():
        with gzip.open(gz, "rt", encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    yield json.loads(line)
        return
    archive = zip_path(match_id)
    if not archive.exists():
        raise FileNotFoundError(f"No body pose for {match_id} - run `uv run download-bodypose` first.")
    with zipfile.ZipFile(archive) as zf:
        member = next(m for m in zf.namelist() if m.endswith(".jsonl"))
        with zf.open(member) as fh:
            for line in fh:
                if line.strip():
                    yield json.loads(line)


def joints_to_frame(frames: Iterable[dict], max_mae_cm: float | None = None,
                    every: int = 1) -> pd.DataFrame:
    """Flatten pose frames to one row per (frame, player, joint).

    ``every=5`` keeps only pose frames aligned with even tracking frames.
    ``max_mae_cm`` drops joints whose p90 error exceeds the threshold.
    A full match is ~45 M joint rows: filter frames (period, phase...) first.
    """
    rows = []
    for fr in frames:
        if fr["frame"] % every:
            continue
        for p in fr.get("player_data") or []:
            joints = p.get("joints")
            if not joints:
                continue
            for name, j in joints.items():
                err = j.get("p90_mae_cm")
                if max_mae_cm is not None and err is not None and err > max_mae_cm:
                    continue
                x, y, z = j["xyz"]
                rows.append((fr["frame"], fr.get("period"), p["player_id"], name, x, y, z, err))
    return pd.DataFrame(
        rows, columns=["frame", "period", "player_id", "joint", "x", "y", "z", "p90_mae_cm"]
    )


# --- CLI ---------------------------------------------------------------------

def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Download SkillCorner Body Pose from Hugging Face.")
    ap.add_argument("--matches", type=int, nargs="*", default=BODYPOSE_MATCH_IDS)
    ap.add_argument("--keep-zip", action="store_true", help="keep the .zip after extraction")
    ap.add_argument("--force", action="store_true", help="re-download and re-extract")
    a = ap.parse_args(argv)
    download(a.matches, keep_zip=a.keep_zip, force=a.force)


if __name__ == "__main__":
    main()
