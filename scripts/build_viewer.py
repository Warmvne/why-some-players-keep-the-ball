"""Build the body pose viewer in one command, from the downloaded data.

    uv run python scripts/build_viewer.py            # export the clips, then the page
    uv run python scripts/build_viewer.py --serve    # same, then open it on http://localhost:8000

Needs the open data and the pose files (scripts/download_data.py) and the pose extraction
(scripts/run_extraction.py). Writes data/derived/viewer/ (index.html + data/), never committed:
it holds SkillCorner data. Reading the raw pose files takes a few minutes per match.

The viewer lists every player possession of the two body pose matches, with filters (match, team, pressure,
outcome, start, end) and sorting by body measure, and plays each one in 3D with the measures on the ball carrier.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import shutil
import socketserver
import webbrowser

import pandas as pd

import make_viewer
from analytics_cup import analysis as an

HERE = os.path.dirname(os.path.abspath(__file__))


def index_table(pose: pd.DataFrame, clips: pd.DataFrame) -> list[dict]:
    """One row per possession with a clip: what the list filters and sorts on."""
    d = pose.merge(clips, left_on=pose.match_id.astype(str) + "-" + pose.event_id, right_on="id")
    teams = pose.groupby("match_id").team_shortname.unique().map(lambda t: " v ".join(sorted(t)))
    num = lambda v, k=1: None if pd.isna(v) else round(float(v), k)
    return [{"id": r.id, "match": int(r.match_id), "fixture": teams[r.match_id], "period": int(r.period),
             "clock": f"{int(r.minute_start):02d}:{int(r.second_start):02d}", "player": r.player_name, "team": r.team_shortname,
             "pressure": r.overall_pressure_start, "start": r.start_type, "end": r.end_type,
             "pass": None if pd.isna(r.pass_outcome) else r.pass_outcome, "dir": None if pd.isna(r.pass_direction) else r.pass_direction,
             "kept": None if pd.isna(r.retained) else int(r.retained), "exp": num(r.exp, 3), "dur": num(r.dur, 2),
             "cov": num(r.pose_cov_at, 2), "lean": num(r.trunk_lean_t0), "hip": num(r.orient_goal_t0, 0), "span": num(r.arm_span_t0, 2),
             "scans": None if pd.isna(r.n_scans) else int(r.n_scans)} for r in d.itertuples()]


def serve(directory: str, port: int):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=directory)
    with socketserver.TCPServer(("127.0.0.1", port), handler) as httpd:
        url = f"http://localhost:{port}"
        print(f"Viewer on {url} (Ctrl+C to stop)")
        webbrowser.open(url)
        httpd.serve_forever()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data-dir", default="data/skillcorner"); ap.add_argument("--pose-dir", default="data/bodypose")
    ap.add_argument("--pose-out", default="data/derived"); ap.add_argument("--out", default="data/derived/viewer")
    ap.add_argument("--serve", action="store_true", help="open the viewer in the browser once built")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--skip-clips", action="store_true", help="keep the clips already exported (the slow part)")
    ap.add_argument("--skip-build", action="store_true", help="only serve an existing viewer")
    a = ap.parse_args()
    data = os.path.join(a.out, "data")
    if not a.skip_build:
        os.makedirs(data, exist_ok=True)
        if a.skip_clips and os.path.exists(os.path.join(data, "clips.csv")):
            clips = pd.read_csv(os.path.join(data, "clips.csv"))
        else:
            clips = make_viewer.main(["--data-dir", a.data_dir, "--pose-dir", a.pose_dir,
                                      "--frames", os.path.join(a.pose_out, "pose_frames.parquet"), "--out", a.out])
        rows = index_table(an.load_pose_sample(), clips)
        json.dump({"possessions": rows}, open(os.path.join(data, "index.json"), "w", encoding="utf-8"),
                  separators=(",", ":"), ensure_ascii=False)
        shutil.copy(os.path.join(HERE, "viewer_template.html"), os.path.join(a.out, "index.html"))
        print(f"{len(rows)} possessions -> {a.out}/index.html")
    if a.serve:
        serve(a.out, a.port)
    else:
        print("Open it with: uv run python scripts/build_viewer.py --skip-build --serve")


if __name__ == "__main__":
    main()
