"""
Mathematical Property and Invariance Tests for DataMind Learner Model.
Directly validates fixes for P0 #1 (Cold-Start Deadlock) and P0 #2 (Level 4 Reachability & Decay).
Tests:
1. Cold-start deadlock resolution via Prediction-First protocol and Diagnostic initialization.
2. Level 4 reachability within 5-6 consecutive successes under recency decay and difficulty weighting.
3. Recovery from early mistakes via Bayesian exponential decay.
4. Difficulty tiers providing differential evidence weights (Tier 3 > Tier 1).
5. Mathematical invariants (monotonicity, strictly bounded in [0, 4], non-flapping hysteresis).
"""

import sqlite3
import pytest

from database.initialization import init_database
from learner.autonomy_controller import AutonomyController
from learner.learner_model import LearnerModel
from learner.probability import update_beta_binomial, calculate_probability, DIFFICULTY_WEIGHTS


@pytest.fixture
def test_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    init_database(conn)
    with conn:
        conn.execute("INSERT INTO users (id, full_name, email, password_hash, password_salt) VALUES (1, 'Property Student', 'prop@test.edu', 'h', 's')")
    yield conn
    conn.close()


def test_cold_start_deadlock_broken_via_prediction_protocol(test_db):
    """
    P0 #1 Fix:
    At Level 0, if the student commits a prior prediction before the AI reveals the solution,
    that prediction is credited as independent evidence. This breaks the deadlock and promotes them!
    """
    controller = AutonomyController(test_db, fading_enabled=True)
    cursor = test_db.cursor()
    cursor.execute("SELECT id FROM skills WHERE skill_code = 'S1'")
    skill_id = cursor.fetchone()["id"]

    # Student makes 2 successful predictions prior to AI reveal
    res1 = controller.record_attempt(
        user_id=1,
        skill_id=skill_id,
        actual_outcome=1,
        autonomy_level=0,
        is_prediction=True
    )
    assert res1["evidence_count"] == 1
    assert res1["probability"] > 0.50

    res2 = controller.record_attempt(
        user_id=1,
        skill_id=skill_id,
        actual_outcome=1,
        autonomy_level=0,
        is_prediction=True
    )
    # 2 consecutive successful predictions promote learner to Level 1!
    assert res2["next_level"] == 1
    assert res2["level_changed"] is True
    assert "Promoted to Level 1" in res2["decision_reason"]


def test_diagnostic_pretest_sets_informed_priors(test_db):
    """
    P0 #1 Fix:
    Diagnostic onboarding quiz initializes informed priors:
    Proficient skills start directly at Level 2, completely bypassing the cold-start deadlock.
    """
    model = LearnerModel(test_db)
    # Student passes S1, S2 diagnostic, fails S6
    quiz_results = {"S1": True, "S2": True, "S6": False}
    model.initialize_skills_with_diagnostic(user_id=1, diagnostic_results=quiz_results)

    cursor = test_db.cursor()
    cursor.execute("SELECT id FROM skills WHERE skill_code = 'S1'")
    s1_id = cursor.fetchone()["id"]
    cursor.execute("SELECT id FROM skills WHERE skill_code = 'S6'")
    s6_id = cursor.fetchone()["id"]

    s1_state = model.get_skill_state(1, s1_id)
    assert s1_state["current_level"] == 2
    assert s1_state["predicted_probability"] == 0.60  # 3.0 / (3.0 + 2.0)

    s6_state = model.get_skill_state(1, s6_id)
    assert s6_state["current_level"] == 1
    assert s6_state["predicted_probability"] == round(1.5 / 4.5, 4)


def test_level_4_is_mathematically_reachable_within_6_successes():
    """
    P0 #2 Fix:
    Under recency decay (lambda=0.92) and recalibrated threshold (0.80),
    Level 4 is reachable in 5-6 consecutive successes, not 15!
    """
    alpha, beta = 2.0, 2.0  # initial prior: P = 0.50
    probs = []

    # Execute 6 consecutive successful tasks with Hard tier weight (1.30)
    for step in range(1, 7):
        alpha, beta, p = update_beta_binomial(
            alpha=alpha,
            beta=beta,
            success=True,
            weight=DIFFICULTY_WEIGHTS[3],  # Tier 3 (Hard) tasks
            decay_lambda=0.92
        )
        probs.append(p)

    # By step 6, probability must cross the Level 4 threshold (>= 0.80)
    assert probs[-1] >= 0.80, f"Expected probability >= 0.80 after 6 successes, got {probs[-1]}"


def test_recovery_from_early_mistakes_via_decay():
    """
    P0 #2 Fix:
    Without decay, 2 early mistakes permanently depress the posterior.
    With exponential decay (lambda=0.92), old mistakes discount away, allowing recovery.
    """
    # Case A: Student makes 2 early mistakes, then 5 consecutive successes
    alpha, beta = 2.0, 2.0
    # 2 failures
    alpha, beta, _ = update_beta_binomial(alpha, beta, success=False, decay_lambda=0.92)
    alpha, beta, p_fail2 = update_beta_binomial(alpha, beta, success=False, decay_lambda=0.92)
    assert p_fail2 < 0.40

    # 5 consecutive successes
    for _ in range(5):
        alpha, beta, p_recovered = update_beta_binomial(alpha, beta, success=True, decay_lambda=0.92)

    # Student must recover above Level 3 threshold (>= 0.65)
    assert p_recovered >= 0.65, f"Expected recovery >= 0.65, got {p_recovered}"


def test_task_difficulty_evidence_weighting():
    """
    P0 #3 Fix:
    Asymmetric Evidence Weighting:
    - Succeeding on Tier 3 (Hard) gives more positive evidence (+1.30 alpha) than Tier 1 (+0.85 alpha).
    - Failing on Tier 1 (Easy) gives more diagnostic penalty (+1.30 beta) than Tier 3 (+0.85 beta).
    """
    from learner.probability import DIFFICULTY_SUCCESS_WEIGHTS, DIFFICULTY_FAILURE_WEIGHTS

    alpha0, beta0 = 2.0, 2.0

    # Tier 1 (Easy) success vs Tier 3 (Hard) success
    a_easy_s, _, p_easy_s = update_beta_binomial(alpha0, beta0, success=True, task_difficulty=1)
    a_hard_s, _, p_hard_s = update_beta_binomial(alpha0, beta0, success=True, task_difficulty=3)

    assert a_hard_s > a_easy_s
    assert p_hard_s > p_easy_s
    assert round(a_hard_s - alpha0, 2) == DIFFICULTY_SUCCESS_WEIGHTS[3]  # 1.30
    assert round(a_easy_s - alpha0, 2) == DIFFICULTY_SUCCESS_WEIGHTS[1]  # 0.85

    # Tier 1 (Easy) failure vs Tier 3 (Hard) failure
    _, b_easy_f, p_easy_f = update_beta_binomial(alpha0, beta0, success=False, task_difficulty=1)
    _, b_hard_f, p_hard_f = update_beta_binomial(alpha0, beta0, success=False, task_difficulty=3)

    assert b_easy_f > b_hard_f
    assert p_easy_f < p_hard_f
    assert round(b_easy_f - beta0, 2) == DIFFICULTY_FAILURE_WEIGHTS[1]  # 1.30
    assert round(b_hard_f - beta0, 2) == DIFFICULTY_FAILURE_WEIGHTS[3]  # 0.85


def test_isolated_failure_never_demotes(test_db):
    """
    P0 #4 Fix: Anti-Flapping Invariant:
    A single isolated mistake does NOT demote the student.
    Demotion strictly requires at least 2 consecutive failures.
    """
    controller = AutonomyController(test_db, fading_enabled=True)
    cursor = test_db.cursor()
    cursor.execute("SELECT id FROM skills WHERE skill_code = 'S1'")
    skill_id = cursor.fetchone()["id"]

    # Initialize student at Level 2
    controller.manual_override_level(user_id=1, skill_id=skill_id, selected_level=2, reason="Baseline setup")
    state = controller.get_skill_state(1, skill_id)
    assert state["current_level"] == 2

    # Single failure
    res_fail1 = controller.record_attempt(
        user_id=1,
        skill_id=skill_id,
        actual_outcome=0,
        autonomy_level=2,
        evidence_type="independent_attempt"
    )

    # Invariant: Must NOT demote on an isolated failure!
    assert res_fail1["next_level"] == 2
    assert res_fail1["level_changed"] is False
    assert "demotion held" in res_fail1["decision_reason"].lower() or "maintained" in res_fail1["decision_reason"].lower()


def test_diagnostic_never_exceeds_level_2(test_db):
    """
    P0 #1 Fix:
    Diagnostic onboarding test strictly caps initial placement at Level 2 (Prompt Me),
    preventing lucky guesses from prematurely vaulting a novice into Level 3 or 4.
    """
    model = LearnerModel(test_db)
    # Perfect score on all diagnostic questions
    perfect_quiz = {f"S{i}": True for i in range(1, 7)}
    model.initialize_skills_with_diagnostic(user_id=1, diagnostic_results=perfect_quiz)

    skills = model.get_all_skills_with_state(user_id=1)
    for s in skills:
        assert s["current_level"] <= 2, f"Skill {s['skill_code']} exceeded Level 2 cap ({s['current_level']})"
        assert s["recommended_level"] <= 2


def test_step_limit_invariant_never_jumps_more_than_one_level():
    """
    P0 #4 Fix:
    Even under extreme evidence bursts, the controller enforces single-step transitions
    (MAX_LEVEL_STEP = 1).
    """
    from learner.progression_rules import enforce_step_limit

    # Large upward jump request (e.g. L0 -> L4) clamped to L1
    assert enforce_step_limit(current_level=0, target_level=4) == 1
    assert enforce_step_limit(current_level=1, target_level=4) == 2
    assert enforce_step_limit(current_level=2, target_level=4) == 3

    # Large downward jump request (e.g. L4 -> L0) clamped to L3
    assert enforce_step_limit(current_level=4, target_level=0) == 3
    assert enforce_step_limit(current_level=3, target_level=0) == 2


def test_assisted_attempt_never_inflates_alpha(test_db):
    """
    P0 #1 Invariant:
    Assisted attempts (Level 0/1 without independent prediction) NEVER inflate alpha.
    """
    controller = AutonomyController(test_db, fading_enabled=True)
    cursor = test_db.cursor()
    cursor.execute("SELECT id FROM skills WHERE skill_code = 'S1'")
    skill_id = cursor.fetchone()["id"]

    state_before = controller.get_skill_state(1, skill_id)
    alpha_before = state_before["alpha"]

    # Student requests full solution / demonstration (solution-assisted)
    controller.record_attempt(
        user_id=1,
        skill_id=skill_id,
        actual_outcome=1,
        autonomy_level=1,
        evidence_type="solution_assisted_attempt"
    )

    state_after = controller.get_skill_state(1, skill_id)
    assert state_after["alpha"] == alpha_before


def test_demotion_requires_both_joint_conditions():
    """
    P0 #2 Test: Demotion is a strict Joint (AND) Condition:
    1. Condition 1 only (recommended_level < current_level, but isolated failure): Demotion WITHHELD.
    2. Condition 2 only (2 consecutive failures, but recommended_level >= current_level): Demotion WITHHELD.
    3. Both conditions met (recommended_level < current_level AND 2 consecutive failures): Demotion TRIGGERS!
    """
    from learner.progression_rules import check_demotion_necessity

    # Case 1: P < P_dem (rec=1, curr=2), but only 1 failure (isolated)
    history_isolated = [{"actual_outcome": 0}]
    demote, reason = check_demotion_necessity(current_level=2, recommended_level=1, independent_history=history_isolated)
    assert demote is False
    assert "isolated mistake" in reason.lower() or "held" in reason.lower()

    # Case 2: 2 consecutive failures, but P >= P_dem (rec=2, curr=2 e.g. strong prior cushion)
    history_two_fails = [{"actual_outcome": 0}, {"actual_outcome": 0}]
    demote, reason = check_demotion_necessity(current_level=2, recommended_level=2, independent_history=history_two_fails)
    assert demote is False
    assert "withheld" in reason.lower() or "not lower" in reason.lower()

    # Case 3: BOTH conditions met (rec=1 < curr=2 AND 2 consecutive failures)
    demote, reason = check_demotion_necessity(current_level=2, recommended_level=1, independent_history=history_two_fails)
    assert demote is True
    assert "demotion triggered" in reason.lower()


def test_syntax_hole_skeleton_handling():
    """
    P0 #4 Test:
    Placeholders like `df['Age'].___()` or `df.dropna(subset=[...])` raise SyntaxError in ast.parse().
    The validator pre-screens placeholders so they are correctly recognized as valid scaffolding templates!
    """
    from ai.response_validator import is_skeleton_or_template, detect_code_leak

    skeleton_syntax_hole = "```python\ndf['Age'] = df['Age'].fillna(df['Age'].___())\n```"
    assert is_skeleton_or_template("df['Age'] = df['Age'].fillna(df['Age'].___())") is True

    # At Level 2, this is recognized as compliant scaffolding, NOT a leak!
    leak_res = detect_code_leak(skeleton_syntax_hole, autonomy_level=2)
    assert leak_res["is_compliant"] is True
    assert leak_res["leak_detected"] is False


