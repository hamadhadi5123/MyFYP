"""
Unit tests for ExplanationBandit and ProbeGenerator (Phase 4).
"""

import pytest
import sqlite3
import pandas as pd
import numpy as np
from database.connection import get_db_connection
from learner.explanation_bandit import ExplanationBandit, MODALITIES, BAYESIAN_DECAY_GAMMA
from learner.probe_generator import ProbeGenerator
from ai.user_code_runner import UserCodeRunner


@pytest.fixture
def test_db():
    conn = get_db_connection(":memory:")
    # Initialize basic tables
    conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, study_arm TEXT);")
    conn.execute("INSERT INTO users (id, email, study_arm) VALUES (1, 'student@test.com', 'treatment');")
    yield conn
    conn.close()


def test_bandit_initial_state(test_db):
    state = ExplanationBandit.get_state(user_id=1, skill_code="S1", conn=test_db)
    assert len(state) == len(MODALITIES)
    for m in MODALITIES:
        assert state[m] == (1.0, 1.0)


def test_bandit_update_with_decay(test_db):
    # Success on procedural modality
    new_a, new_b = ExplanationBandit.update_reward(
        user_id=1,
        skill_code="S1",
        modality="procedural",
        success=True,
        conn=test_db
    )
    assert new_a == 2.0
    assert new_b == 1.0

    # Second success with decay: 1 + 0.90*(2-1) + 1 = 2.90
    new_a2, new_b2 = ExplanationBandit.update_reward(
        user_id=1,
        skill_code="S1",
        modality="procedural",
        success=True,
        conn=test_db
    )
    assert round(new_a2, 2) == 2.90
    assert round(new_b2, 2) == 1.00

    # Failure with decay:
    # a: 1 + 0.90*(2.90-1) + 0 = 1 + 1.71 = 2.71
    # b: 1 + 0.90*(1.0-1) + 1 = 2.00
    new_a3, new_b3 = ExplanationBandit.update_reward(
        user_id=1,
        skill_code="S1",
        modality="procedural",
        success=False,
        conn=test_db
    )
    assert round(new_a3, 2) == 2.71
    assert round(new_b3, 2) == 2.00


def test_bandit_select_modality(test_db):
    np.random.seed(42)
    # Prime one modality with positive feedback
    for _ in range(8):
        ExplanationBandit.update_reward(1, "S1", "analogical", success=True, conn=test_db)

    dist = ExplanationBandit.get_modality_distribution(1, "S1", conn=test_db)
    assert dist["analogical"]["expected_probability"] > 0.75

    # In Thompson draws, analogical should dominate
    selections = [ExplanationBandit.select_modality(1, "S1", conn=test_db)[0] for _ in range(25)]
    assert selections.count("analogical") >= 12


def test_probe_generator_s1_through_s6():
    for skill in ["S1", "S2", "S3", "S4", "S5", "S6"]:
        probe = ProbeGenerator.generate_probe(skill)
        assert probe["skill_code"] == skill
        assert isinstance(probe["df"], pd.DataFrame)
        assert len(probe["df"]) > 0
        assert "instruction" in probe
        assert "reference_solution" in probe

        # Execute reference solution in sandbox to verify mathematical correctness
        ref_code = probe["reference_solution"]
        run_res = UserCodeRunner.evaluate_code(
            code_str=ref_code,
            df=probe["df"],
            expected_scalar=probe.get("expected_scalar"),
            target_column=probe.get("target_column"),
        )
        assert run_res.success is True, f"Reference solution for {skill} failed: {run_res.error}"
        assert run_res.is_correct is True, f"Reference solution for {skill} did not match expected ground truth!"
