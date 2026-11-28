"""
Comprehensive Unit Tests for Advanced Learner Model (Week 5 Day 1).
Tests:
- Separate learner states for all six analytical skills (S1–S6)
- Beta-Binomial prior initialization (alpha=2, beta=2, P=0.50)
- Parameter updates: alpha increases on success, beta increases on failure
- Skill isolation: updates to one skill do not affect other skills
- SkillTracker detailed telemetry and difficulty breakdowns
- PerformanceTracker holistic velocity and dependency metrics
"""

import sqlite3
import pytest

from database.schema import initialize_schema
from database.initialization import init_database
from learner.learner_model import LearnerModel
from learner.probability import calculate_probability, update_beta_binomial
from learner.skill_tracker import SkillTracker, CANONICAL_SKILLS
from learner.performance_tracker import PerformanceTracker


@pytest.fixture
def test_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    init_database(conn)
    with conn:
        conn.execute(
            "INSERT INTO users (id, full_name, email, password_hash, password_salt) VALUES (1, 'Test Student', 'student@test.edu', 'hash', 'salt')"
        )
    yield conn
    conn.close()


def test_probability_calculation():
    assert calculate_probability(2.0, 2.0) == 0.50
    assert calculate_probability(3.0, 2.0) == 0.60
    assert calculate_probability(2.0, 3.0) == 0.40
    assert calculate_probability(9.0, 1.0) == 0.90


def test_beta_binomial_updates():
    # Success branch
    a1, b1, p1 = update_beta_binomial(2.0, 2.0, success=True)
    assert a1 == 3.0
    assert b1 == 2.0
    assert p1 == 0.60

    # Failure branch
    a2, b2, p2 = update_beta_binomial(2.0, 2.0, success=False)
    assert a2 == 2.0
    assert b2 == 3.0
    assert p2 == 0.40


def test_six_skills_have_separate_states(test_db):
    model = LearnerModel(test_db)
    skills = model.get_all_skills_with_state(user_id=1)
    assert len(skills) == 6

    # Verify canonical skill codes
    skill_codes = {s["skill_code"] for s in skills}
    assert skill_codes == {"S1", "S2", "S3", "S4", "S5", "S6"}

    # Verify all initial states have prior alpha=2, beta=2, prob=0.50
    for s in skills:
        assert float(s["alpha"]) == 2.0
        assert float(s["beta"]) == 2.0
        assert float(s["predicted_probability"]) == 0.50


def test_skill_isolation(test_db):
    model = LearnerModel(test_db)
    cursor = test_db.cursor()
    cursor.execute("SELECT id FROM skills WHERE skill_code = 'S1'")
    s1_id = cursor.fetchone()["id"]
    cursor.execute("SELECT id FROM skills WHERE skill_code = 'S2'")
    s2_id = cursor.fetchone()["id"]

    # Record 2 independent successes on S1
    model.record_attempt(user_id=1, skill_id=s1_id, actual_outcome=1, autonomy_level=3, evidence_type="independent_attempt")
    model.record_attempt(user_id=1, skill_id=s1_id, actual_outcome=1, autonomy_level=3, evidence_type="independent_attempt")

    s1_state = model.get_skill_state(user_id=1, skill_id=s1_id)
    s2_state = model.get_skill_state(user_id=1, skill_id=s2_id)

    # S1 updated with recency decay (lambda=0.92): alpha = 2 + 0.92*(3-2) + 1 = 3.92, beta = 2.0
    assert round(float(s1_state["alpha"]), 2) == 3.92
    assert float(s1_state["beta"]) == 2.0
    assert float(s1_state["predicted_probability"]) > 0.65

    # S2 remains unpolluted: alpha = 2, beta = 2, prob = 0.50
    assert float(s2_state["alpha"]) == 2.0
    assert float(s2_state["beta"]) == 2.0
    assert float(s2_state["predicted_probability"]) == 0.50


def test_skill_tracker_detailed_profile(test_db):
    model = LearnerModel(test_db)
    cursor = test_db.cursor()
    cursor.execute("SELECT id FROM skills WHERE skill_code = 'S2'")
    s2_id = cursor.fetchone()["id"]

    model.record_attempt(user_id=1, skill_id=s2_id, actual_outcome=1, autonomy_level=3, student_confidence=4, time_taken=45.0, task_difficulty=2)
    profile = model.get_detailed_skill_profile(user_id=1, skill_id=s2_id)

    assert profile["total_attempts"] == 1
    assert profile["successful_attempts"] == 1
    assert profile["average_confidence"] == 4.0
    assert profile["average_response_time"] == 45.0
    assert profile["difficulty_breakdown"][2]["total"] == 1


def test_performance_tracker_summary(test_db):
    model = LearnerModel(test_db)
    cursor = test_db.cursor()
    cursor.execute("SELECT id FROM skills WHERE skill_code = 'S1'")
    s1_id = cursor.fetchone()["id"]

    model.record_attempt(user_id=1, skill_id=s1_id, actual_outcome=1, autonomy_level=4, evidence_type="independent_attempt")
    summary = model.get_user_performance_summary(user_id=1)

    assert summary["total_attempts"] == 1
    assert summary["independent_attempts"] == 1
    assert summary["independent_success_rate"] == 100.0
