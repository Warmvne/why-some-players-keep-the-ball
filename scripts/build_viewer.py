"""Build the body pose viewer in one command, from the downloaded data.

    uv run python scripts/build_viewer.py            # export the clips, then the page
    uv run python scripts/build_viewer.py --serve    # same, then open it on http://localhost:8000

Needs the open data and the pose files (scripts/download_data.py) and the pose extraction
(scripts/run_extraction.py). Writes data/derived/viewer/ (index.html + data/), never committed:
it holds SkillCorner data. Reading the raw pose files takes a few minutes per match.

The viewer lists every player possession of the two body pose matches, with filters (match, team, pressure,
outcome, start, end) and sorting by body measure, and plays each one in 3D with the measures on the ball carrier.

The code is ``analytics_cup.viewer.build``.
"""
from analytics_cup.viewer import build

if __name__ == "__main__":
    build()
