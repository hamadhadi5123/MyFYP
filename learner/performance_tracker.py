"""
Performance Tracker for DataMind Learner Model.
Tracks overall student problem-solving velocity, assistance consumption,
and competency trends across sessions.
"""

from typing import Dict, Any, List, Optional
import sqlite3


class PerformanceTracker:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def get_user_performance_summary(self, user_id: int) -> Dict[str, Any]:
        """Compute holistic performance indicators across all skills."""
        cursor = self.conn.cursor()
        cursor.execute(
            """
            SELECT * FROM attempts 
            WHERE user_id = ? 
            ORDER BY created_at ASC
            """,
            (user_id,)
        )
        attempts = [dict(r) for r in cursor.fetchall()]

        total_attempts = len(attempts)
        if total_attempts == 0:
            return {
                "total_attempts": 0,
                "independent_attempts": 0,
                "assisted_attempts": 0,
                "overall_success_rate": 0.0,
                "independent_success_rate": 0.0,
                "assistance_dependency_rate": 0.0,
                "average_time_seconds": 0.0,
                "total_hints_used": 0,
                "competency_trend": "New Learner"
            }

        independent_attempts = [
            a for a in attempts if a.get("evidence_type") == "independent_attempt"
        ]
        assisted_attempts = [
            a for a in attempts if a.get("evidence_type") != "independent_attempt"
        ]

        indep_successes = sum(1 for a in independent_attempts if a.get("actual_outcome") == 1)
        total_successes = sum(1 for a in attempts if a.get("actual_outcome") == 1)
        total_hints = sum(int(a.get("assistance_count", 0)) for a in attempts)
        total_time = sum(float(a.get("time_taken", 0.0)) for a in attempts)

        indep_sr = (indep_successes / len(independent_attempts) * 100.0) if independent_attempts else 0.0
        overall_sr = (total_successes / total_attempts * 100.0)
        dep_rate = (len(assisted_attempts) / total_attempts * 100.0)
        avg_time = (total_time / total_attempts)

        # Recent trend analysis (last 5 attempts)
        recent = attempts[-5:]
        recent_successes = sum(1 for a in recent if a.get("actual_outcome") == 1)
        if len(recent) < 3:
            trend = "Calibrating"
        elif recent_successes >= 4:
            trend = "Mastery Accelerating"
        elif recent_successes <= 1:
            trend = "Needs Scaffolding"
        else:
            trend = "Progressing Steadily"

        return {
            "total_attempts": total_attempts,
            "independent_attempts": len(independent_attempts),
            "assisted_attempts": len(assisted_attempts),
            "overall_success_rate": round(overall_sr, 2),
            "independent_success_rate": round(indep_sr, 2),
            "assistance_dependency_rate": round(dep_rate, 2),
            "average_time_seconds": round(avg_time, 2),
            "total_hints_used": total_hints,
            "competency_trend": trend
        }
