"""
Learning Metrics for DataMind (Thesis Measurement).
Implements core capability growth indicators under Wood, Bruner & Ross (1976):
- Independent Success Rate (ISR): Percentage of unaided tasks solved correctly
- Skill Improvement (ΔS): Post-test score minus pre-test score
- Unaided Problem-Solving Velocity
"""

from typing import List, Dict, Any, Optional


def calculate_independent_success_rate(attempts: List[Dict[str, Any]]) -> float:
    """
    Independent Success Rate (ISR):
    ISR = (Independent Successful Tasks / Total Independent Tasks) * 100
    """
    indep_attempts = [
        a for a in attempts
        if a.get("evidence_type") == "independent_attempt" or int(a.get("autonomy_level", 2)) >= 3
    ]
    if not indep_attempts:
        return 0.0

    successful_indep = sum(1 for a in indep_attempts if int(a.get("actual_outcome", 0)) == 1)
    return round((successful_indep / len(indep_attempts)) * 100.0, 2)


def calculate_skill_improvement(pre_score: float, post_score: float) -> float:
    """
    Skill Improvement:
    ΔS = S_post - S_pre
    Positive value indicates capability gain.
    """
    return round(float(post_score) - float(pre_score), 2)


def calculate_normalized_gain(
    pre_score: float,
    post_score: float,
    max_score: float = 100.0
) -> Optional[float]:
    """
    Hake's Normalized Learning Gain (g):
      g = (post - pre) / (max - pre)

    Academic & Statistical Boundaries (Hake, 1998; Bao, 2006):
    1. Pre >= Max (Ceiling Effect): Division by zero. A student entering at 100% cannot gain.
       Rule: Exclude from aggregate normalized gain analysis (returns None).
    2. Post < Pre (Loss/Decline): Uses Marx & Cummings (2007) normalized change:
       c = (post - pre) / pre
    3. Normal Gain: Returns value between 0.0 and 1.0.
    """
    pre = float(pre_score)
    post = float(post_score)
    max_s = float(max_score)

    # Ceiling exclusion rule: Pre >= max_score cannot have headroom to measure gain
    if pre >= max_s:
        return None

    # Loss/drop case
    if post < pre:
        if pre == 0.0:
            return 0.0
        return round((post - pre) / pre, 4)

    # Standard gain
    gain = (post - pre) / (max_s - pre)
    return round(gain, 4)


def calculate_skill_mastery_breakdown(
    skills_state: List[Dict[str, Any]],
    attempts: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Calculate skill-by-skill mastery growth, probabilities, and independent success rates.
    """
    breakdown = []
    for s in skills_state:
        s_id = s.get("skill_id", s.get("id"))
        s_attempts = [a for a in attempts if a.get("skill_id") == s_id]
        indep_s_attempts = [
            a for a in s_attempts
            if a.get("evidence_type") == "independent_attempt" or int(a.get("autonomy_level", 2)) >= 3
        ]

        indep_successes = sum(1 for a in indep_s_attempts if int(a.get("actual_outcome", 0)) == 1)
        isr = round((indep_successes / len(indep_s_attempts) * 100.0), 1) if indep_s_attempts else 0.0

        breakdown.append({
            "skill_id": s_id,
            "skill_code": s.get("skill_code", "S?"),
            "skill_name": s.get("skill_name", "Unknown"),
            "category": s.get("category", "General"),
            "probability": float(s.get("predicted_probability", 0.5)),
            "current_level": int(s.get("current_level", 0)),
            "recommended_level": int(s.get("recommended_level", 0)),
            "total_attempts": len(s_attempts),
            "independent_attempts": len(indep_s_attempts),
            "independent_success_rate": isr,
            "mastery_status": "Mastered (Level 4)" if int(s.get("current_level", 0)) >= 4 else (
                "Proficient (Level 3)" if int(s.get("current_level", 0)) == 3 else (
                    "Guided (Level 2)" if int(s.get("current_level", 0)) == 2 else "Assisted (Level 0-1)"
                )
            )
        })

    return breakdown
