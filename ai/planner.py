"""
AI Planner for DataMind.
Translates student requests into pedagogical plans calibrated to the active Autonomy Level (0–4).
Grounds all generated responses in deterministic calculations and enforces scaffolding policies.
"""

from typing import Dict, Any, Optional
import pandas as pd
import sqlite3

from ai.response_builder import ResponseBuilder
from ai.executor import execute_verified_analysis


class AIPlanner:
    def __init__(self, conn: Optional[sqlite3.Connection] = None):
        self.conn = conn
        self.builder = ResponseBuilder(conn)

    def plan_and_respond(
        self,
        query: str,
        autonomy_level: int,
        skill_code: str = "S2",
        skill_name: str = "Missing Value Analysis",
        user_id: Optional[int] = None,
        conversation_id: Optional[int] = None,
        dataset_id: Optional[int] = None,
        user_role: str = "student",
        df: Optional[pd.DataFrame] = None
    ) -> Dict[str, Any]:
        """
        Produce a pedagogically calibrated response matching the Autonomy Dial level.
        Uses verified execution from data_engine/executor, applies enterprise security guardrails,
        and leverages conversation memory.
        """
        return self.builder.build_response(
            query=query,
            autonomy_level=autonomy_level,
            skill_code=skill_code,
            skill_name=skill_name,
            user_id=user_id,
            conversation_id=conversation_id,
            dataset_id=dataset_id,
            user_role=user_role,
            df=df
        )
