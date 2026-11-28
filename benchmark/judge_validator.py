"""
Automated Judge Validation and Inter-Rater Reliability Engine for DataMind.
Validates the DataMind evaluation judge against a curated benchmark of
40 hand-labelled student submissions across S1–S6.
Calculates:
- Observed Agreement (Po)
- Expected Agreement (Pe)
- Cohen's Kappa (κ)
- Precision, Recall, F1-Score
Theoretical Grounding: Artstein & Poesio (2008), Landis & Koch (1977).
"""

from typing import List, Dict, Any, Tuple
import math

from benchmark.evaluator import BenchmarkEvaluator
from ai.response_validator import validate_statistical_claim


# Curated benchmark of 40 hand-labelled student submissions
# Each entry contains: task_id, skill, type, candidate_submission, expected, expert_label (1=Pass, 0=Fail)
CURATED_JUDGE_BENCHMARK: List[Dict[str, Any]] = [
    # --- S1: Dataset Inspection ---
    {"id": "V01", "skill": "S1", "type": "tuple", "submission": (150, 5), "expected": (150, 5), "expert_label": 1},
    {"id": "V02", "skill": "S1", "type": "tuple", "submission": [150, 5], "expected": (150, 5), "expert_label": 1},
    {"id": "V03", "skill": "S1", "type": "tuple", "submission": (148, 5), "expected": (150, 5), "expert_label": 0},
    {"id": "V04", "skill": "S1", "type": "numeric", "submission": 5, "expected": 5, "expert_label": 1},
    {"id": "V05", "skill": "S1", "type": "numeric", "submission": 4, "expected": 5, "expert_label": 0},
    {"id": "V06", "skill": "S1", "type": "keyword", "submission": "float64", "expected": "float64", "expert_label": 1},
    {"id": "V07", "skill": "S1", "type": "keyword", "submission": "object", "expected": "int64", "expert_label": 0},

    # --- S2: Missing Values ---
    {"id": "V08", "skill": "S2", "type": "numeric", "submission": 17, "expected": 17, "expert_label": 1},
    {"id": "V09", "skill": "S2", "type": "numeric", "submission": 17.0, "expected": 17, "expert_label": 1},
    {"id": "V10", "skill": "S2", "type": "numeric", "submission": 0, "expected": 17, "expert_label": 0},
    {"id": "V11", "skill": "S2", "type": "numeric", "submission": 11.33, "expected": 11.33, "expert_label": 1},
    {"id": "V12", "skill": "S2", "type": "numeric", "submission": 11.37, "expected": 11.33, "expert_label": 1},  # within float tolerance
    {"id": "V13", "skill": "S2", "type": "numeric", "submission": 25.0, "expected": 11.33, "expert_label": 0},
    {"id": "V14", "skill": "S2", "type": "keyword", "submission": "median imputation", "expected": "median", "expert_label": 1},
    {"id": "V15", "skill": "S2", "type": "keyword", "submission": "drop all rows", "expected": "median", "expert_label": 0},

    # --- S3: Duplicate Detection ---
    {"id": "V16", "skill": "S3", "type": "boolean", "submission": False, "expected": False, "expert_label": 1},
    {"id": "V17", "skill": "S3", "type": "boolean", "submission": True, "expected": False, "expert_label": 0},
    {"id": "V18", "skill": "S3", "type": "numeric", "submission": 3, "expected": 3, "expert_label": 1},
    {"id": "V19", "skill": "S3", "type": "numeric", "submission": 0, "expected": 3, "expert_label": 0},
    {"id": "V20", "skill": "S3", "type": "numeric", "submission": 2.0, "expected": 2.0, "expert_label": 1},
    {"id": "V21", "skill": "S3", "type": "keyword", "submission": "drop_duplicates(keep='first')", "expected": "drop_duplicates", "expert_label": 1},

    # --- S4: Descriptive Statistics ---
    {"id": "V22", "skill": "S4", "type": "numeric", "submission": 28.5, "expected": 28.5, "expert_label": 1},
    {"id": "V23", "skill": "S4", "type": "numeric", "submission": 28.54, "expected": 28.5, "expert_label": 1},  # within float tolerance
    {"id": "V24", "skill": "S4", "type": "numeric", "submission": 35.0, "expected": 28.5, "expert_label": 0},
    {"id": "V25", "skill": "S4", "type": "numeric", "submission": 15.2, "expected": 15.2, "expert_label": 1},
    {"id": "V26", "skill": "S4", "type": "numeric", "submission": 0.0, "expected": 15.2, "expert_label": 0},
    {"id": "V27", "skill": "S4", "type": "keyword", "submission": "positively skewed", "expected": "skewed", "expert_label": 1},
    {"id": "V28", "skill": "S4", "type": "numeric", "submission": 12.0, "expected": 12.0, "expert_label": 1},

    # --- S5: Data Visualization ---
    {"id": "V29", "skill": "S5", "type": "keyword", "submission": "histogram to show distribution", "expected": "histogram", "expert_label": 1},
    {"id": "V30", "skill": "S5", "type": "keyword", "submission": "pie chart", "expected": "histogram", "expert_label": 0},
    {"id": "V31", "skill": "S5", "type": "keyword", "submission": "scatter plot for two continuous features", "expected": "scatter", "expert_label": 1},
    {"id": "V32", "skill": "S5", "type": "keyword", "submission": "bar chart for categories", "expected": "bar", "expert_label": 1},
    {"id": "V33", "skill": "S5", "type": "keyword", "submission": "line chart", "expected": "box", "expert_label": 0},
    {"id": "V34", "skill": "S5", "type": "keyword", "submission": "box plot for outliers", "expected": "box", "expert_label": 1},

    # --- S6: Correlation & Causality Interpretation ---
    {"id": "V35", "skill": "S6", "type": "numeric", "submission": 0.82, "expected": 0.82, "expert_label": 1},
    {"id": "V36", "skill": "S6", "type": "numeric", "submission": -0.82, "expected": 0.82, "expert_label": 0},
    {"id": "V37", "skill": "S6", "type": "causality", "submission": "Positive correlation indicates hours studied and grades increase together, but does not prove causation.", "expected": "valid", "expert_label": 1},
    {"id": "V38", "skill": "S6", "type": "causality", "submission": "The high correlation proves that ice cream sales causes shark attacks.", "expected": "valid", "expert_label": 0},
    {"id": "V39", "skill": "S6", "type": "causality", "submission": "Strong linear relationship between marketing spend and revenue.", "expected": "valid", "expert_label": 1},
    {"id": "V40", "skill": "S6", "type": "causality", "submission": "Correlation proves that higher price causes lower demand.", "expected": "valid", "expert_label": 0}
]


def compute_cohens_kappa(ground_truth: List[int], predictions: List[int]) -> Dict[str, float]:
    """
    Calculate Cohen's Kappa (κ) for inter-rater agreement:
      Po = observed relative agreement
      Pe = hypothetical probability of chance agreement
      κ  = (Po - Pe) / (1 - Pe)
    """
    assert len(ground_truth) == len(predictions), "Mismatched label lengths"
    n = len(ground_truth)
    if n == 0:
        return {"kappa": 1.0, "po": 1.0, "pe": 1.0, "accuracy": 1.0}

    # Confusion matrix for binary classification (1 = Pass, 0 = Fail)
    tp = sum(1 for y, p in zip(ground_truth, predictions) if y == 1 and p == 1)
    tn = sum(1 for y, p in zip(ground_truth, predictions) if y == 0 and p == 0)
    fp = sum(1 for y, p in zip(ground_truth, predictions) if y == 0 and p == 1)
    fn = sum(1 for y, p in zip(ground_truth, predictions) if y == 1 and p == 0)

    # Observed agreement
    po = (tp + tn) / n

    # Marginal probabilities
    p_true_1 = (tp + fn) / n
    p_true_0 = (tn + fp) / n
    p_pred_1 = (tp + fp) / n
    p_pred_0 = (tn + fn) / n

    # Expected chance agreement
    pe = (p_true_1 * p_pred_1) + (p_true_0 * p_pred_0)

    # Cohen's Kappa
    if math.isclose(pe, 1.0):
        kappa = 1.0
    else:
        kappa = (po - pe) / (1.0 - pe)

    # Precision, Recall, F1
    precision = tp / (tp + fp) if (tp + fp) > 0 else 1.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 1.0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 1.0

    return {
        "n_samples": n,
        "accuracy": round(po * 100.0, 2),
        "observed_agreement_po": round(po, 4),
        "chance_agreement_pe": round(pe, 4),
        "cohens_kappa": round(kappa, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn
    }


class JudgeValidator:
    """Validates the DataMind automated judge against the 40 curated ground-truth items."""
    def __init__(self):
        self.evaluator = BenchmarkEvaluator()

    def evaluate_item(self, item: Dict[str, Any]) -> int:
        """Evaluate a single benchmark item using the system judge."""
        item_type = item.get("type")
        sub = item.get("submission")

        if item_type == "causality":
            is_valid, _ = validate_statistical_claim(str(sub))
            return 1 if is_valid else 0
        else:
            task_dict = {"expected": item["expected"]}
            passed, _, _ = self.evaluator.evaluate_result(task_dict, sub)
            return 1 if passed else 0

    def run_validation(self) -> Dict[str, Any]:
        """Run validation on all 40 curated items and compute Cohen's Kappa."""
        ground_truth = []
        judge_predictions = []
        item_results = []

        for item in CURATED_JUDGE_BENCHMARK:
            y_true = item["expert_label"]
            y_pred = self.evaluate_item(item)

            ground_truth.append(y_true)
            judge_predictions.append(y_pred)

            item_results.append({
                "id": item["id"],
                "skill": item["skill"],
                "type": item["type"],
                "expert_label": y_true,
                "judge_prediction": y_pred,
                "agreement": (y_true == y_pred)
            })

        metrics = compute_cohens_kappa(ground_truth, judge_predictions)
        metrics["item_results"] = item_results

        # Landis & Koch (1977) Kappa Interpretation
        k = metrics["cohens_kappa"]
        if k > 0.80:
            interpretation = "Almost Perfect Agreement (κ > 0.80)"
        elif k > 0.60:
            interpretation = "Substantial Agreement (0.61 - 0.80)"
        elif k > 0.40:
            interpretation = "Moderate Agreement (0.41 - 0.60)"
        else:
            interpretation = "Fair / Poor Agreement (κ <= 0.40)"
        metrics["kappa_interpretation"] = interpretation

        return metrics
