"""
Core Learner Model for DataMind.
Implements adaptive scaffolding based on Wood, Bruner & Ross (1976).
Calculates:
  1. Success Probability: P(Success)
  2. Prediction Error: Error = Actual Outcome - Predicted Probability
  3. Automatic Autonomy Dial Recommendation (Levels 0–4)
  4. Scaffolding Fading and Decreasing Dependence Curve Telemetry
"""

from typing import Tuple, Dict, Any, List, Optional
import sqlite3
import config
from database.learner_repository import LearnerRepository


class LearnerModel:
    # Learning rate (adaptation step size)
    ALPHA = 0.15

    # Thresholds for mapping P(Success) to Autonomy Levels (0–4)
    LEVEL_THRESHOLDS = [
        (0.85, 4),  # Hands-off (Independence)
        (0.68, 3),  # Check my work
        (0.48, 2),  # Prompt me
        (0.28, 1),  # Do + explain
        (0.00, 0),  # Do it for me
    ]

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.repo = LearnerRepository(conn)

    @classmethod
    def calculate_prediction_error(cls, actual_outcome: int, predicted_prob: float) -> float:
        """
        Mathematical definition:
        Error = Actual Outcome - Predicted Probability
        Where Actual Outcome = 1 (Success) or 0 (Unsuccessful / Assistance Required).
        """
        return round(float(actual_outcome) - float(predicted_prob), 4)

    @classmethod
    def update_probability(cls, current_prob: float, error: float, learning_rate: float = ALPHA) -> float:
        """
        Update estimated success probability based on prediction error.
        Clamped to [0.05, 0.98] to maintain probabilistic realism.
        """
        updated = current_prob + (learning_rate * error)
        clamped = max(0.05, min(0.98, updated))
        return round(clamped, 4)

    @classmethod
    def recommend_level(cls, predicted_prob: float) -> int:
        """
        Map success probability to appropriate Autonomy Level (0 to 4).
        Implements contingent scaffolding: higher capability yields higher autonomy.
        """
        for threshold, level in cls.LEVEL_THRESHOLDS:
            if predicted_prob >= threshold:
                return level
        return 0

    def get_skill_status(self, user_id: int, skill_id: str) -> Dict[str, Any]:
        """Fetch current skill record or initialize with defaults."""
        skill = self.repo.get_skill(user_id, skill_id)
        if not skill:
            self.repo.ensure_skills_initialized(user_id)
            skill = self.repo.get_skill(user_id, skill_id)
        return skill or {}

    def process_step_outcome(
        self,
        user_id: int,
        skill_id: str,
        actual_outcome: int,
        session_number: int = 1
    ) -> Dict[str, Any]:
        """
        Execute full Learner Model update cycle:
        1. Read current P(Success).
        2. Calculate prediction error: Error = Actual - Predicted.
        3. Update probability using learning rate.
        4. Recommend next Autonomy Level (0 to 4).
        5. Persist to learner_skills and learner_history.
        """
        skill = self.get_skill_status(user_id, skill_id)
        current_prob = float(skill.get("predicted_probability", 0.50))
        current_level = int(skill.get("current_level", 1))

        # 1 & 2. Calculate error
        error = self.calculate_prediction_error(actual_outcome, current_prob)

        # 3. Update probability
        new_prob = self.update_probability(current_prob, error)

        # 4. Recommend autonomy level
        recommended_level = self.recommend_level(new_prob)

        # 5. Save in database
        self.repo.record_attempt(
            user_id=user_id,
            skill_id=skill_id,
            actual_outcome=actual_outcome,
            predicted_prob=current_prob,
            prediction_error=error,
            new_prob=new_prob,
            new_level=recommended_level,
            session_number=session_number
        )

        return {
            "skill_id": skill_id,
            "previous_prob": current_prob,
            "actual_outcome": actual_outcome,
            "prediction_error": error,
            "new_probability": new_prob,
            "previous_level": current_level,
            "recommended_level": recommended_level,
            "level_change": recommended_level - current_level,
        }

    def get_all_skills(self, user_id: int) -> List[Dict[str, Any]]:
        """Return all tracked skills for user with level definitions."""
        skills = self.repo.get_skills_for_user(user_id)
        for s in skills:
            lvl = s["current_level"]
            s["level_info"] = config.AUTONOMY_LEVELS.get(lvl, config.AUTONOMY_LEVELS[2])
            s["prob_percent"] = round(s["predicted_probability"] * 100, 1)
        return skills

    def get_dependence_curve_data(self, user_id: int) -> Dict[str, Any]:
        """
        Generate data points for the Decreasing Dependence Curve:
        Across sessions, tracks how autonomy level increases (and AI assistance decreases).
        """
        history = self.repo.get_dependence_history(user_id)
        if not history:
            # Provide initial baseline points if no history exists yet
            return {
                "sessions": [1],
                "autonomy_levels": [1],
                "assistance_needed": [3],  # Inverted assistance metric: 4 - level
                "probabilities": [0.45],
                "errors": [0.0],
                "has_data": False
            }

        sessions = []
        levels = []
        assistance = []
        probs = []
        errors = []

        for idx, row in enumerate(history, start=1):
            sess = row.get("session_number", idx)
            lvl = int(row["autonomy_level"])
            sessions.append(sess)
            levels.append(lvl)
            assistance.append(4 - lvl)  # Level 0 = 4 (Max Help), Level 4 = 0 (Hands-off)
            probs.append(round(float(row["predicted_probability"]), 3))
            errors.append(round(float(row["prediction_error"]), 3))

        return {
            "sessions": sessions,
            "autonomy_levels": levels,
            "assistance_needed": assistance,
            "probabilities": probs,
            "errors": errors,
            "has_data": True
        }
