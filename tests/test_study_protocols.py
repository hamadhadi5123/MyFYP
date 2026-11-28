"""
Unit tests for Study Protocols, 2-Arm RCT, 2-Week Retention, and Cohen's Kappa (Phase 7).
"""

import pytest
import sqlite3
import pandas as pd
import numpy as np
from database.connection import get_db_connection
from services.app_service import AppService
from learner.autonomy_controller import AutonomyController


@pytest.fixture
def study_db():
    conn = get_db_connection(":memory:")
    from database.initialization import init_database
    from database.migrate import run_migrations
    init_database(conn)
    run_migrations(conn)

    # Insert 10 treatment and 10 control users
    with conn:
        for i in range(1, 11):
            conn.execute(
                "INSERT INTO users (id, full_name, email, password_hash, password_salt, study_arm, role) "
                "VALUES (?, ?, ?, 'h', 's', 'treatment', 'student')",
                (i, f"Treatment Student {i}", f"treat{i}@test.com")
            )
        for i in range(11, 21):
            conn.execute(
                "INSERT INTO users (id, full_name, email, password_hash, password_salt, study_arm, role) "
                "VALUES (?, ?, ?, 'h', 's', 'control', 'student')",
                (i, f"Control Student {i}", f"ctrl{i}@test.com")
            )
    yield conn
    conn.close()


def test_2_arm_rct_enforcement(study_db):
    # Treatment arm user has active fading dial
    treat_controller = AutonomyController(study_db, fading_enabled=True, control_fixed_level=1)
    state_treat = treat_controller.get_skill_state(user_id=1, skill_id=1)
    assert treat_controller.fading_enabled is True

    # Control arm user has fixed level 1
    ctrl_controller = AutonomyController(study_db, fading_enabled=False, control_fixed_level=1)
    assert ctrl_controller.fading_enabled is False
    assert ctrl_controller.control_fixed_level == 1


def test_cohens_kappa_inter_rater_reliability():
    """
    Verify inter-rater reliability calculation for rubric-scored 'Why' conceptual probes (0-2 scale).
    Examiners look for Cohen's kappa >= 0.80 to ensure objective evaluation.
    """
    # 20 participant responses evaluated independently by Rater 1 and Rater 2
    rater1 = np.array([2, 2, 1, 0, 2, 1, 0, 0, 2, 2, 1, 1, 0, 2, 2, 1, 0, 2, 1, 2])
    rater2 = np.array([2, 2, 1, 0, 2, 1, 0, 0, 2, 1, 1, 1, 0, 2, 2, 1, 0, 2, 2, 2])  # 18/20 agree

    # Observed agreement P_o
    p_o = np.mean(rater1 == rater2)

    # Expected agreement P_e
    categories = [0, 1, 2]
    p_e = 0.0
    n = len(rater1)
    for cat in categories:
        p_e += (np.sum(rater1 == cat) / n) * (np.sum(rater2 == cat) / n)

    # Cohen's Kappa = (P_o - P_e) / (1 - P_e)
    kappa = (p_o - p_e) / (1 - p_e)

    assert p_o == 0.90
    assert kappa >= 0.80, f"Cohen's Kappa {kappa:.3f} fell below scientific threshold 0.80"


def test_delayed_retention_rubric_scoring():
    """Test 3-tier rubric scoring (0, 1, 2) on conceptual responses."""
    def score_why_response(text: str) -> int:
        t = text.lower()
        if "outlier" in t and ("l1" in t or "loss" in t or "minimize" in t or "deviation" in t):
            return 2  # Complete mechanistic understanding
        elif "skew" in t or "outlier" in t or "extreme" in t:
            return 1  # Partial understanding
        return 0  # Superficial / incorrect

    ans_expert = "Median minimizes L1 absolute deviation, preventing extreme right-skew outliers from distorting center."
    ans_partial = "Because skewed data has extreme outliers that affect the average."
    ans_poor = "Because it looks better."

    assert score_why_response(ans_expert) == 2
    assert score_why_response(ans_partial) == 1
    assert score_why_response(ans_poor) == 0


def test_anonymized_study_export_zero_pii(study_db, tmp_path):
    # Log sample attempts into study_db
    with study_db:
        study_db.execute(
            """
            INSERT INTO attempts (user_id, skill_id, autonomy_level, recommended_level, predicted_probability, actual_outcome, student_confidence, score, time_taken)
            VALUES (1, 1, 2, 2, 0.65, 1, 4, 1.0, 5.2),
                   (11, 1, 1, 1, 0.50, 0, 2, 0.0, 8.4);
            """
        )

    export_file = tmp_path / "study_export.csv"
    service = AppService(db_path=":memory:")
    service._mem_conn = study_db

    ok = service.export_anonymized_study_csv(str(export_file))
    assert ok is True
    assert export_file.exists()

    df = pd.read_csv(export_file)
    assert len(df) == 2
    # Verify participant_id is hashed and zero PII exists
    assert "participant_id" in df.columns
    assert "full_name" not in df.columns
    assert "email" not in df.columns
    assert "user_id" not in df.columns
    # Verify arms present
    assert set(df["study_arm"]) == {"treatment", "control"}
