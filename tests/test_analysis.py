"""
Tests for Data Engine calculations (Profiling, Statistics, Cleaning).
Ensures verified numerical outputs and strict adherence to non-causation.
"""

import pandas as pd
import numpy as np
import pytest

from data_engine.data_profiler import profile_dataset
from data_engine.statistics import calculate_descriptive_stats, calculate_correlation_matrix
from ai.executor import is_code_safe, execute_verified_analysis
from core.task_manager import evaluate_missing_value_task


@pytest.fixture
def sample_df():
    return pd.DataFrame({
        "Name": ["Ali", "Ahmed", "Sara", "Usman", "Ayesha"],
        "Age": [20.0, 21.0, np.nan, 22.0, 20.0],
        "Marks": [85.0, 90.0, 78.0, 88.0, np.nan]
    })


def test_profiler_missing_values(sample_df):
    profile = profile_dataset(sample_df)
    assert profile["rows"] == 5
    assert profile["columns"] == 3
    assert profile["total_missing"] == 2
    assert profile["missing_counts"]["Age"] == 1
    assert profile["missing_counts"]["Marks"] == 1
    assert profile["duplicates"] == 0


def test_descriptive_stats(sample_df):
    stats = calculate_descriptive_stats(sample_df)
    assert "Age" in stats["numeric_stats"]
    assert "Marks" in stats["numeric_stats"]
    # Mean of Age: (20 + 21 + 22 + 20) / 4 = 20.75
    assert stats["numeric_stats"]["Age"]["mean"] == 20.75
    # Median of Age: 20.5
    assert stats["numeric_stats"]["Age"]["median"] == 20.5


def test_correlation_matrix(sample_df):
    corr = calculate_correlation_matrix(sample_df)
    assert corr["has_correlation"] is True
    assert "disclaimer" in corr
    assert "not prove causation" in corr["disclaimer"].lower()


def test_s5_distribution_inspection(sample_df):
    from ai.executor import execute_verified_analysis
    res = execute_verified_analysis(sample_df, "S5")
    assert res["skill"] == "S5"
    assert "distributions" in res
    assert "Age" in res["distributions"]
    assert "Marks" in res["distributions"]
    assert res["distributions"]["Age"]["min"] == 20.0
    assert "skewness" in res["distributions"]["Age"]


def test_code_safety_check():
    assert is_code_safe("df['Age'].fillna(20)") is True
    assert is_code_safe("import os; os.system('calc')") is False
    assert is_code_safe("subprocess.call('rm')") is False


def test_missing_value_task_evaluation(sample_df):
    # Correct columns and strategy
    ok, score, msg = evaluate_missing_value_task(["Age", "Marks"], "Mean Imputation", sample_df)
    assert ok is True
    assert score == 1.0

    # Wrong columns
    ok, score, msg = evaluate_missing_value_task(["Name"], "Mean Imputation", sample_df)
    assert ok is False
    assert score == 0.0
