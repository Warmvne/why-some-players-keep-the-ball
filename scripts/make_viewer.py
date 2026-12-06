"""Export the 3D clips of the viewer from the raw pose files (one file per player possession).

    uv run python scripts/make_viewer.py            (from the repo root, after run_extraction.py)
    options: --possessions all | a CSV with match_id, event_id
             --data-dir data/skillcorner --pose-dir data/bodypose --out data/derived/viewer

Usually called through scripts/build_viewer.py. The code is ``analytics_cup.viewer.export_clips``.
"""
from analytics_cup.viewer import export_clips

if __name__ == "__main__":
    export_clips()
