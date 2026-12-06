"""Analytics Cup 2.0 - body pose under pressure, from the SkillCorner open data.

Modules:

- ``config``, ``skillcorner``, ``bodypose``: paths, match ids and the downloads;
- ``possessions``: the labels (``cies_retention``, ``pass_forward``);
- ``signals``: the body pose signals (geometry on one skeleton, the 35 signals, the extraction per possession);
  ``posture`` re-exports its geometry for the older notebooks;
- ``analysis``: context model, the four factors and the robustness checks (Table 1: scripts/make_table1.py);
- ``viewer``: the 3D possessions viewer (export, page, server, clip reader).
"""

from analytics_cup.config import BODYPOSE_MATCH_IDS, DATA_DIR, MATCH_IDS

__all__ = ["BODYPOSE_MATCH_IDS", "DATA_DIR", "MATCH_IDS"]
