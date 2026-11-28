"""
Autonomy policy and scaffolding thresholds for DataMind.
Implements:
  - 5-Level Autonomy Mapping:
      P < 0.30        -> Level 0: Do it for me
      0.30 <= P < 0.50 -> Level 1: Do + explain
      0.50 <= P < 0.70 -> Level 2: Prompt me
      0.70 <= P < 0.85 -> Level 3: Check my work
      P >= 0.85        -> Level 4: Hands-off
  - Hysteresis / Cooldown (prevents level flapping based on a single weak attempt).
"""

from typing import Tuple, Optional, List, Dict, Any


LEVEL_THRESHOLDS = [
    (0.85, 4, "Hands-off", "Student works independently; minimal AI intervention."),
    (0.70, 3, "Check my work", "Student works; AI checks, evaluates solution, and spots errors."),
    (0.50, 2, "Prompt me", "AI guides with hints, questions, and conceptual prompts."),
    (0.30, 1, "Do + explain", "AI performs task and explains reasoning, methods, and code."),
    (0.00, 0, "Do it for me", "AI performs task completely; student observes initial workflow.")
]

MIN_EVIDENCE_UPWARD = 2    # Requires at least 2 consecutive successes to promote level
MIN_EVIDENCE_DOWNWARD = 2  # Requires at least 2 consecutive failures to demote level (no single-attempt drop)


def recommend_level(predicted_prob: float) -> int:
    """Map estimated success probability to initial recommended Autonomy Level (0 to 4)."""
    for threshold, level, _, _ in LEVEL_THRESHOLDS:
        if predicted_prob >= threshold:
            return level
    return 0


def evaluate_level_transition(
    current_level: int,
    recommended_level: int,
    recent_attempts: List[Dict[str, Any]]
) -> Tuple[int, str]:
    """
    Apply hysteresis and evidence requirements before changing autonomy level:
    - Never jump levels based on one weak attempt.
    - Requires consistent evidence across recent attempts.
    Returns (next_level, reason_string).
    """
    if current_level == recommended_level:
        return current_level, "Maintained current autonomy level based on stable probability estimate."

    # If proposing an increase in autonomy (e.g. from 2 to 3)
    if recommended_level > current_level:
        recent_outcomes = [a.get("actual_outcome", 0) for a in recent_attempts[-MIN_EVIDENCE_UPWARD:]]
        if len(recent_outcomes) >= MIN_EVIDENCE_UPWARD and all(o == 1 for o in recent_outcomes):
            return recommended_level, f"Promoted to Level {recommended_level} after {MIN_EVIDENCE_UPWARD} consecutive verified successes."
        else:
            return current_level, f"Promotion pending: requires {MIN_EVIDENCE_UPWARD} consecutive successful attempts."

    # If proposing a decrease in autonomy (e.g. from 3 to 2)
    if recommended_level < current_level:
        recent_outcomes = [a.get("actual_outcome", 1) for a in recent_attempts[-MIN_EVIDENCE_DOWNWARD:]]
        if len(recent_outcomes) >= MIN_EVIDENCE_DOWNWARD and all(o == 0 for o in recent_outcomes):
            return recommended_level, f"Scaffolding increased to Level {recommended_level} after {MIN_EVIDENCE_DOWNWARD} consecutive unsuccessful attempts."
        else:
            return current_level, "Maintained level: demotion avoided to prevent flapping from a single attempt."

    return current_level, "No transition required."
