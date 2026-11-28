"""
Unit Tests for Student Confidence, Brier Score, and Metacognitive Calibration.
Tests:
- Brier error calculation: E = (p - y)^2
- Normalized confidence error
- Overconfidence and underconfidence categorization
- Aggregate Brier calibration score
"""

import pytest
from learner.prediction_error import (
    calculate_brier_error,
    calculate_confidence_error,
    calculate_aggregate_brier_score,
    calculate_confidence_calibration
)


def test_brier_error_perfect_predictions():
    # Predicted 1.0, outcome 1 -> error 0.0
    assert calculate_brier_error(1.0, 1) == 0.0
    # Predicted 0.0, outcome 0 -> error 0.0
    assert calculate_brier_error(0.0, 0) == 0.0


def test_brier_error_worst_predictions():
    # Predicted 1.0, outcome 0 -> error 1.0
    assert calculate_brier_error(1.0, 0) == 1.0
    # Predicted 0.0, outcome 1 -> error 1.0
    assert calculate_brier_error(0.0, 1) == 1.0


def test_brier_error_intermediate():
    # Predicted 0.6, outcome 1 -> (0.6 - 1)^2 = 0.16
    assert calculate_brier_error(0.6, 1) == 0.16
    # Predicted 0.8, outcome 0 -> (0.8 - 0)^2 = 0.64
    assert calculate_brier_error(0.8, 0) == 0.64


def test_confidence_error_calculation():
    # Confidence 5 (1.0), outcome 1 -> 0.0
    assert calculate_confidence_error(5, 1) == 0.0
    # Confidence 5 (1.0), outcome 0 -> 1.0 (overconfident)
    assert calculate_confidence_error(5, 0) == 1.0
    # Confidence 1 (0.2), outcome 1 -> -0.8 (underconfident)
    assert calculate_confidence_error(1, 1) == -0.8


def test_aggregate_brier_score():
    attempts = [
        {"predicted_probability": 0.8, "actual_outcome": 1},  # (0.8-1)^2 = 0.04
        {"predicted_probability": 0.6, "actual_outcome": 0},  # (0.6-0)^2 = 0.36
    ]
    # Mean: (0.04 + 0.36) / 2 = 0.20
    assert calculate_aggregate_brier_score(attempts) == 0.20


def test_confidence_calibration_analysis():
    attempts = [
        {"student_confidence": 5, "actual_outcome": 0, "predicted_probability": 0.7}, # Overconfident
        {"student_confidence": 5, "actual_outcome": 0, "predicted_probability": 0.7}, # Overconfident
        {"student_confidence": 1, "actual_outcome": 1, "predicted_probability": 0.4}, # Underconfident
        {"student_confidence": 3, "actual_outcome": 1, "predicted_probability": 0.6}, # Calibrated
    ]
    res = calculate_confidence_calibration(attempts)
    assert res["total_attempts"] == 4
    assert res["overconfidence_count"] == 2
    assert res["underconfidence_count"] == 1
    assert res["overconfidence_rate"] == 50.0
    assert res["underconfidence_rate"] == 25.0
