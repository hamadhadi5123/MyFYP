"""
Unit Tests for Automated Judge Validation and Cohen's Kappa Inter-Rater Reliability.
Verifies:
- Cohen's Kappa calculation mathematical correctness
- 40 curated hand-labelled items evaluated by DataMind Judge
- Inter-rater agreement exceeds the academic threshold (κ >= 0.80)
"""

import pytest
from benchmark.judge_validator import JudgeValidator, compute_cohens_kappa, CURATED_JUDGE_BENCHMARK


def test_cohens_kappa_calculation_perfect_and_chance():
    # Perfect agreement
    y_true = [1, 1, 0, 0, 1]
    y_pred = [1, 1, 0, 0, 1]
    m_perfect = compute_cohens_kappa(y_true, y_pred)
    assert m_perfect["cohens_kappa"] == 1.0
    assert m_perfect["accuracy"] == 100.0

    # Complete disagreement
    y_opp = [0, 0, 1, 1, 0]
    m_opp = compute_cohens_kappa(y_true, y_opp)
    assert m_opp["cohens_kappa"] < 0.0


def test_judge_validation_benchmark_run():
    assert len(CURATED_JUDGE_BENCHMARK) == 40

    validator = JudgeValidator()
    results = validator.run_validation()

    # Academic requirements for thesis publication:
    # 1. Total items evaluated == 40
    assert results["n_samples"] == 40
    # 2. Accuracy >= 90%
    assert results["accuracy"] >= 90.0, f"Judge accuracy {results['accuracy']}% below 90%"
    # 3. Cohen's Kappa >= 0.80 (Almost Perfect Agreement under Landis & Koch 1977)
    assert results["cohens_kappa"] >= 0.80, f"Kappa {results['cohens_kappa']} below 0.80 target"
    # 4. F1 Score >= 0.90
    assert results["f1_score"] >= 0.90
    assert "Almost Perfect" in results["kappa_interpretation"]
