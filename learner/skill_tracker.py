"""
Skill Tracker for DataMind Learner Model.
Manages the canonical six analytical skills and calculates detailed per-skill telemetry:
- S1: Dataset Inspection
- S2: Missing Values
- S3: Duplicate Detection
- S4: Descriptive Statistics
- S5: Data Visualization
- S6: Correlation Interpretation
"""

from typing import Dict, Any, List, Optional
import sqlite3
from datetime import datetime


CANONICAL_SKILLS = [
    {
        "code": "S1",
        "name": "Dataset Inspection",
        "category": "Data Understanding",
        "description": "Inspect dataset dimensions, schema, column data types, and head/tail records."
    },
    {
        "code": "S2",
        "name": "Missing Values",
        "category": "Data Cleaning",
        "description": "Identify null values, compute missing percentages, and select appropriate imputation strategies."
    },
    {
        "code": "S3",
        "name": "Duplicate Detection",
        "category": "Data Cleaning",
        "description": "Detect duplicate rows and understand deduplication impact on statistical validity."
    },
    {
        "code": "S4",
        "name": "Descriptive Statistics",
        "category": "Statistical Analysis",
        "description": "Calculate and interpret central tendency (mean, median, mode) and dispersion (std dev, IQR)."
    },
    {
        "code": "S5",
        "name": "Data Visualization",
        "category": "Exploratory Analysis",
        "description": "Select and generate appropriate visual charts matching variable types."
    },
    {
        "code": "S6",
        "name": "Correlation Interpretation",
        "category": "Advanced Analytics",
        "description": "Compute correlation matrices and interpret linear relationships without claiming causation."
    }
]


class SkillTracker:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def get_skill_by_code(self, skill_code: str) -> Optional[Dict[str, Any]]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM skills WHERE skill_code = ?", (skill_code,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_skill_by_id(self, skill_id: int) -> Optional[Dict[str, Any]]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM skills WHERE id = ?", (skill_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_detailed_skill_profile(self, user_id: int, skill_id: int) -> Dict[str, Any]:
        """
        Assemble comprehensive learner state and historical metrics for a specific skill:
        - Current probability
        - Total / successful / failed attempts
        - Current / recommended / previous autonomy levels
        - Student confidence average
        - Average response time
        - Assistance count
        - Last attempt date
        - Recent performance trend
        - Difficulty-wise breakdown
        """
        cursor = self.conn.cursor()
        
        # Skill info
        cursor.execute("SELECT * FROM skills WHERE id = ?", (skill_id,))
        skill_row = cursor.fetchone()
        skill_info = dict(skill_row) if skill_row else {"skill_code": "UNKNOWN", "skill_name": "Unknown"}

        # Learner state
        cursor.execute(
            "SELECT * FROM learner_states WHERE user_id = ? AND skill_id = ?",
            (user_id, skill_id)
        )
        state_row = cursor.fetchone()
        if not state_row:
            # Default prior state: Wood, Bruner & Ross (1976) initial modeling starts at Level 0
            alpha, beta, prob, curr_lvl, rec_lvl = 2.0, 2.0, 0.50, 0, 0
        else:
            alpha = float(state_row["alpha"])
            beta = float(state_row["beta"])
            prob = float(state_row["predicted_probability"])
            curr_lvl = int(state_row["current_level"])
            rec_lvl = int(state_row["recommended_level"])

        # Attempt telemetry
        cursor.execute(
            """
            SELECT * FROM attempts 
            WHERE user_id = ? AND skill_id = ? 
            ORDER BY created_at ASC
            """,
            (user_id, skill_id)
        )
        attempts = [dict(r) for r in cursor.fetchall()]

        total_attempts = len(attempts)
        successful_attempts = sum(1 for a in attempts if a.get("actual_outcome") == 1)
        failed_attempts = total_attempts - successful_attempts

        avg_confidence = (
            sum(float(a.get("student_confidence", 3)) for a in attempts) / total_attempts
            if total_attempts > 0 else 3.0
        )
        avg_response_time = (
            sum(float(a.get("time_taken", 0.0)) for a in attempts) / total_attempts
            if total_attempts > 0 else 0.0
        )
        total_assistance = sum(int(a.get("assistance_count", 0)) for a in attempts)
        last_attempt_date = attempts[-1]["created_at"] if attempts else None

        # Recent performance trend (last 5 attempts: 1 for success, 0 for failure)
        recent_trend = [a.get("actual_outcome", 0) for a in attempts[-5:]]

        # Difficulty-aware breakdown (1=Easy, 2=Medium, 3=Hard)
        diff_stats = {1: {"total": 0, "success": 0}, 2: {"total": 0, "success": 0}, 3: {"total": 0, "success": 0}}
        for a in attempts:
            diff = int(a.get("task_difficulty", 1))
            if diff in diff_stats:
                diff_stats[diff]["total"] += 1
                if a.get("actual_outcome") == 1:
                    diff_stats[diff]["success"] += 1

        # Previous autonomy level from audit events or initial
        cursor.execute(
            """
            SELECT previous_level FROM autonomy_events 
            WHERE user_id = ? AND skill_id = ? 
            ORDER BY created_at DESC LIMIT 1
            """,
            (user_id, skill_id)
        )
        event_row = cursor.fetchone()
        prev_lvl = int(event_row["previous_level"]) if event_row else curr_lvl

        return {
            "skill_id": skill_id,
            "skill_code": skill_info.get("skill_code"),
            "skill_name": skill_info.get("skill_name"),
            "category": skill_info.get("category"),
            "alpha": alpha,
            "beta": beta,
            "current_probability": prob,
            "current_level": curr_lvl,
            "recommended_level": rec_lvl,
            "previous_level": prev_lvl,
            "total_attempts": total_attempts,
            "successful_attempts": successful_attempts,
            "failed_attempts": failed_attempts,
            "success_rate": round(successful_attempts / total_attempts, 4) if total_attempts > 0 else 0.0,
            "average_confidence": round(avg_confidence, 2),
            "average_response_time": round(avg_response_time, 2),
            "total_assistance_count": total_assistance,
            "last_attempt_date": last_attempt_date,
            "recent_trend": recent_trend,
            "difficulty_breakdown": diff_stats
        }
