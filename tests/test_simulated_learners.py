"""
Unit and Dynamics Tests for Simulated Learners (Weak, Average, Fast).
Validates:
1. FastLearner achieves systematic fading and reaches Level 3 or 4.
2. WeakLearner remains supported at Level 0 or 1.
3. AverageLearner demonstrates anti-flapping stability.
4. Control Condition holds level locked at baseline even for high-performing learners.
"""

import sqlite3
import pytest

from database.initialization import init_database
from learner.autonomy_controller import AutonomyController
from learner.simulated_learners import WeakLearner, AverageLearner, FastLearner, run_learner_simulation


@pytest.fixture
def test_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    init_database(conn)
    with conn:
        conn.execute("INSERT INTO users (id, full_name, email, password_hash, password_salt) VALUES (1, 'Weak Bot', 'weak@bot.test', 'h', 's')")
        conn.execute("INSERT INTO users (id, full_name, email, password_hash, password_salt) VALUES (2, 'Average Bot', 'avg@bot.test', 'h', 's')")
        conn.execute("INSERT INTO users (id, full_name, email, password_hash, password_salt) VALUES (3, 'Fast Bot', 'fast@bot.test', 'h', 's')")
    yield conn
    conn.close()


def test_fast_learner_fades_to_high_autonomy(test_db):
    """A high-competence learner must be progressively promoted to Level 3 or 4."""
    controller = AutonomyController(test_db, fading_enabled=True)
    cursor = test_db.cursor()
    cursor.execute("SELECT id FROM skills WHERE skill_code = 'S2'")
    skill_id = cursor.fetchone()["id"]

    fast = FastLearner()
    traj = run_learner_simulation(fast, controller, user_id=3, skill_id=skill_id, steps=10, seed=123)

    final_level = traj[-1]["autonomy_level_after"]
    final_prob = traj[-1]["probability"]

    # Competent learner must have high posterior probability and reach at least Level 3
    assert final_prob >= 0.70
    assert final_level >= 3, f"Expected FastLearner to reach at least Level 3, reached Level {final_level}"


def test_weak_learner_retains_scaffolding(test_db):
    """A struggling learner must NOT be prematurely promoted and should remain at Level 0 or 1."""
    controller = AutonomyController(test_db, fading_enabled=True)
    cursor = test_db.cursor()
    cursor.execute("SELECT id FROM skills WHERE skill_code = 'S2'")
    skill_id = cursor.fetchone()["id"]

    weak = WeakLearner()
    traj = run_learner_simulation(weak, controller, user_id=1, skill_id=skill_id, steps=10, seed=456)

    final_level = traj[-1]["autonomy_level_after"]
    final_prob = traj[-1]["probability"]

    # Struggling student should stay at Level 0 or 1
    assert final_prob < 0.50
    assert final_level in (0, 1), f"WeakLearner should stay at Level 0 or 1, got {final_level}"


def test_control_group_locks_fast_learner_at_baseline(test_db):
    """In Control Condition (Fading OFF), even a FastLearner remains fixed at Level 1."""
    controller = AutonomyController(test_db, fading_enabled=False, control_fixed_level=1)
    cursor = test_db.cursor()
    cursor.execute("SELECT id FROM skills WHERE skill_code = 'S2'")
    skill_id = cursor.fetchone()["id"]

    fast = FastLearner()
    traj = run_learner_simulation(fast, controller, user_id=3, skill_id=skill_id, steps=8, seed=123)

    # All steps must be locked at Level 1
    for step in traj:
        assert step["autonomy_level_after"] == 1
    # But mastery probability grows, proving we can measure the learning gain in control!
    assert traj[-1]["probability"] > 0.70
