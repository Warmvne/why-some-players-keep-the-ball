"""Kept for the notebooks that import it: the posture functions now live in :mod:`analytics_cup.signals`."""

from analytics_cup.signals import (  # noqa: F401
    DEFAULT_MAX_ERR_CM, KEY_JOINTS, angle_to, count_scans, facing_vector, head_turn_rate, head_vector, knee_flexion,
    mean_direction, orientation_bin, orientation_to_goal, shielding_angle, signed_angle, trunk_lean,
)

__all__ = ["DEFAULT_MAX_ERR_CM", "KEY_JOINTS", "angle_to", "count_scans", "facing_vector", "head_turn_rate", "head_vector",
           "knee_flexion", "mean_direction", "orientation_bin", "orientation_to_goal", "shielding_angle", "signed_angle",
           "trunk_lean"]
