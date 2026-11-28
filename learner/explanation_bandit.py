"""
Multi-Armed Bandit for Adaptive Explanation Modalities (Part B).
Implements Thompson Sampling over 5 cognitive modalities:
- procedural: Step-by-step sequential operations
- formulaic: Mathematical / algebraic formulation
- analogical: Real-world metaphor and mental models
- visual: Spatial layout, ASCII diagram, and tabular flow
- causal: Counterfactuals, mechanics, and failure modes

Features:
- Beta-Binomial conjugate updating: Beta(alpha_m, beta_m).
- Bayesian decay gamma = 0.90 to track evolving cognitive needs.
- Downstream reward: reward = 1 if and only if learner independently succeeds on subsequent probe.
"""

import math
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import sqlite3
from database.connection import get_db_connection


MODALITIES = ["procedural", "formulaic", "analogical", "visual", "causal"]
BAYESIAN_DECAY_GAMMA = 0.90


class ExplanationBandit:
    """Adaptive Thompson Sampling Bandit for learning modality preference."""

    @classmethod
    def _ensure_bandit_table(cls, conn: sqlite3.Connection) -> None:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS bandit_state (
                    user_id INTEGER NOT NULL,
                    skill_code TEXT NOT NULL,
                    modality TEXT NOT NULL,
                    alpha REAL NOT NULL DEFAULT 1.0,
                    beta REAL NOT NULL DEFAULT 1.0,
                    pull_count INTEGER DEFAULT 0,
                    last_updated TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (user_id, skill_code, modality)
                );
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS explanation_feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    skill_id INTEGER DEFAULT 1,
                    explanation_type TEXT DEFAULT 'procedural',
                    skill_code TEXT NOT NULL DEFAULT 'S1',
                    modality TEXT NOT NULL DEFAULT 'procedural',
                    clicked_helpful INTEGER NOT NULL DEFAULT 1,
                    unassisted_success INTEGER DEFAULT NULL,
                    timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            # Ensure columns exist if table was created in an older migration
            for col, col_def in [
                ("skill_id", "INTEGER DEFAULT 1"),
                ("explanation_type", "TEXT DEFAULT 'procedural'"),
                ("skill_code", "TEXT NOT NULL DEFAULT 'S1'"),
                ("modality", "TEXT NOT NULL DEFAULT 'procedural'"),
                ("clicked_helpful", "INTEGER NOT NULL DEFAULT 1"),
                ("unassisted_success", "INTEGER DEFAULT NULL"),
            ]:
                try:
                    conn.execute(f"ALTER TABLE explanation_feedback ADD COLUMN {col} {col_def};")
                except sqlite3.OperationalError:
                    pass

    @classmethod
    def get_state(
        cls, user_id: int, skill_code: str, conn: Optional[sqlite3.Connection] = None
    ) -> Dict[str, Tuple[float, float]]:
        """Retrieve current (alpha, beta) parameters for all modalities."""
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True

        cls._ensure_bandit_table(conn)
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT modality, alpha, beta FROM bandit_state
            WHERE user_id = ? AND skill_code = ?;
            """,
            (user_id, skill_code.upper()),
        )
        rows = cursor.fetchall()
        existing = {r["modality"]: (float(r["alpha"]), float(r["beta"])) for r in rows}

        result = {}
        for m in MODALITIES:
            result[m] = existing.get(m, (1.0, 1.0))

        if should_close:
            conn.close()
        return result

    @classmethod
    def select_modality(
        cls, user_id: int, skill_code: str, conn: Optional[sqlite3.Connection] = None
    ) -> Tuple[str, Dict[str, float]]:
        """
        Sample theta ~ Beta(alpha_m, beta_m) for each arm and select argmax theta.
        Returns (chosen_modality, sampled_thetas).
        """
        state = cls.get_state(user_id, skill_code, conn)
        sampled_thetas = {}

        for m in MODALITIES:
            alpha, beta = state[m]
            # Thompson sampling draw
            theta = float(np.random.beta(alpha, beta))
            sampled_thetas[m] = round(theta, 4)

        chosen_modality = max(sampled_thetas, key=sampled_thetas.get)
        return chosen_modality, sampled_thetas

    @classmethod
    def update_reward(
        cls,
        user_id: int,
        skill_code: str,
        modality: str,
        success: bool,
        conn: Optional[sqlite3.Connection] = None,
    ) -> Tuple[float, float]:
        """
        Update Beta posterior with Bayesian decay:
        alpha_m <- 1 + gamma * (alpha_m - 1) + (1 if success else 0)
        beta_m  <- 1 + gamma * (beta_m - 1)  + (0 if success else 1)
        """
        if modality not in MODALITIES:
            return 1.0, 1.0

        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True

        cls._ensure_bandit_table(conn)
        state = cls.get_state(user_id, skill_code, conn)
        cur_alpha, cur_beta = state.get(modality, (1.0, 1.0))

        # Apply Bayesian decay to prevent cognitive ossification
        decayed_alpha = 1.0 + BAYESIAN_DECAY_GAMMA * (cur_alpha - 1.0)
        decayed_beta = 1.0 + BAYESIAN_DECAY_GAMMA * (cur_beta - 1.0)

        new_alpha = decayed_alpha + (1.0 if success else 0.0)
        new_beta = decayed_beta + (0.0 if success else 1.0)

        with conn:
            conn.execute(
                """
                INSERT INTO bandit_state (user_id, skill_code, modality, alpha, beta, pull_count)
                VALUES (?, ?, ?, ?, ?, 1)
                ON CONFLICT(user_id, skill_code, modality) DO UPDATE SET
                    alpha = excluded.alpha,
                    beta = excluded.beta,
                    pull_count = pull_count + 1,
                    last_updated = CURRENT_TIMESTAMP;
                """,
                (user_id, skill_code.upper(), modality, new_alpha, new_beta),
            )

            # Record in explanation_feedback table as well
            # Map S1-S6 to integer skill_id for foreign key and legacy schema compatibility
            skill_map = {"S1": 1, "S2": 2, "S3": 3, "S4": 4, "S5": 5, "S6": 6}
            skill_id = skill_map.get(skill_code.upper(), 1)
            conn.execute(
                """
                INSERT INTO explanation_feedback (
                    user_id, skill_id, explanation_type, skill_code, modality, clicked_helpful, unassisted_success
                ) VALUES (?, ?, ?, ?, ?, 1, ?);
                """,
                (user_id, skill_id, modality, skill_code.upper(), modality, 1 if success else 0),
            )

        if should_close:
            conn.close()

        return new_alpha, new_beta

    @classmethod
    def get_modality_distribution(
        cls, user_id: int, skill_code: str, conn: Optional[sqlite3.Connection] = None
    ) -> Dict[str, Dict[str, float]]:
        """
        Returns expected probability E[theta] = alpha / (alpha + beta) and sample counts
        for UI visualization.
        """
        state = cls.get_state(user_id, skill_code, conn)
        result = {}
        for m, (alpha, beta) in state.items():
            expected_p = alpha / (alpha + beta)
            result[m] = {
                "alpha": round(alpha, 2),
                "beta": round(beta, 2),
                "expected_probability": round(expected_p, 3),
            }
        return result
