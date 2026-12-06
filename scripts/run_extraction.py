"""Extract the pose signals used by the analysis (run where the pose files are).

    uv run python scripts/run_extraction.py      (from the repo root; about 1 to 2 min per match)
    options: --data-dir data/skillcorner --pose-dir data/bodypose --out data/derived

--pose-dir holds 1925299.jsonl.gz and 1996435.jsonl.gz (or .zip / .jsonl) downloaded from
Hugging Face (SkillCorner/opendata-bodypose). Outputs in --out:
  pose_possessions.parquet  one row per possession (about 2,000 rows, < 1 MB)
  pose_frames.parquet       series from -3 s to +1 s around each possession (signals + joints)
The work is done by ``analytics_cup.signals.extract_all``.
"""
import argparse

from analytics_cup.signals import extract_all


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data-dir", default="data/skillcorner"); ap.add_argument("--pose-dir", default="data/bodypose")
    ap.add_argument("--out", default="data/derived"); ap.add_argument("--max-frames", type=int, default=None)
    a = ap.parse_args()
    for path in extract_all(a.data_dir, a.pose_dir, a.out, max_frames=a.max_frames):
        print("Written:", path)


if __name__ == "__main__":
    main()
