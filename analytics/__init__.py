"""DataMind Learning Analytics Package."""

from analytics.learning_metrics import (
    calculate_independent_success_rate,
    calculate_skill_improvement,
    calculate_skill_mastery_breakdown
)
from analytics.dependency_metrics import (
    calculate_assistance_dependency_rate,
    calculate_session_assistance_trajectory
)
from analytics.calibration_metrics import (
    compute_calibration_curve_data,
    calculate_aggregate_brier_score,
    calculate_confidence_calibration
)
from analytics.autonomy_metrics import (
    calculate_autonomy_distribution,
    calculate_autonomy_progression_series
)
from analytics.progress_analyzer import ProgressAnalyzer

__all__ = [
    "calculate_independent_success_rate",
    "calculate_skill_improvement",
    "calculate_skill_mastery_breakdown",
    "calculate_assistance_dependency_rate",
    "calculate_session_assistance_trajectory",
    "compute_calibration_curve_data",
    "calculate_aggregate_brier_score",
    "calculate_confidence_calibration",
    "calculate_autonomy_distribution",
    "calculate_autonomy_progression_series",
    "ProgressAnalyzer"
]
