"""Extract the pose signals used by the notebooks (run where the pose files are).

    uv run python scripts/run_extraction.py      (from the repo root; about 1 to 2 min per match)
    options: --data-dir data/skillcorner --pose-dir data/bodypose --out data/derived

--pose-dir holds 1925299.jsonl.gz and 1996435.jsonl.gz (or .zip / .jsonl) downloaded from
Hugging Face (SkillCorner/opendata-bodypose). Outputs in --out:
  pose_possessions.parquet  one row per possession (about 2,000 rows, < 1 MB)
  pose_frames.parquet       series from -3 s to +1 s around each possession (signals + joints)
  (.pkl.gz instead of .parquet if pyarrow is not installed)
"""
import argparse, glob, os, time
import pandas as pd
from pose_explore import load_match, extract_windows, frame_features, possession_features, save_table

MATCHES = [1925299, 1996435]

def find_pose_file(pose_dir, m):
    for pat in [f"*{m}*.jsonl.zip", f"*{m}*.zip", f"*{m}*.jsonl.gz", f"*{m}*.jsonl"]:
        hits = glob.glob(os.path.join(pose_dir, "**", pat), recursive=True)
        if hits:
            return hits[0]
    raise FileNotFoundError(f"No pose file for {m} in {pose_dir}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="data/skillcorner"); ap.add_argument("--pose-dir", default="data/bodypose")
    ap.add_argument("--out", default="data/derived"); ap.add_argument("--max-frames", type=int, default=None)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    poss, frames = [], []
    for m in MATCHES:
        t = time.time()
        pp, players = load_match(a.data_dir, m)
        fr, att = extract_windows(find_pose_file(a.pose_dir, m), pp, players, max_frames=a.max_frames)
        ff = frame_features(fr, att, pp, players)
        pf = possession_features(ff, pp); pf.insert(0, "match_id", m)
        ff.insert(0, "match_id", m)
        poss.append(pf); frames.append(ff)
        print(f"{m} : {len(pf)} possessions, {len(ff):,} frames, {time.time() - t:.0f} s")
    ff = pd.concat(frames)
    ff = ff[[c for c in ff.columns if not c.endswith("_e")]]   # per-joint errors: already used for filtering
    p1 = save_table(pd.concat(poss), os.path.join(a.out, "pose_possessions"))
    p2 = save_table(ff, os.path.join(a.out, "pose_frames"))
    print("Written:", p1, "and", p2)

if __name__ == "__main__":
    main()
