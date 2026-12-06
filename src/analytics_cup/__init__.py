"""Analytics Cup 2.0 - body pose under pressure, from the SkillCorner open data.

Modules:

- ``config``, ``skillcorner``, ``bodypose``: paths, match ids and the downloads;
- ``possessions``: the labels (``cies_retention``, ``pass_forward``);
- ``posture`` and ``signals``: the body pose signals and their extraction per possession;
- ``analysis``: context model, the four factors, Table 1 and the robustness checks.
"""

from analytics_cup.config import BODYPOSE_MATCH_IDS, DATA_DIR, MATCH_IDS

__all__ = ["BODYPOSE_MATCH_IDS", "DATA_DIR", "MATCH_IDS"]
