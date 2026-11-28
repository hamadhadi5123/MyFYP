"""
Autonomy Policy Definitions and Thresholds for DataMind.
Maps Beta-Binomial success probability P(Success) to calibrated Autonomy Levels (0 to 4),
establishing behavioral constraints for AI assistance under Wood, Bruner & Ross (1976).
"""

from typing import Dict, Any, List, Tuple


# Calibrated Probability Thresholds with Explicit Hysteresis Deadbands:
# Promotion occurs when P >= promo_threshold (with cooldown and consecutive successes)
# Demotion occurs when P < demo_threshold (with cooldown and consecutive failures)
AUTONOMY_THRESHOLDS: List[Tuple[float, float, int, str, str]] = [
    # (promo_threshold, demo_threshold, level, short_name, description)
    (0.80, 0.70, 4, "Hands-off", "Student works independently; minimal AI intervention."),
    (0.65, 0.55, 3, "Check my work", "Student works; AI checks, evaluates solution, and spots errors."),
    (0.55, 0.45, 2, "Prompt me", "AI guides with hints, questions, and conceptual prompts."),
    (0.30, 0.20, 1, "Do + explain", "AI performs task and explains reasoning, methods, and code."),
    (0.00, 0.00, 0, "Do it for me", "AI performs task completely; student observes initial workflow.")
]

DEMOTION_THRESHOLDS: Dict[int, float] = {
    4: 0.70,
    3: 0.55,
    2: 0.45,
    1: 0.20,
    0: 0.00
}


POLICIES: Dict[int, Dict[str, Any]] = {
    0: {
        "level": 0,
        "name": "Level 0: Do it for me",
        "short_name": "Do it for me",
        "assistance": "Maximum AI Assistance",
        "solution_visibility": "Full",
        "code_generation": "Complete code with automatic execution",
        "hint_detail": "None required (direct execution)",
        "explanation_depth": "Minimal summary",
        "description": "AI performs the complete analytical task, executes computations, and presents the complete result."
    },
    1: {
        "level": 1,
        "name": "Level 1: Do + Explain",
        "short_name": "Do + explain",
        "assistance": "High AI Assistance",
        "solution_visibility": "Full with pedagogical rationale",
        "code_generation": "Complete annotated code",
        "hint_detail": "Detailed conceptual explanation of why method was selected",
        "explanation_depth": "Full step-by-step reasoning",
        "description": "AI performs the task and provides comprehensive explanations for every formula, method, and code snippet."
    },
    2: {
        "level": 2,
        "name": "Level 2: Prompt Me",
        "short_name": "Prompt me",
        "assistance": "Guided Scaffolding",
        "solution_visibility": "No direct code solution",
        "code_generation": "Skeleton templates or method signatures only",
        "hint_detail": "Socratic questions, conceptual hints, syntax reminders",
        "explanation_depth": "Guided conceptual prompting",
        "description": "AI prompts student with conceptual questions and strategic hints, refusing to reveal direct answers."
    },
    3: {
        "level": 3,
        "name": "Level 3: Check My Work",
        "short_name": "Check my work",
        "assistance": "Evaluative Feedback",
        "solution_visibility": "Error localization without rewriting solution",
        "code_generation": "None (student authors code)",
        "hint_detail": "Targeted feedback on syntax errors, logic flaws, or boundary conditions",
        "explanation_depth": "Constructive critique",
        "description": "Student writes code/answers; AI evaluates correctness, identifies flaws, and gives targeted feedback."
    },
    4: {
        "level": 4,
        "name": "Level 4: Hands-off",
        "short_name": "Hands-off",
        "assistance": "Minimal / Verification Only",
        "solution_visibility": "Strictly hidden",
        "code_generation": "None",
        "hint_detail": "Binary verification (Pass/Fail) and performance metrics only",
        "explanation_depth": "Outcome validation only",
        "description": "Student operates completely independently; AI acts purely as silent evaluator verifying final output."
    }
}


def recommend_level_from_probability(prob: float, total_attempts: int = 1) -> int:
    """Map empirical success probability P(Success) to recommended Autonomy Level.
    Under Wood, Bruner & Ross (1976), initial phase with 0 empirical attempts starts at Level 0 (Modeling / Do it for me).
    """
    if total_attempts == 0:
        return 0
    for promo_threshold, _, level, _, _ in AUTONOMY_THRESHOLDS:
        if prob >= promo_threshold:
            return level
    return 0


def get_demotion_threshold(level: int) -> float:
    """Retrieve lower bound hysteresis demotion threshold for given level."""
    return DEMOTION_THRESHOLDS.get(level, 0.00)


def get_policy(level: int) -> Dict[str, Any]:
    """Retrieve assistance policy and constraints for given level."""
    return POLICIES.get(level, POLICIES[2])
