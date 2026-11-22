"""Extraction des signaux pose pour l'exploration (à lancer là où sont les fichiers pose).

    uv run python scripts/run_extraction.py      (depuis la racine du repo ; ~1 à 2 min par match)
    options : --data-dir data/skillcorner --pose-dir data/bodypose --out data/derived

--pose-dir contient 1925299.jsonl.gz et 1996435.jsonl.gz (ou .zip / .jsonl) téléchargés depuis
Hugging Face (SkillCorner/opendata-bodypose). Sorties dans --out :
  pose_possessions.parquet  une ligne par possession (~2 000 lignes, < 1 Mo)
  pose_frames.parquet       séries de -3 s à +1 s autour de chaque possession (signaux + articulations)
  (.pkl.gz à la place de .parquet si pyarrow n'est pas installé)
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
    raise FileNotFoundError(f"Pas de fichier pose pour {m} dans {pose_dir}")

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
    ff = ff[[c for c in ff.columns if not c.endswith("_e")]]   # erreurs par articulation : déjà utilisées pour filtrer
    p1 = save_table(pd.concat(poss), os.path.join(a.out, "pose_possessions"))
    p2 = save_table(ff, os.path.join(a.out, "pose_frames"))
    print("Écrit :", p1, "et", p2)

if __name__ == "__main__":
    main()
