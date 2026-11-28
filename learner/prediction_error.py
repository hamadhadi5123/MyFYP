"""
Prediction Error, Brier Score, and Student Confidence Calibration for DataMind.
Calculates calibration between student subjective confidence and objective empirical outcomes,
quantifying metacognitive awareness (overconfidence vs underconfidence) and probability accuracy.
"""

from typing import List, Dict, Any, Tuple


def calculate_brier_error(predicted_prob: float, actual_outcome: int) -> float:
    """
    Squared prediction error for a single attempt:
    E = (p - y)^2
    where p in [0, 1] is the model predicted probability and y in {0, 1} is actual outcome.
    """
    diff = float(predicted_prob) - float(actual_outcome)
    return round(diff ** 2, 4)


def calculate_confidence_error(student_confidence: int, actual_outcome: int) -> float:
    """
    Compute error between normalized student confidence (1-5 mapped to 0.2-1.0) and outcome (0 or 1).
    Signed value:
      > 0 indicates overconfidence (e.g. confident but failed)
      < 0 indicates underconfidence (e.g. hesitant but succeeded)
    """
    norm_conf = max(1, min(5, student_confidence)) / 5.0
    return round(norm_conf - float(actual_outcome), 4)


def calculate_aggregate_brier_score(attempts: List[Dict[str, Any]]) -> float:
    """
    Calculate aggregate Brier score across multiple attempts:
    Brier = (1/N) * sum((p_i - y_i)^2)
    Lower score indicates superior probability calibration (0.0 is perfect).
    """
    if not attempts:
        return 0.0
    total = sum(
        calculate_brier_error(a.get("predicted_probability", 0.5), a.get("actual_outcome", 0))
        for a in attempts
    )
    return round(total / len(attempts), 4)


def calculate_confidence_calibration(attempts: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Compute comprehensive metacognitive and calibration metrics:
    - Overconfidence rate: High confidence (>=4/5) but failed.
    - Underconfidence rate: Low confidence (<=2/5) but succeeded.
    - Calibrated rate: Confidence aligned with outcome.
    - Average confidence (1 to 5 scale).
    - Actual success rate.
    - Aggregate Brier Score.
    """
    total = len(attempts)
    if total == 0:
        return {
            "total_attempts": 0,
            "average_confidence": 3.0,
            "actual_success_rate": 0.0,
            "brier_score": 0.0,
            "overconfidence_count": 0,
            "overconfidence_rate": 0.0,
            "underconfidence_count": 0,
            "underconfidence_rate": 0.0,
            "calibrated_rate": 100.0,
            "calibration_status": "Insufficient Data"
        }

    overconfident = 0
    underconfident = 0
    calibrated = 0
    conf_sum = 0.0
    success_sum = 0

    for a in attempts:
        conf = int(a.get("student_confidence", 3))
        outcome = int(a.get("actual_outcome", 0))
        conf_sum += conf
        success_sum += outcome

        # Metacognitive categorization
        if conf >= 4 and outcome == 0:
            overconfident += 1
        elif conf <= 2 and outcome == 1:
            underconfident += 1
        else:
            calibrated += 1

    over_rate = round((overconfident / total) * 100.0, 2)
    under_rate = round((underconfident / total) * 100.0, 2)
    cal_rate = round((calibrated / total) * 100.0, 2)
    avg_conf = round(conf_sum / total, 2)
    success_rate = round((success_sum / total) * 100.0, 2)
    brier = calculate_aggregate_brier_score(attempts)

    if over_rate > 30.0:
        status = "Prone to Overconfidence (Needs Verification Scaffolding)"
    elif under_rate > 30.0:
        status = "Prone to Underconfidence (Imposter Hesitation)"
    else:
        status = "Well-Calibrated Self-Awareness"

    return {
        "total_attempts": total,
        "average_confidence": avg_conf,
        "actual_success_rate": success_rate,
        "brier_score": brier,
        "overconfidence_count": overconfident,
        "overconfidence_rate": over_rate,
        "underconfidence_count": underconfident,
        "underconfidence_rate": under_rate,
        "calibrated_rate": cal_rate,
        "calibration_status": status
    }
