"""
End-to-End Workflow Integration Test for Week 5 Adaptive Intelligence (Approach A).
Validates complete architectural pipeline:
User Login -> Dataset -> Analytical Skill -> Learner State -> AI Scaffolding Policy ->
Task Attempt Evaluation -> Beta-Binomial Update -> Autonomy Transition -> Audit Event ->
Analytics Dashboard Generation.
"""

import sqlite3
import pytest
import pandas as pd
import numpy as np

from database.initialization import init_database
from core.auth import register_user
from learner.learner_model import LearnerModel
from ai.planner import AIPlanner
from ai.assistance_policy import AssistancePolicy
from analytics.progress_analyzer import ProgressAnalyzer


@pytest.fixture
def integration_env():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    init_database(conn)

    # 1. Register student
    ok, msg, user_id = register_user("Ali Student", "ali@datamind.edu", "Password123!", "Password123!", conn)
    assert ok is True
    assert user_id is not None

    # 2. Benchmark DataFrame
    df = pd.DataFrame({
        "Age": [20, 22, np.nan, 25, 23],
        "Score": [80, 90, 85, np.nan, 95]
    })

    yield {"conn": conn, "user_id": user_id, "df": df}
    conn.close()


def test_complete_adaptive_lifecycle(integration_env):
    conn = integration_env["conn"]
    user_id = integration_env["user_id"]
    df = integration_env["df"]

    # 1. Initialize Learner Model
    model = LearnerModel(conn)
    model.initialize_skills_for_user(user_id)

    # 2. Select Skill S2 (Missing Values)
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM skills WHERE skill_code = 'S2'")
    s2_id = cursor.fetchone()["id"]

    init_state = model.get_skill_state(user_id, s2_id)
    assert float(init_state["predicted_probability"]) == 0.50
    assert int(init_state["current_level"]) == 0

    # 3. Request AI assistance at Level 2 (Prompt Me)
    planner = AIPlanner(conn)
    plan = planner.plan_and_respond(
        query="How do I impute missing values in Age?",
        autonomy_level=2,
        skill_code="S2",
        skill_name="Missing Values",
        user_id=user_id,
        df=df
    )
    assert plan["autonomy_level"] == 2
    assert "Prompt Me" in plan["response"]
    assert "Guiding Questions" in plan["response"]

    # 4. Student executes first task independently and succeeds
    res1 = model.record_attempt(
        user_id=user_id,
        skill_id=s2_id,
        actual_outcome=1,
        autonomy_level=2,
        student_confidence=4,
        task_difficulty=2,
        evidence_type="independent_attempt"
    )
    assert res1["probability"] == 0.60  # alpha=3, beta=2 -> 3/5 = 0.60
    assert res1["recommended_level"] == 2

    # 5. Student executes second task independently and succeeds
    res2 = model.record_attempt(
        user_id=user_id,
        skill_id=s2_id,
        actual_outcome=1,
        autonomy_level=2,
        student_confidence=5,
        task_difficulty=2,
        evidence_type="independent_attempt"
    )
    # alpha=4, beta=2 -> 4/6 = 0.6667
    assert res2["probability"] > 0.65
    assert res2["next_level"] == 1
    assert res2["level_changed"] is True

    # 6. Student executes third task independently and succeeds
    res3 = model.record_attempt(
        user_id=user_id,
        skill_id=s2_id,
        actual_outcome=1,
        autonomy_level=2,
        student_confidence=5,
        task_difficulty=2,
        evidence_type="independent_attempt"
    )
    # alpha=5, beta=2 -> 5/7 = 0.7143 -> threshold 0.70 reached for Level 3 recommendation!
    assert res3["probability"] > 0.70
    assert res3["recommended_level"] == 3

    # 7. Verify Autonomy Event audit logging
    cursor.execute("SELECT * FROM autonomy_events WHERE user_id = ? AND skill_id = ?", (user_id, s2_id))
    events = cursor.fetchall()
    assert len(events) >= 1
    assert events[-1]["new_level"] == 1

    # 8. Generate Analytics Dashboard Report
    analyzer = ProgressAnalyzer(conn)
    report = analyzer.generate_full_report(user_id)
    assert report["total_attempts"] == 3
    assert report["independent_success_rate"] == 100.0
    assert report["assistance_dependency_rate"] == 0.0
    assert report["brier_score"] < 0.20
    assert len(report["skill_mastery"]) == 6

    # 9. Verify Plotly charts generate without exception
    fig_mastery = analyzer.build_skill_mastery_chart(report["skill_mastery"])
    fig_autonomy = analyzer.build_autonomy_progression_chart(report["progression_series"])
    assert fig_mastery is not None
    assert fig_autonomy is not None
