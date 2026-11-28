"""
Level Transition and Hysteresis Engine for DataMind Autonomy Dial.
Calculates valid transitions between Autonomy Levels (0 to 4), ensuring
anti-flapping hysteresis, evidence gating, and human-interpretable rationale.
"""

from typing import List, Dict, Any, Tuple
from learner.progression_rules import (
    check_promotion_eligibility,
    check_demotion_necessity,
    enforce_step_limit,
    COOLDOWN_ATTEMPTS
)


class LevelTransitionEngine:
    @staticmethod
    def evaluate_transition(
        current_level: int,
        recommended_level: int,
        independent_attempts: List[Dict[str, Any]],
        attempts_since_last_transition: int = 10
    ) -> Tuple[int, str, bool]:
        """
        Evaluate candidate level transition with cooldown, step limit, and evidence rules.
        Returns:
            (next_level: int, reason: str, transition_allowed: bool)
        """
        # 1. No change case
        if current_level == recommended_level:
            return current_level, "Maintained current autonomy level based on empirical probability estimate.", False

        # 2. Cooldown check (prevent rapid switching across back-to-back tasks)
        if attempts_since_last_transition < COOLDOWN_ATTEMPTS:
            return (
                current_level,
                f"Transition in cooldown ({attempts_since_last_transition}/{COOLDOWN_ATTEMPTS} attempts since last change).",
                False
            )

        # 3. Promotion branch (Fading assistance)
        if recommended_level > current_level:
            eligible, reason = check_promotion_eligibility(current_level, recommended_level, independent_attempts)
            if eligible:
                target_level = enforce_step_limit(current_level, recommended_level)
                final_reason = f"Promoted to Level {target_level}: {reason}"
                return target_level, final_reason, True
            else:
                return current_level, f"Maintained Level {current_level}: {reason}", False

        # 4. Demotion branch (Increasing scaffolding)
        if recommended_level < current_level:
            necessary, reason = check_demotion_necessity(current_level, recommended_level, independent_attempts)
            if necessary:
                target_level = enforce_step_limit(current_level, recommended_level)
                final_reason = f"Increased scaffolding to Level {target_level}: {reason}"
                return target_level, final_reason, True
            else:
                return current_level, f"Maintained Level {current_level}: {reason}", False

        return current_level, "No transition required.", False
