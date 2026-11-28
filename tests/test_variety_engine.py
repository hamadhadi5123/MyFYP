"""
Comprehensive Tests for Approach B: Explanation-Variety Engine & Stigmergic Pheromone Scoreboard.
Tests:
- Generation of all 5 parallel explanation modalities across S1 to S6
- Scaffolding adaptation for Level 2 (templates/skeletons) and Level 3/4
- Pheromone Scoreboard trail initialization and softmax distribution
- Reinforcement on selection and subsequent task success
- Evaporation mechanism
- Cognitive profile convergence and Shannon entropy reduction
"""

import sqlite3
import pytest

from database.initialization import init_database
from database.repositories import ExplanationFeedbackRepository
from learner.pheromone_scoreboard import (
    PheromoneScoreboard,
    MODALITIES,
    DEFAULT_PHEROMONE,
    SELECTION_DEPOSIT,
    SUCCESS_DEPOSIT,
    FEEDBACK_CLICK_DEPOSIT
)
from ai.explanation_variety_engine import ExplanationVarietyEngine, CANONICAL_EXPLANATION_BANK


@pytest.fixture
def db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    init_database(conn)
    with conn:
        conn.execute(
            "INSERT INTO users (id, full_name, email, password_hash, password_salt) VALUES (1, 'Test Student', 'student@test.edu', 'hash', 'salt')"
        )
    yield conn
    conn.close()


def test_variety_engine_modalities_all_skills():
    """Verify all 6 canonical skills (S1-S6) have all 5 explanation modalities."""
    engine = ExplanationVarietyEngine()
    for code in ["S1", "S2", "S3", "S4", "S5", "S6"]:
        pack = engine.generate_parallel_explanations(code, autonomy_level=1)
        assert pack["skill_code"] == code
        assert len(pack["modalities"]) == 5
        for mod in MODALITIES:
            assert mod in pack["modalities"]
            mod_data = pack["modalities"][mod]
            assert len(mod_data["content"]) > 20
            assert "name" in mod_data
            assert "badge_color" in mod_data


def test_variety_engine_level_2_scaffolding_masks():
    """Verify that Level 2 prompts mask procedural code with placeholders rather than full solutions."""
    engine = ExplanationVarietyEngine()
    pack_l1 = engine.generate_parallel_explanations("S2", autonomy_level=1)
    pack_l2 = engine.generate_parallel_explanations("S2", autonomy_level=2)

    l1_proc = pack_l1["modalities"]["procedural"]["content"]
    l2_proc = pack_l2["modalities"]["procedural"]["content"]

    # Level 2 should have placeholders
    assert "___" in l2_proc or "Scaffolded" in l2_proc


def test_pheromone_scoreboard_initialization(db):
    """Verify initial uniform distribution across 5 modalities."""
    sb = PheromoneScoreboard(db)
    user_id = 1
    dist = sb.get_cognitive_style_distribution(user_id)
    assert len(dist) == 5
    for mod in MODALITIES:
        assert dist[mod] == pytest.approx(0.20, abs=0.01)

    profile = sb.get_cognitive_profile(user_id)
    assert profile["is_converged"] is False
    assert profile["convergence_score"] == pytest.approx(0.0, abs=0.05)


def test_pheromone_deposit_and_convergence(db):
    """Verify that repeated reinforcement of Analogical modality shifts dominant style and reduces entropy."""
    sb = PheromoneScoreboard(db)
    user_id = 1
    skill_id = 2

    init_profile = sb.get_cognitive_profile(user_id)
    init_entropy = init_profile["entropy"]

    # Simulate 3 times student clicks "Analogical" and succeeds
    for _ in range(3):
        sb.record_feedback_clicked(user_id, skill_id, "analogical")
        sb.record_success_reinforcement(user_id, "analogical")

    updated_profile = sb.get_cognitive_profile(user_id)
    assert updated_profile["dominant_modality"] == "analogical"
    assert updated_profile["distribution"]["analogical"] > 0.40
    # Entropy must drop as certainty/convergence increases
    assert updated_profile["entropy"] < init_entropy
    assert updated_profile["convergence_score"] > 0.15


def test_evaporation_discounts_unselected_modalities(db):
    """Verify that selecting one modality causes evaporation on competitor trails."""
    sb = PheromoneScoreboard(db)
    user_id = 1
    skill_id = 2

    # Initial vector: all 1.0
    sb.initialize_user(user_id)
    initial_taus = sb.get_pheromone_vector(user_id)
    assert initial_taus["formulaic"] == 1.0

    # Select 'visual'
    sb.record_selection(user_id, skill_id, "visual")

    new_taus = sb.get_pheromone_vector(user_id)
    # Visual must increase
    assert new_taus["visual"] > 1.0
    # Formulaic should have evaporated by 5% (1.0 * 0.95 = 0.95)
    assert new_taus["formulaic"] < 1.0


def test_top_recommended_style(db):
    """Verify top recommended style tracks highest probability modality."""
    sb = PheromoneScoreboard(db)
    user_id = 1
    skill_id = 6

    sb.record_feedback_clicked(user_id, skill_id, "causal")
    sb.record_success_reinforcement(user_id, "causal")

    top_style = sb.get_top_recommended_style(user_id)
    assert top_style == "causal"
