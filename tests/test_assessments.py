"""
Unit Tests for Outgrow Assessment Protocols & Rubrics (ui/pages/assessments.py).
Tests:
- Question Bank completeness across all 6 Core Skills (S1–S6).
- Form A, Form B, and 2-week Delayed Retention Form C isomorphic balance.
- Full 18-Question Comprehensive Diagnostic generation.
- Conceptual 'Why' probe 0–2 rubric evaluations (Criterion 4: Causal Explainability).
"""

import pytest
from ui.pages.assessments import (
    QUESTION_BANK,
    get_questions_for_phase,
    evaluate_causal_why_probe
)


def test_question_bank_completeness():
    skills = ["S1", "S2", "S3", "S4", "S5", "S6"]
    for sk in skills:
        assert sk in QUESTION_BANK, f"Skill {sk} missing from question bank."
        items = QUESTION_BANK[sk]
        assert len(items) == 3, f"Skill {sk} must have exactly 3 isomorphic questions."
        for item in items:
            assert len(item["options"]) == 4, f"Item {item['id']} must have 4 options."
            assert 0 <= item["correct_index"] < 4, f"Invalid correct_index in {item['id']}"
            assert len(item["rationale"]) > 10, f"Rationale too short in {item['id']}"


def test_phase_question_selection():
    pre_q = get_questions_for_phase("Pre-Test (Baseline Diagnostic - Form A)")
    assert len(pre_q) == 6
    assert [q["skill_code"] for q in pre_q] == ["S1", "S2", "S3", "S4", "S5", "S6"]
    assert all(q["id"].endswith("_1") for q in pre_q)

    post_q = get_questions_for_phase("Post-Test (Immediate Post-Intervention - Form B)")
    assert len(post_q) == 6
    assert all(q["id"].endswith("_2") for q in post_q)

    ret_q = get_questions_for_phase("Delayed Retention Test (2-Weeks Post-Intervention - Form C)")
    assert len(ret_q) == 6
    assert all(q["id"].endswith("_3") for q in ret_q)

    full_q = get_questions_for_phase("Full 18-Question Comprehensive Diagnostic (All S1–S6 Items)")
    assert len(full_q) == 18


def test_rubric_scoring_correlation_causation_probe():
    # Misconception / claiming causation -> 0
    bad_resp = "A high correlation of 0.85 definitely proves that X causes Y to increase."
    score_0, feed_0 = evaluate_causal_why_probe(bad_resp, "correlation_causation")
    assert score_0 == 0
    assert "Misconception" in feed_0

    # Partial explanation (stated not causation, but no confound/third-variable explanation) -> 1
    partial_resp = "Correlation only shows a linear association between variables, it does not mean causation."
    score_1, feed_1 = evaluate_causal_why_probe(partial_resp, "correlation_causation")
    assert score_1 == 1

    # Rigorous causal explanation (mentions confounder / third variable like weather/temperature) -> 2
    full_resp = (
        "Correlation measures linear co-variation, but does not prove causation because a lurking confounding "
        "third variable (such as hot summer temperature) might be driving both variables simultaneously."
    )
    score_2, feed_2 = evaluate_causal_why_probe(full_resp, "correlation_causation")
    assert score_2 == 2
    assert "Rigorous Causal Understanding" in feed_2


def test_rubric_scoring_median_robustness_probe():
    # Vague answer -> 0
    vague_resp = "Median is just better."
    score_0, feed_0 = evaluate_causal_why_probe(vague_resp, "median_robustness")
    assert score_0 == 0

    # Partial explanation -> 1
    partial_resp = "The median is in the middle rank, so it does not move as much when outliers exist."
    score_1, feed_1 = evaluate_causal_why_probe(partial_resp, "median_robustness")
    assert score_1 == 1

    # Rigorous mathematical explanation -> 2
    full_resp = (
        "The median depends strictly on the 50th percentile rank order of observations, so extreme values do not shift it. "
        "In contrast, the mean calculates the sum of all magnitudes, allowing an extreme salary to exert massive leverage."
    )
    score_2, feed_2 = evaluate_causal_why_probe(full_resp, "median_robustness")
    assert score_2 == 2
    assert "Rigorous Mathematical Understanding" in feed_2
