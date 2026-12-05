"""
Unit Tests for Outgrow Level 3 Safe Execution Sandbox (core/sandbox.py).
Tests:
- Code safety AST visitor blocking dangerous calls (__import__, os, eval, open, disk I/O)
- Safe execution of standard Pandas code (imputation, calculation)
- Sandbox namespace isolation (original df unchanged)
- Skill outcome verification (S2 imputation, S4 calculations)
"""

import pytest
import pandas as pd
import numpy as np
from core.sandbox import (
    validate_code_safety,
    execute_student_pandas_code,
    evaluate_student_code_submission,
)


@pytest.fixture
def sample_df():
    return pd.DataFrame({
        "Age": [22.0, 38.0, 26.0, 35.0, np.nan, 54.0, 2.0, 27.0, 14.0, 4.0],
        "Salary": [50000, 80000, 60000, 75000, 90000, 120000, 15000, 65000, 30000, 20000]
    })


def test_sandbox_blocks_malicious_os_and_eval():
    bad_code_1 = "import os\nos.system('dir')"
    is_safe_1, err_1 = validate_code_safety(bad_code_1)
    assert is_safe_1 is False
    assert "Forbidden module" in err_1

    bad_code_2 = "eval('2 + 2')"
    is_safe_2, err_2 = validate_code_safety(bad_code_2)
    assert is_safe_2 is False
    assert "eval()" in err_2

    bad_code_3 = "f = open('secret.txt', 'w')"
    is_safe_3, err_3 = validate_code_safety(bad_code_3)
    assert is_safe_3 is False
    assert "open()" in err_3


def test_sandbox_blocks_disk_io(sample_df):
    bad_io = "df.to_csv('leak.csv')"
    success, val, res_df, msg = execute_student_pandas_code(bad_io, sample_df)
    assert success is False
    assert "Direct disk I/O" in msg


def test_sandbox_executes_safe_pandas_code(sample_df):
    safe_code = "df['Age'] = df['Age'].fillna(df['Age'].median())"
    success, val, res_df, msg = execute_student_pandas_code(safe_code, sample_df)
    assert success is True
    assert res_df["Age"].isnull().sum() == 0
    # Crucial test: original sample_df must NOT have been modified in-place
    assert sample_df["Age"].isnull().sum() == 1


def test_evaluate_student_code_s2_imputation(sample_df):
    # Perfect imputation via canonical column assignment
    good_code = "df['Age'] = df['Age'].fillna(df['Age'].median())"
    is_valid, score, feedback, res_df = evaluate_student_code_submission(
        good_code, sample_df, skill_code="S2", target_col="Age"
    )
    assert is_valid is True
    assert score == 1.0
    assert "Code Verified Successfully" in feedback

    # Incomplete code (does not assign back)
    flawed_code = "df['Age'].fillna(df['Age'].median())"  # without assignment
    is_valid_f, score_f, feedback_f, _ = evaluate_student_code_submission(
        flawed_code, sample_df, skill_code="S2", target_col="Age"
    )
    assert is_valid_f is False
    assert score_f == 0.0
    assert "remain" in feedback_f.lower()


def test_evaluate_student_code_scalar_calculation(sample_df):
    calc_code = "result = df['Salary'].mean()"
    expected_mean = sample_df["Salary"].mean()
    is_valid, score, feedback, _ = evaluate_student_code_submission(
        calc_code, sample_df, skill_code="S4", expected_answer=expected_mean
    )
    assert is_valid is True
    assert score == 1.0
    assert "Output Verified" in feedback


def test_sandbox_allows_print_and_preserves_result(sample_df):
    from core.sandbox import execute_student_pandas_code_with_output

    code = (
        "df['Age'] = df['Age'].fillna(df['Age'].median())\n"
        "result = float(df['Age'].median())\n"
        "print('Median Age:', result)\n"
    )
    ok, last_val, res_df, msg, out = execute_student_pandas_code_with_output(code, sample_df)
    assert ok is True
    assert res_df["Age"].isnull().sum() == 0
    assert last_val == pytest.approx(26.0)
    assert "Median Age: 26.0" in out
