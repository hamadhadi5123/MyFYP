"""
Assistance Policy Enforcement for DataMind.
Formalizes pedagogical assistance rules across the 5 Autonomy Levels
under Wood, Bruner & Ross (1976) Scaffolding Theory.
"""

from typing import Dict, Any, List


class AssistancePolicy:
    """Encapsulates behavioral constraints for each autonomy level."""

    POLICIES = {
        0: {
            "level": 0,
            "name": "Level 0: Do it for me",
            "allow_complete_solution": True,
            "allow_code_execution": True,
            "require_explanation": False,
            "allow_direct_answers": True,
            "socratic_mode": False,
            "check_mode": False,
            "solution_visibility": "full",
            "fading_score": 0.0,
            "system_instruction": (
                "You are in Level 0 (Do it for me). Perform the requested task completely. "
                "Execute the analysis, show the complete solution, calculate exact statistics, "
                "and display the final results without asking the student to do work."
            )
        },
        1: {
            "level": 1,
            "name": "Level 1: Do + Explain",
            "allow_complete_solution": True,
            "allow_code_execution": True,
            "require_explanation": True,
            "allow_direct_answers": True,
            "socratic_mode": False,
            "check_mode": False,
            "solution_visibility": "full_annotated",
            "fading_score": 0.25,
            "system_instruction": (
                "You are in Level 1 (Do + Explain). Perform the complete analysis, provide runnable code, "
                "and explain every single step in detail. Explain WHY specific statistical methods or "
                "pandas functions were chosen and highlight underlying educational concepts."
            )
        },
        2: {
            "level": 2,
            "name": "Level 2: Prompt Me",
            "allow_complete_solution": False,
            "allow_code_execution": False,
            "require_explanation": True,
            "allow_direct_answers": False,
            "socratic_mode": True,
            "check_mode": False,
            "solution_visibility": "hints_only",
            "fading_score": 0.50,
            "system_instruction": (
                "You are in Level 2 (Prompt Me). DO NOT provide direct solutions, final numbers, or "
                "full copy-paste code snippets. Instead, provide guided hints, ask Socratic questions, "
                "and suggest relevant pandas methods or concepts so the student can write the solution themselves."
            )
        },
        3: {
            "level": 3,
            "name": "Level 3: Check My Work",
            "allow_complete_solution": False,
            "allow_code_execution": False,
            "require_explanation": True,
            "allow_direct_answers": False,
            "socratic_mode": False,
            "check_mode": True,
            "solution_visibility": "critique_only",
            "fading_score": 0.75,
            "system_instruction": (
                "You are in Level 3 (Check My Work). The student has submitted code or an analytical answer. "
                "Critique their work: evaluate logical correctness, identify edge cases, and spot statistical errors. "
                "DO NOT write the entire corrected solution for them; guide them to fix the identified bugs."
            )
        },
        4: {
            "level": 4,
            "name": "Level 4: Hands-off",
            "allow_complete_solution": False,
            "allow_code_execution": False,
            "require_explanation": False,
            "allow_direct_answers": False,
            "socratic_mode": False,
            "check_mode": True,
            "solution_visibility": "minimal_verification",
            "fading_score": 1.0,
            "system_instruction": (
                "You are in Level 4 (Hands-off). The student is working independently. "
                "DO NOT give hints, code, or explanations. Only verify whether their final submission "
                "matches ground truth (PASS/FAIL) and output execution performance telemetry."
            )
        }
    }

    @classmethod
    def get_policy(cls, level: int) -> Dict[str, Any]:
        return cls.POLICIES.get(level, cls.POLICIES[2])

    @classmethod
    def get_instruction(cls, level: int) -> str:
        return cls.get_policy(level)["system_instruction"]
