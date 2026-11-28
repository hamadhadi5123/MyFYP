"""
Unified Learner Model Interface for DataMind (Approach A).
Integrates Beta-Binomial probability estimation, Skill Tracking across S1-S6,
Performance velocity metrics, and the Adaptive Autonomy Controller.
Theoretical Foundation: Wood, Bruner & Ross (1976) Scaffolding & Fading.
"""

import sqlite3
from typing import Dict, Any, List, Optional

from learner.probability import calculate_probability, update_beta_binomial
from learner.autonomy_policy import recommend_level_from_probability, get_policy
from learner.autonomy_controller import AutonomyController
from learner.skill_tracker import SkillTracker, CANONICAL_SKILLS
from learner.performance_tracker import PerformanceTracker
from learner.difficulty_estimator import estimate_task_difficulty
from learner.prediction_error import calculate_confidence_calibration
from database.repositories import LearnerStateRepository, AttemptRepository, SkillRepository


class LearnerModel:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.controller = AutonomyController(conn)
        self.skill_tracker = SkillTracker(conn)
        self.perf_tracker = PerformanceTracker(conn)
        self.state_repo = LearnerStateRepository(conn)
        self.attempt_repo = AttemptRepository(conn)
        self.skill_repo = SkillRepository(conn)

    def initialize_skills_for_user(self, user_id: int) -> None:
        """Ensure all canonical skills (S1 to S6) have learner states initialized."""
        skills = self.skill_repo.get_all()
        for s in skills:
            self.state_repo.get_or_create(user_id, s["id"])

    def initialize_skills_with_diagnostic(
        self,
        user_id: int,
        diagnostic_results: Dict[str, bool]
    ) -> None:
        """
        Set informed empirical priors based on onboarding diagnostic pre-test.
        Eliminates the cold-start deadlock:
        - Passed diagnostic: Prior Beta(3.0, 2.0) -> P=0.60 (Starts at Level 2: Prompt Me)
        - Failed diagnostic: Prior Beta(1.5, 3.0) -> P=0.33 (Starts at Level 1: Do + Explain)
        """
        skills = self.skill_repo.get_all()
        for s in skills:
            code = s["skill_code"]
            passed = diagnostic_results.get(code, False)
            if passed:
                alpha, beta, lvl = 3.0, 2.0, 2
            else:
                alpha, beta, lvl = 1.5, 3.0, 1

            prob = round(alpha / (alpha + beta), 4)
            self.state_repo.get_or_create(user_id, s["id"], initial_alpha=alpha, initial_beta=beta)
            self.state_repo.update_state(
                user_id=user_id,
                skill_id=s["id"],
                alpha=alpha,
                beta=beta,
                prob=prob,
                recommended_level=lvl,
                current_level=lvl
            )

    def get_all_skills_with_state(self, user_id: int) -> List[Dict[str, Any]]:
        """Retrieve state for all skills for user."""
        self.initialize_skills_for_user(user_id)
        return self.state_repo.get_all_for_user(user_id)

    def get_skill_state(self, user_id: int, skill_id: int) -> Dict[str, Any]:
        """Fetch current state of a skill for user."""
        return self.controller.get_skill_state(user_id, skill_id)

    def get_detailed_skill_profile(self, user_id: int, skill_id: int) -> Dict[str, Any]:
        """Assemble comprehensive per-skill telemetry."""
        return self.skill_tracker.get_detailed_skill_profile(user_id, skill_id)

    def record_attempt(
        self,
        user_id: int,
        skill_id: int,
        actual_outcome: int,
        autonomy_level: int,
        **kwargs
    ) -> Dict[str, Any]:
        """Record task attempt with adaptive telemetry and hysteresis."""
        return self.controller.record_attempt(
            user_id=user_id,
            skill_id=skill_id,
            actual_outcome=actual_outcome,
            autonomy_level=autonomy_level,
            **kwargs
        )

    def set_user_level(
        self,
        user_id: int,
        skill_id: int,
        level: int,
        reason: str = "Student manual selection"
    ) -> None:
        """Manually override autonomy level."""
        self.controller.manual_override_level(user_id, skill_id, level, reason)

    def get_user_performance_summary(self, user_id: int) -> Dict[str, Any]:
        """Holistic summary of user problem-solving metrics."""
        return self.perf_tracker.get_user_performance_summary(user_id)

    def get_confidence_calibration(self, user_id: int, skill_id: Optional[int] = None) -> Dict[str, Any]:
        """Compute metacognitive awareness and Brier calibration."""
        attempts = self.attempt_repo.get_history_for_user(user_id, skill_id)
        return calculate_confidence_calibration(attempts)
