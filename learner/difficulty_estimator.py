"""
Difficulty Estimator for DataMind Tasks.
Categorizes task complexity into 3 calibrated tiers:
  1 = Easy   (Direct inspection, binary checks, basic aggregations)
  2 = Medium (Multi-step filtering, imputation strategy selection, chart parameterization)
  3 = Hard   (Multi-variable correlation analysis, causation critique, compound transformations)

Scientific Note (Approach A Specification):
Basic Beta-Binomial models assume binary trials of comparable difficulty.
To maintain statistical integrity in Week 5, difficulty tiers are stored explicitly
and tracked separately per skill without applying arbitrary ad-hoc weights to alpha/beta.
"""

from typing import Dict, Any, Optional


DIFFICULTY_TIERS = {
    1: {
        "level": 1,
        "name": "Easy",
        "description": "Foundational tasks: dimension checks, null detection, simple counts.",
        "expected_time_seconds": 30.0
    },
    2: {
        "level": 2,
        "name": "Medium",
        "description": "Intermediate tasks: imputation strategies, skewness categorization, chart selection.",
        "expected_time_seconds": 60.0
    },
    3: {
        "level": 3,
        "name": "Hard",
        "description": "Advanced tasks: correlation vs causation analysis, complex anomaly diagnosis.",
        "expected_time_seconds": 120.0
    }
}


def estimate_task_difficulty(skill_code: str, task_context: Optional[Dict[str, Any]] = None) -> int:
    """
    Determine task difficulty tier based on skill domain and problem attributes.
    Returns 1 (Easy), 2 (Medium), or 3 (Hard).
    """
    if task_context and "difficulty" in task_context:
        diff_val = task_context["difficulty"]
        if isinstance(diff_val, int) and diff_val in (1, 2, 3):
            return diff_val
        elif isinstance(diff_val, float):
            if diff_val < 0.4:
                return 1
            elif diff_val < 0.7:
                return 2
            else:
                return 3

    # Default heuristic by skill code
    skill_code = (skill_code or "").upper()
    if skill_code in ("S1", "S3"):
        return 1  # Dataset Inspection / Duplicates
    elif skill_code in ("S2", "S4", "S5"):
        return 2  # Missing values, Descriptive stats, Visualization
    elif skill_code == "S6":
        return 3  # Correlation & Causation Fallacy
    return 2


def get_difficulty_metadata(difficulty: int) -> Dict[str, Any]:
    """Retrieve metadata description for a given difficulty tier."""
    return DIFFICULTY_TIERS.get(difficulty, DIFFICULTY_TIERS[2])
