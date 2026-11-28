"""
Decreasing Dependence Metrics for DataMind.
Measures reduction in AI reliance over problem-solving sessions:
- Assistance Dependency Rate (ADR)
- Session-wise Assistance Consumption
- Fading Trajectory Index
"""

from typing import List, Dict, Any


def calculate_assistance_dependency_rate(attempts: List[Dict[str, Any]]) -> float:
    """
    Assistance Dependency Rate (ADR):
    ADR = (Assisted Attempts / Total Attempts) * 100
    An attempt is classified as assisted if hints were consumed (assistance_count > 0)
    or the evidence type indicates solution/hint assistance.
    """
    if not attempts:
        return 0.0

    assisted = sum(
        1 for a in attempts
        if a.get("evidence_type") in ("hint_assisted_attempt", "solution_assisted_attempt") or int(a.get("assistance_count", 0)) > 0
    )
    return round((assisted / len(attempts)) * 100.0, 2)


def calculate_session_assistance_trajectory(attempts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Group attempts into chronological progression blocks (e.g. windows of 3 attempts)
    to trace how assistance consumption fades over time.
    """
    if not attempts:
        return []

    trajectory = []
    window_size = 3
    for i in range(0, len(attempts), window_size):
        chunk = attempts[i:i + window_size]
        avg_autonomy = sum(float(a.get("autonomy_level", 2)) for a in chunk) / len(chunk)
        avg_hints = sum(int(a.get("assistance_count", 0)) for a in chunk) / len(chunk)
        indep_count = sum(1 for a in chunk if a.get("evidence_type") == "independent_attempt")

        trajectory.append({
            "block_index": (i // window_size) + 1,
            "attempts_in_block": len(chunk),
            "average_autonomy_level": round(avg_autonomy, 2),
            "average_hints_per_task": round(avg_hints, 2),
            "independent_ratio": round(indep_count / len(chunk), 2)
        })

    return trajectory
