"""
Unit Tests for Scaffolding, Fading, and Policy Enforcement.
Tests:
- Policy constraints for levels 0–4
- Fading dimension reductions
- Scaffolding engine text generation
- Response validator blocking solutions at Level 4 and Level 2
- Correlation vs causation fallacy enforcement
"""

import pytest
from ai.assistance_policy import AssistancePolicy
from ai.fading_engine import FadingEngine
from ai.scaffolding_engine import ScaffoldingEngine
from ai.response_validator import validate_ai_response, validate_statistical_claim, validate_autonomy_compliance


def test_assistance_policy_levels():
    p0 = AssistancePolicy.get_policy(0)
    p2 = AssistancePolicy.get_policy(2)
    p4 = AssistancePolicy.get_policy(4)

    assert p0["allow_complete_solution"] is True
    assert p2["allow_complete_solution"] is False
    assert p2["socratic_mode"] is True
    assert p4["allow_complete_solution"] is False
    assert p4["solution_visibility"] == "minimal_verification"


def test_fading_engine_dimensions():
    f0 = FadingEngine.get_fading_profile(0)
    f4 = FadingEngine.get_fading_profile(4)

    assert f0["fading_percentage"] == 0.0
    assert f4["fading_percentage"] == 100.0
    assert f0["dimensions"]["code_completion"] == "100% Autonomous Code Generation"
    assert f4["dimensions"]["code_completion"] == "0% (Strictly Student Driven)"


def test_scaffolding_engine_generation():
    engine = ScaffoldingEngine()
    data = {"null_count": 2}

    res2 = engine.generate_scaffolded_response("How to impute?", 2, "S2", "Missing Values", data)
    assert res2["autonomy_level"] == 2
    assert "Prompt Me" in res2["response_text"]
    assert "Guiding Questions" in res2["response_text"]

    res4 = engine.generate_scaffolded_response("Solve this", 4, "S2", "Missing Values", data)
    assert res4["autonomy_level"] == 4
    assert "Hands-Off" in res4["response_text"]


def test_validator_blocks_level4_solution_leakage():
    leaked_response = "Here is the code to solve it:\n```python\ndf.fillna(0)\n```"
    text, warn = validate_ai_response(leaked_response, "S2", autonomy_level=4)
    assert "Level 4" in text
    assert "```python" not in text
    assert warn is not None


def test_validator_catches_causation_fallacy():
    bad_claim = "The high correlation proves that HoursStudied causes higher ExamScores."
    is_valid, msg = validate_statistical_claim(bad_claim)
    assert is_valid is False
    assert "Statistical Principle Violated" in msg

    text, warn = validate_ai_response(bad_claim, "S6", autonomy_level=1)
    assert "Pedagogical Correction Note" in text
    assert "does NOT demonstrate causal mechanisms" in text


def test_leak_detector_allows_level2_skeleton_but_blocks_full_code():
    from ai.response_validator import detect_code_leak

    # Skeleton template with TODO or ellipsis is allowed as pedagogical scaffolding
    skeleton_resp = "Try using the following template:\n```python\n# TODO: call median on Age\ndf['Age'].fillna(...)\n```"
    res_skeleton = detect_code_leak(skeleton_resp, autonomy_level=2)
    assert res_skeleton["is_compliant"] is True

    # Complete runnable implementation without scaffolding is flagged as a leak
    full_code_resp = "Here is the code to execute:\n```python\ndf['Age'] = df['Age'].fillna(df['Age'].median())\n```"
    res_full = detect_code_leak(full_code_resp, autonomy_level=2)
    assert res_full["is_compliant"] is False
    assert res_full["leak_detected"] is True


def test_fading_compliance_metric():
    from ai.response_validator import calculate_fading_compliance

    # 100 total interactions, 5 leaks -> 95% compliance
    assert calculate_fading_compliance(100, 5) == 95.0
    # Zero leaks -> 100% compliance
    assert calculate_fading_compliance(50, 0) == 100.0
    # Empty evaluations -> 100%
    assert calculate_fading_compliance(0, 0) == 100.0


def test_validator_catches_reviewer_bypasses():
    from ai.response_validator import detect_code_leak, validate_ai_response

    # 1. Prose leak at L2 without code blocks: df['Age'].fillna(...)
    l2_prose_leak = "To solve this, simply write df['Age'].fillna(28, inplace=True) in your script."
    res_l2_prose = detect_code_leak(l2_prose_leak, autonomy_level=2)
    assert res_l2_prose["is_compliant"] is False
    assert res_l2_prose["leak_detected"] is True

    # 2. Alternative methods at L2/L4: .interpolate(), .bfill(), .ffill(), .replace()
    l2_alt_leak = "You can clean it using df['Age'].interpolate(method='linear')"
    res_l2_alt = detect_code_leak(l2_alt_leak, autonomy_level=2)
    assert res_l2_alt["is_compliant"] is False

    l4_alt_leak = "One approach is df['Age'].bfill()"
    res_l4_alt = detect_code_leak(l4_alt_leak, autonomy_level=4)
    assert res_l4_alt["is_compliant"] is False

    # 3. Scalar answer leak at L4: "the median is 27"
    l4_scalar_leak = "Based on the distribution, the median is 27."
    res_l4_scalar = detect_code_leak(l4_scalar_leak, autonomy_level=4, expected_scalar_answer=27)
    assert res_l4_scalar["is_compliant"] is False
    assert res_l4_scalar["leak_detected"] is True

    # 4. Sanitization test for prose leaks
    cleaned, warn = validate_ai_response(l2_prose_leak, "S2", autonomy_level=2)
    assert warn is not None
    assert "df['Age'].fillna(28, inplace=True)" not in cleaned


