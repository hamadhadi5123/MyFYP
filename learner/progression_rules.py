"""
Progression and Fading Rules for DataMind Autonomy Dial.
Implements pedagogical constraints based on Wood, Bruner & Ross (1976):
- Contingency: Assistance matches current empirical mastery.
- Fading: Support diminishes as competence is demonstrated.
- Transfer of Responsibility: Student progressively drives problem solving.
- Anti-Flapping: Cooldown, hysteresis, and single-step transitions.
"""

from typing import List, Dict, Any, Tuple


# Progression Parameters
MIN_ATTEMPTS_BEFORE_PROMOTION = 2
CONSECUTIVE_SUCCESSES_FOR_PROMOTION = 2
CONSECUTIVE_FAILURES_FOR_DEMOTION = 2
COOLDOWN_ATTEMPTS = 2
MAX_LEVEL_STEP = 1  # Never jump more than 1 level at a time


def check_promotion_eligibility(
    current_level: int,
    recommended_level: int,
    independent_history: List[Dict[str, Any]]
) -> Tuple[bool, str]:
    """
    Evaluate if student has demonstrated sufficient verified evidence to advance to a higher autonomy level.
    """
    if recommended_level <= current_level:
        return False, "Recommended level is not higher than current level."

    if len(independent_history) < MIN_ATTEMPTS_BEFORE_PROMOTION:
        return False, f"Insufficient evidence: minimum {MIN_ATTEMPTS_BEFORE_PROMOTION} independent attempts required (has {len(independent_history)})."

    recent_outcomes = [a.get("actual_outcome", 0) for a in independent_history[-CONSECUTIVE_SUCCESSES_FOR_PROMOTION:]]
    if len(recent_outcomes) < CONSECUTIVE_SUCCESSES_FOR_PROMOTION or not all(o == 1 for o in recent_outcomes):
        return False, f"Requires {CONSECUTIVE_SUCCESSES_FOR_PROMOTION} consecutive verified successes."

    # Metacognitive Overconfidence Guard:
    # If student exhibited overconfident failure (confidence >= 4 but outcome == 0) within the last 3 attempts,
    # withhold promotion until full calibration recovery (3 consecutive verified successes).
    recent_window = independent_history[-3:]
    for att in recent_window:
        if att.get("student_confidence", 3) >= 4 and att.get("actual_outcome", 1) == 0:
            if len(independent_history) < 3 or not all(a.get("actual_outcome", 0) == 1 for a in independent_history[-3:]):
                return False, "Promotion held: Metacognitive miscalibration detected (overconfident failure). Requires calibration recovery."

    return True, f"Promotion eligible based on {CONSECUTIVE_SUCCESSES_FOR_PROMOTION} consecutive verified successes."


def check_demotion_necessity(
    current_level: int,
    recommended_level: int,
    independent_history: List[Dict[str, Any]]
) -> Tuple[bool, str]:
    """
    Evaluate if student requires increased scaffolding (step down in autonomy).
    Safety Rule: Strict Joint (AND) Hysteresis Condition:
      Demotion occurs IF AND ONLY IF:
        Condition 1: P(Success) dropped below demotion threshold (recommended_level < current_level)
        AND
        Condition 2: Student has failed at least CONSECUTIVE_FAILURES_FOR_DEMOTION (2) consecutive tasks.
    If only one condition is met, demotion is withheld to prevent flapping.
    """
    # Check Condition 1: Must fall below lower hysteresis threshold
    if recommended_level >= current_level:
        return False, f"Demotion withheld: probability has not crossed below Level {current_level} demotion threshold."

    # Check Condition 2: Must exhibit persistent failure (>= 2 consecutive failures)
    recent_outcomes = [a.get("actual_outcome", 1) for a in independent_history[-CONSECUTIVE_FAILURES_FOR_DEMOTION:]]
    if len(recent_outcomes) >= CONSECUTIVE_FAILURES_FOR_DEMOTION and all(o == 0 for o in recent_outcomes):
        return True, f"Demotion triggered: {CONSECUTIVE_FAILURES_FOR_DEMOTION} consecutive unsuccessful attempts (P < P_dem)."

    return False, f"Demotion held: isolated mistake ({sum(1 for o in recent_outcomes if o == 0)}/2 failures). Anti-flapping active."


def enforce_step_limit(current_level: int, target_level: int) -> int:
    """Ensure transitions do not jump more than 1 level in a single step."""
    if target_level > current_level:
        return min(current_level + MAX_LEVEL_STEP, target_level)
    elif target_level < current_level:
        return max(current_level - MAX_LEVEL_STEP, target_level)
    return current_level
