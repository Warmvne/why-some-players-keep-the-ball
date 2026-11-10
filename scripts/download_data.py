"""Download everything needed to reproduce the analysis (nothing is committed).

    uv run python scripts/download_data.py              # SkillCorner + Body Pose
    uv run python scripts/download_data.py --no-bodypose
"""

from __future__ import annotations

import argparse

from analytics_cup import bodypose, skillcorner
from analytics_cup.config import BODYPOSE_MATCH_IDS, DATA_DIR, MATCH_IDS


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--matches", type=int, nargs="*", default=MATCH_IDS)
    ap.add_argument("--no-tracking", action="store_true")
    ap.add_argument("--no-bodypose", action="store_true")
    a = ap.parse_args()

    skillcorner.download(a.matches, tracking=not a.no_tracking)
    if not a.no_bodypose:
        bodypose.download([m for m in BODYPOSE_MATCH_IDS if m in a.matches])
    print(f"All data ready in {DATA_DIR}")


if __name__ == "__main__":
    main()
