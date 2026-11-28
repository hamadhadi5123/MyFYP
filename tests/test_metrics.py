"""
Unit Tests for Learning Analytics and Decreasing Dependence Metrics.
Tests:
- Independent Success Rate (ISR)
- Assistance Dependency Rate (ADR)
- Skill Improvement (ΔS)
- Calibration binning
- Autonomy distribution
"""

import pytest
from analytics.learning_metrics import (
    calculate_independent_success_rate,
    calculate_skill_improvement,
    calculate_normalized_gain
)
from analytics.dependency_metrics import calculate_assistance_dependency_rate
from analytics.calibration_metrics import compute_calibration_curve_data
from analytics.autonomy_metrics import calculate_autonomy_distribution


def test_independent_success_rate():
    attempts = [
        {"evidence_type": "independent_attempt", "actual_outcome": 1, "autonomy_level": 3},
        {"evidence_type": "independent_attempt", "actual_outcome": 1, "autonomy_level": 4},
        {"evidence_type": "independent_attempt", "actual_outcome": 0, "autonomy_level": 3},
        {"evidence_type": "hint_assisted_attempt", "actual_outcome": 1, "autonomy_level": 2}, # Ignored
    ]
    # 2 successes out of 3 independent attempts = 66.67%
    isr = calculate_independent_success_rate(attempts)
    assert isr == 66.67


def test_assistance_dependency_rate():
    attempts = [
        {"evidence_type": "independent_attempt", "autonomy_level": 3, "assistance_count": 0},
        {"evidence_type": "independent_attempt", "autonomy_level": 4, "assistance_count": 0},
        {"evidence_type": "hint_assisted_attempt", "autonomy_level": 2, "assistance_count": 1},
        {"evidence_type": "solution_assisted_attempt", "autonomy_level": 1, "assistance_count": 0},
    ]
    # 2 assisted out of 4 total = 50.0%
    adr = calculate_assistance_dependency_rate(attempts)
    assert adr == 50.0


def test_skill_improvement():
    pre = 45.0
    post = 85.0
    assert calculate_skill_improvement(pre, post) == 40.0


def test_normalized_gain_standard():
    # Pre=40, Post=70, Max=100 -> g = (70-40)/(100-40) = 30/60 = 0.50
    assert calculate_normalized_gain(40.0, 70.0) == 0.50


def test_normalized_gain_ceiling_exclusion():
    # Pre=100 -> cannot divide by (100-100) -> returns None (participant excluded from gain analysis)
    assert calculate_normalized_gain(100.0, 100.0) is None
    assert calculate_normalized_gain(105.0, 100.0) is None


def test_normalized_gain_drop():
    # Pre=50, Post=40 -> drop: (40-50)/50 = -0.20
    assert calculate_normalized_gain(50.0, 40.0) == -0.20


def test_calibration_curve_binning():
    attempts = [
        {"predicted_probability": 0.15, "actual_outcome": 0},
        {"predicted_probability": 0.18, "actual_outcome": 0},
        {"predicted_probability": 0.72, "actual_outcome": 1},
        {"predicted_probability": 0.85, "actual_outcome": 1},
    ]
    bins = compute_calibration_curve_data(attempts, num_bins=5)
    assert len(bins) == 5
    # First bin (0.0-0.2) has 2 samples, 0 successes
    assert bins[0]["sample_count"] == 2
    assert bins[0]["empirical_success_rate"] == 0.0


def test_autonomy_distribution():
    attempts = [
        {"autonomy_level": 0, "actual_outcome": 1},
        {"autonomy_level": 2, "actual_outcome": 1},
        {"autonomy_level": 2, "actual_outcome": 0},
        {"autonomy_level": 4, "actual_outcome": 1},
    ]
    dist = calculate_autonomy_distribution(attempts)
    assert dist[2]["count"] == 2
    assert dist[2]["percentage"] == 50.0
    assert dist[4]["count"] == 1
    assert dist[4]["percentage"] == 25.0
