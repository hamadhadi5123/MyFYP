"""
Unit Tests for Adaptive Autonomy Controller & Progression Rules (Week 5 Day 3).
Tests:
- 5 Autonomy Levels (0 to 4)
- Calibrated probability thresholds
- Anti-flapping hysteresis & cooldown
- Step limit enforcement (max 1 level per transition)
- Structured transition decision returns
- Manual override tracking
"""

import sqlite3
import pytest

from database.initialization import init_database
from learner.autonomy_policy import recommend_level_from_probability, get_policy, AUTONOMY_THRESHOLDS
from learner.progression_rules import check_promotion_eligibility, check_demotion_necessity, enforce_step_limit
from learner.autonomy_controller import AutonomyController


@pytest.fixture
def test_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    init_database(conn)
    with conn:
        conn.execute(
            "INSERT INTO users (id, full_name, email, password_hash, password_salt) VALUES (1, 'Autonomy Student', 'student@datamind.edu', 'hash', 'salt')"
        )
    yield conn
    conn.close()


def test_autonomy_thresholds_mapping():
    assert recommend_level_from_probability(0.20) == 0
    assert recommend_level_from_probability(0.35) == 1
    assert recommend_level_from_probability(0.55) == 2
    assert recommend_level_from_probability(0.75) == 3
    assert recommend_level_from_probability(0.90) == 4


def test_enforce_step_limit():
    # If currently at level 1 and recommended is 4, limit to level 2
    assert enforce_step_limit(1, 4) == 2
    # If currently at level 3 and recommended is 0, limit to level 2
    assert enforce_step_limit(3, 0) == 2
    # Normal 1 step transitions
    assert enforce_step_limit(2, 3) == 3
    assert enforce_step_limit(2, 1) == 1


def test_hysteresis_single_failure_does_not_demote():
    # Student at level 3 has 1 failure
    history = [{"actual_outcome": 0}]
    needed, reason = check_demotion_necessity(current_level=3, recommended_level=2, independent_history=history)
    assert needed is False
    assert "demotion held" in reason.lower()

    # But 2 consecutive failures trigger demotion
    history_2 = [{"actual_outcome": 0}, {"actual_outcome": 0}]
    needed_2, reason_2 = check_demotion_necessity(current_level=3, recommended_level=2, independent_history=history_2)
    assert needed_2 is True
    assert "consecutive unsuccessful" in reason_2.lower()


def test_hysteresis_promotion_requires_evidence():
    # 1 success is not enough for promotion
    history_1 = [{"actual_outcome": 1}]
    eligible_1, _ = check_promotion_eligibility(current_level=2, recommended_level=3, independent_history=history_1)
    assert eligible_1 is False

    # 2 consecutive successes satisfy requirement
    history_2 = [{"actual_outcome": 1}, {"actual_outcome": 1}]
    eligible_2, reason_2 = check_promotion_eligibility(current_level=2, recommended_level=3, independent_history=history_2)
    assert eligible_2 is True
    assert "consecutive verified successes" in reason_2.lower()


def test_controller_structured_decision(test_db):
    controller = AutonomyController(test_db)
    cursor = test_db.cursor()
    cursor.execute("SELECT id FROM skills WHERE skill_code = 'S2'")
    skill_id = cursor.fetchone()["id"]

    # Record first attempt
    res = controller.record_attempt(
        user_id=1,
        skill_id=skill_id,
        actual_outcome=1,
        autonomy_level=2,
        evidence_type="independent_attempt"
    )

    # Verify structured fields
    assert "attempt_id" in res
    assert "skill_id" in res
    assert "previous_level" in res
    assert "recommended_level" in res
    assert "selected_level" in res
    assert "probability" in res
    assert "evidence_count" in res
    assert "decision_reason" in res
    assert "transition_allowed" in res


def test_manual_override(test_db):
    controller = AutonomyController(test_db)
    cursor = test_db.cursor()
    cursor.execute("SELECT id FROM skills WHERE skill_code = 'S1'")
    skill_id = cursor.fetchone()["id"]

    controller.manual_override_level(user_id=1, skill_id=skill_id, selected_level=1, reason="Student requested explanation")
    state = controller.get_skill_state(user_id=1, skill_id=skill_id)
    assert int(state["current_level"]) == 1

    # Check audit event
    cursor.execute("SELECT * FROM autonomy_events WHERE user_id = 1 AND skill_id = ?", (skill_id,))
    events = cursor.fetchall()
    assert len(events) >= 1
    assert "Manual Override" in events[-1]["reason"]


def test_control_condition_fading_disabled(test_db):
    """
    Experimental Control Group Verification:
    When fading_enabled is False, autonomy level remains locked at CONTROL_FIXED_LEVEL (e.g. Level 1)
    despite repeated verified successes. This provides the baseline for RCT pre/post comparisons.
    """
    controller = AutonomyController(test_db, fading_enabled=False, control_fixed_level=1)
    cursor = test_db.cursor()
    cursor.execute("SELECT id FROM skills WHERE skill_code = 'S2'")
    skill_id = cursor.fetchone()["id"]

    # 4 consecutive successes in treatment would promote to level 2 or 3
    for _ in range(4):
        res = controller.record_attempt(
            user_id=1,
            skill_id=skill_id,
            actual_outcome=1,
            autonomy_level=1,
            evidence_type="independent_attempt"
        )

    # Autonomy level must remain fixed at Level 1 for the control group
    assert res["next_level"] == 1
    assert "Control Condition" in res["decision_reason"]
    # But learner probability must still be tracked for research metrics
    assert res["probability"] > 0.50

