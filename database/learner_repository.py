"""
Repository for Learner Model persistence operations in SQLite.
Manages per-skill mastery tracking, prediction error logging,
and Decreasing Dependence Curve telemetry.
"""

import sqlite3
from typing import List, Dict, Any, Optional
import config


class LearnerRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def ensure_skills_initialized(self, user_id: int) -> None:
        """Seed default core skills for a user if they do not yet exist."""
        with self.conn:
            cursor = self.conn.cursor()
            for skill in config.CORE_SKILLS:
                cursor.execute(
                    """
                    INSERT OR IGNORE INTO learner_skills 
                    (user_id, skill_id, skill_name, current_level, predicted_probability, total_attempts, successful_attempts, last_prediction_error)
                    VALUES (?, ?, ?, ?, ?, 0, 0, 0.0)
                    """,
                    (
                        user_id,
                        skill["id"],
                        skill["name"],
                        skill.get("default_level", 1),
                        skill.get("initial_prob", 0.50),
                    )
                )

    def get_skills_for_user(self, user_id: int) -> List[Dict[str, Any]]:
        """Retrieve all tracked skills and their current mastery status for a user."""
        self.ensure_skills_initialized(user_id)
        query = """
            SELECT id, user_id, skill_id, skill_name, current_level, 
                   predicted_probability, total_attempts, successful_attempts,
                   last_prediction_error, updated_at
            FROM learner_skills
            WHERE user_id = ?
            ORDER BY id ASC
        """
        cursor = self.conn.cursor()
        cursor.execute(query, (user_id,))
        rows = cursor.fetchall()
        return [dict(r) for r in rows]

    def get_skill(self, user_id: int, skill_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve single skill record for a user."""
        query = """
            SELECT * FROM learner_skills
            WHERE user_id = ? AND skill_id = ?
        """
        cursor = self.conn.cursor()
        cursor.execute(query, (user_id, skill_id))
        row = cursor.fetchone()
        return dict(row) if row else None

    def record_attempt(
        self,
        user_id: int,
        skill_id: str,
        actual_outcome: int,
        predicted_prob: float,
        prediction_error: float,
        new_prob: float,
        new_level: int,
        session_number: int = 1
    ) -> None:
        """
        Record a learning attempt:
        1. Updates skill probability, level, attempt counters, and error in `learner_skills`.
        2. Logs telemetry point in `learner_history` for Decreasing Dependence Curve.
        """
        with self.conn:
            cursor = self.conn.cursor()
            # Update skill summary
            cursor.execute(
                """
                UPDATE learner_skills
                SET current_level = ?,
                    predicted_probability = ?,
                    total_attempts = total_attempts + 1,
                    successful_attempts = successful_attempts + ?,
                    last_prediction_error = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ? AND skill_id = ?
                """,
                (new_level, new_prob, 1 if actual_outcome == 1 else 0, prediction_error, user_id, skill_id)
            )

            # Insert history point
            cursor.execute(
                """
                INSERT INTO learner_history
                (user_id, session_number, skill_id, autonomy_level, predicted_probability, actual_outcome, prediction_error)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, session_number, skill_id, new_level, predicted_prob, actual_outcome, prediction_error)
            )

    def get_dependence_history(self, user_id: int) -> List[Dict[str, Any]]:
        """Retrieve chronological history records for Decreasing Dependence Curve visualization."""
        query = """
            SELECT id, user_id, session_number, skill_id, autonomy_level,
                   predicted_probability, actual_outcome, prediction_error, created_at
            FROM learner_history
            WHERE user_id = ?
            ORDER BY id ASC
        """
        cursor = self.conn.cursor()
        cursor.execute(query, (user_id,))
        rows = cursor.fetchall()
        return [dict(r) for r in rows]

    def get_research_metrics(self, user_id: int) -> Dict[str, Any]:
        """
        Compute headline empirical research metrics based on Wood, Bruner & Ross (1976):
        - Starting vs Ending Autonomy Level
        - Total Sessions and Interactions
        - Number of Skills Mastered (Level >= 3)
        - Mean Prediction Accuracy
        """
        skills = self.get_skills_for_user(user_id)
        history = self.get_dependence_history(user_id)

        if not history:
            starting_level = 1.0
            current_level = (
                sum(s["current_level"] for s in skills) / len(skills)
                if skills else 1.0
            )
            total_sessions = 1
            mean_error = 0.0
        else:
            starting_level = float(history[0]["autonomy_level"])
            current_level = float(history[-1]["autonomy_level"])
            total_sessions = max(h.get("session_number", 1) for h in history)
            mean_error = sum(abs(h["prediction_error"]) for h in history) / len(history)

        independent_skills = sum(1 for s in skills if s["current_level"] >= 3)
        total_attempts = sum(s["total_attempts"] for s in skills)
        successful_attempts = sum(s["successful_attempts"] for s in skills)
        success_rate = (successful_attempts / total_attempts * 100) if total_attempts > 0 else 0.0

        return {
            "starting_level": round(starting_level, 2),
            "current_level": round(current_level, 2),
            "level_delta": round(current_level - starting_level, 2),
            "total_sessions": total_sessions,
            "total_attempts": total_attempts,
            "independent_skills_count": independent_skills,
            "total_skills_count": len(skills),
            "success_rate": round(success_rate, 1),
            "mean_prediction_error": round(mean_error, 3),
        }
