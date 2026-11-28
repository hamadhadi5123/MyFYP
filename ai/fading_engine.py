"""
Adaptive Fading Engine for DataMind.
Calculates multidimensional support reduction as learner competence increases.
Theoretical Basis: Wood, Bruner & Ross (1976) Fading and Transfer of Responsibility.
"""

from typing import Dict, Any


class FadingEngine:
    """Manages systematic reduction of AI scaffolding across 6 pedagogical dimensions."""

    # 6 Fading Dimensions across Levels 0 to 4
    FADING_DIMENSIONS = {
        0: {
            "solution_visibility": "Full Solution Visible",
            "hint_detail": "None Needed (Full Execution)",
            "step_by_step_guidance": "Complete Guided Walkthrough",
            "code_completion": "100% Autonomous Code Generation",
            "explanation_detail": "Comprehensive Workflow Summary",
            "direct_intervention": "Maximum (AI Solves Entirely)"
        },
        1: {
            "solution_visibility": "Full Solution with Step Annotations",
            "hint_detail": "Detailed Conceptual Rationale",
            "step_by_step_guidance": "Detailed Step-by-Step Rationale",
            "code_completion": "Full Runnable Code with Comments",
            "explanation_detail": "Deep Methodological Explanations",
            "direct_intervention": "High (AI Leads with Teaching)"
        },
        2: {
            "solution_visibility": "No Direct Solution Code (Hidden)",
            "hint_detail": "High (Socratic Questions & Hints)",
            "step_by_step_guidance": "Outline & Conceptual Prompts",
            "code_completion": "Skeleton Function Signatures Only",
            "explanation_detail": "Conceptual Hints & Function Signposts",
            "direct_intervention": "Guided (Student Executes, AI Prompts)"
        },
        3: {
            "solution_visibility": "Error Localization Only",
            "hint_detail": "Low (Targeted Bug Indicators)",
            "step_by_step_guidance": "Minimal / Verification Criteria",
            "code_completion": "0% (Student Writes All Code)",
            "explanation_detail": "Evaluative Feedback on Student Logic",
            "direct_intervention": "Reactive (AI Reviews Student Work)"
        },
        4: {
            "solution_visibility": "Completely Hidden",
            "hint_detail": "None (Independent Attempt)",
            "step_by_step_guidance": "None",
            "code_completion": "0% (Strictly Student Driven)",
            "explanation_detail": "Outcome Verification Only (Pass/Fail)",
            "direct_intervention": "Zero (Independent Student Mastery)"
        }
    }

    @classmethod
    def get_fading_profile(cls, level: int) -> Dict[str, Any]:
        """Return the 6-dimensional fading configuration for an autonomy level."""
        dims = cls.FADING_DIMENSIONS.get(level, cls.FADING_DIMENSIONS[2])
        return {
            "autonomy_level": level,
            "fading_percentage": round((level / 4.0) * 100.0, 1),
            "dimensions": dims
        }

    @classmethod
    def evaluate_fading_eligibility(
        cls,
        current_level: int,
        predicted_probability: float,
        consecutive_successes: int
    ) -> Dict[str, Any]:
        """
        Evaluate if scaffolding can be safely faded to a higher autonomy level.
        """
        if current_level >= 4:
            return {
                "eligible": False,
                "target_level": 4,
                "reason": "Maximum autonomy (Level 4: Hands-off) already achieved."
            }

        # Need high empirical probability and demonstrated consistency
        target = current_level + 1
        threshold_map = {1: 0.30, 2: 0.50, 3: 0.70, 4: 0.85}
        req_prob = threshold_map.get(target, 0.50)

        if predicted_probability >= req_prob and consecutive_successes >= 2:
            return {
                "eligible": True,
                "target_level": target,
                "reason": f"Demonstrated competence (P={predicted_probability:.2f} >= {req_prob:.2f} with {consecutive_successes} consecutive successes). Fading support to Level {target}."
            }
        else:
            return {
                "eligible": False,
                "target_level": current_level,
                "reason": f"Additional independent evidence needed (Requires P >= {req_prob:.2f} and 2 consecutive successes)."
            }
