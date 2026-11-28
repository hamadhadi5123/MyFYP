"""
Autonomy Metrics for DataMind.
Tracks longitudinal trajectory across the 5 Autonomy Levels (0 to 4):
- Autonomy Progression across Sessions
- Level Utilization Distribution
- Transition Audit Velocity
"""

from typing import List, Dict, Any


def calculate_autonomy_distribution(attempts: List[Dict[str, Any]]) -> Dict[int, Dict[str, Any]]:
    """
    Compute percentage and count of attempts conducted at each Autonomy Level (0 to 4).
    """
    total = len(attempts)
    dist = {
        lvl: {"level": lvl, "count": 0, "percentage": 0.0, "success_count": 0}
        for lvl in range(5)
    }

    if total == 0:
        return dist

    for a in attempts:
        lvl = int(a.get("autonomy_level", 2))
        if lvl in dist:
            dist[lvl]["count"] += 1
            if int(a.get("actual_outcome", 0)) == 1:
                dist[lvl]["success_count"] += 1

    for lvl in dist:
        dist[lvl]["percentage"] = round((dist[lvl]["count"] / total) * 100.0, 1)

    return dist


def calculate_autonomy_progression_series(attempts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Chronological series of autonomy levels, probabilities, and outcomes for plotting.
    """
    series = []
    for idx, a in enumerate(attempts, 1):
        series.append({
            "attempt_number": idx,
            "created_at": a.get("created_at"),
            "autonomy_level": int(a.get("autonomy_level", 0)),
            "recommended_level": int(a.get("recommended_level", 0)),
            "predicted_probability": float(a.get("predicted_probability", 0.5)),
            "actual_outcome": int(a.get("actual_outcome", 0)),
            "evidence_type": a.get("evidence_type", "independent_attempt")
        })
    return series
