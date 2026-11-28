"""
Calibration Metrics for DataMind Learner Model.
Calculates statistical reliability and probability calibration:
- Brier Score (Mean Squared Probability Error)
- Metacognitive Alignment (Overconfidence & Underconfidence Rates)
- Reliability Diagram Bins
"""

from typing import List, Dict, Any
from learner.prediction_error import (
    calculate_brier_error,
    calculate_aggregate_brier_score,
    calculate_confidence_calibration
)


def compute_calibration_curve_data(attempts: List[Dict[str, Any]], num_bins: int = 5) -> List[Dict[str, Any]]:
    """
    Bin predicted probabilities and compute observed empirical success rates
    for creating probability calibration / reliability curves.
    """
    if not attempts:
        return []

    bin_width = 1.0 / num_bins
    bins = []

    for b in range(num_bins):
        low = b * bin_width
        high = (b + 1) * bin_width
        bin_attempts = [
            a for a in attempts
            if (low <= float(a.get("predicted_probability", 0.5)) < high) or (b == num_bins - 1 and float(a.get("predicted_probability", 0.5)) == 1.0)
        ]

        if bin_attempts:
            obs_success = sum(1 for a in bin_attempts if int(a.get("actual_outcome", 0)) == 1) / len(bin_attempts)
            mean_pred = sum(float(a.get("predicted_probability", 0.5)) for a in bin_attempts) / len(bin_attempts)
        else:
            obs_success = None
            mean_pred = (low + high) / 2.0

        bins.append({
            "bin_label": f"{low:.1f}-{high:.1f}",
            "bin_center": round((low + high) / 2.0, 2),
            "predicted_mean": round(mean_pred, 3) if mean_pred is not None else None,
            "empirical_success_rate": round(obs_success, 3) if obs_success is not None else None,
            "sample_count": len(bin_attempts)
        })

    return bins
