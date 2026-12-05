"""
Unit tests for UserCodeRunner, AST Sandbox, and Progression Calibration (Phase 3).
"""

import pytest
import pandas as pd
import numpy as np
from ai.user_code_runner import UserCodeRunner, CodeRunResult
from learner.progression_rules import check_promotion_eligibility, check_demotion_necessity
from ai.llm_client import KeyringVault


def test_user_code_runner_safe_execution():
    df = pd.DataFrame({"A": [10.0, np.nan, 30.0, 40.0]})
    code = "med = df['A'].median()\ndf['A'] = df['A'].fillna(med)\nresult = round(float(med), 2)"

    res = UserCodeRunner.evaluate_code(
        code_str=code,
        df=df,
        expected_scalar=30.0,
        target_column="A"
    )

    assert res.success is True
    assert res.is_correct is True
    assert res.return_value == 30.0
    assert res.resulting_df["A"].isna().sum() == 0


def test_user_code_runner_supports_print_without_name_error():
    df = pd.DataFrame({"A": [10.0, np.nan, 30.0, 40.0]})
    code = (
        "med = df['A'].median()\n"
        "df['A'] = df['A'].fillna(med)\n"
        "result = round(float(med), 2)\n"
        "print('Imputed:', result)\n"
    )
    res = UserCodeRunner.evaluate_code(
        code_str=code,
        df=df,
        expected_scalar=30.0,
        target_column="A",
    )
    assert res.success is True
    assert res.is_correct is True
    assert res.return_value == 30.0
    assert "Imputed: 30.0" in res.stdout
    assert res.resulting_df["A"].isna().sum() == 0


def test_user_code_runner_blocks_os_and_subprocess():
    df = pd.DataFrame({"X": [1, 2, 3]})
    dangerous_code_1 = "import os\nos.system('echo hacked')"
    res1 = UserCodeRunner.evaluate_code(code_str=dangerous_code_1, df=df)
    assert res1.success is False
    assert "Forbidden module" in res1.error or "Security Sandbox Violation" in res1.error

    dangerous_code_2 = "import subprocess\nsubprocess.Popen(['calc.exe'])"
    res2 = UserCodeRunner.evaluate_code(code_str=dangerous_code_2, df=df)
    assert res2.success is False
    assert "Forbidden module" in res2.error or "Security Sandbox Violation" in res2.error


def test_user_code_runner_blocks_file_io():
    df = pd.DataFrame({"X": [1, 2, 3]})
    code = "with open('secret.txt', 'w') as f:\n    f.write('bad')"
    res = UserCodeRunner.evaluate_code(code_str=code, df=df)
    assert res.success is False
    assert "Security Sandbox Violation" in res.error or "prohibited" in res.error


def test_user_code_runner_syntax_error():
    df = pd.DataFrame({"X": [1, 2, 3]})
    code = "df['X'] = df['X'].fillna("  # Incomplete syntax
    res = UserCodeRunner.evaluate_code(code_str=code, df=df)
    assert res.success is False
    assert "Syntax Error" in res.error


def test_metacognitive_overconfidence_guard():
    # Student with 2 successes but one recent overconfident failure (confidence=5, outcome=0)
    history = [
        {"actual_outcome": 0, "student_confidence": 5},
        {"actual_outcome": 1, "student_confidence": 3},
        {"actual_outcome": 1, "student_confidence": 4},
    ]
    eligible, reason = check_promotion_eligibility(
        current_level=1,
        recommended_level=2,
        independent_history=history
    )
    # Overconfident failure within last 3 attempts requires full 3 consecutive verified successes to recover
    assert eligible is False
    assert "Metacognitive miscalibration" in reason

    # Recovery: 3 consecutive verified successes
    recovered_history = [
        {"actual_outcome": 0, "student_confidence": 5},
        {"actual_outcome": 1, "student_confidence": 3},
        {"actual_outcome": 1, "student_confidence": 4},
        {"actual_outcome": 1, "student_confidence": 4},
    ]
    eligible2, reason2 = check_promotion_eligibility(
        current_level=1,
        recommended_level=2,
        independent_history=recovered_history
    )
    assert eligible2 is True


def test_keyring_vault_roundtrip():
    # Test setting and reading a test key
    test_key = "gsk_testkey1234567890abcdef"
    saved = KeyringVault.set_api_key(test_key, provider="test_provider")
    if saved:
        read_key = KeyringVault.get_api_key("test_provider")
        assert read_key == test_key
        KeyringVault.delete_api_key("test_provider")
