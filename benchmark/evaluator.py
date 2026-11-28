"""
Benchmark Evaluator for DataMind.
Validates execution output against ground truth rubrics:
- Numerical precision (floating-point tolerance)
- Functional correctness (types, structures)
- Semantic match (domain keywords)
"""

from typing import Any, Dict, Tuple
import math


class BenchmarkEvaluator:
    @staticmethod
    def evaluate_result(task: Dict[str, Any], candidate_output: Any) -> Tuple[bool, float, str]:
        """
        Compare candidate output with task expected output.
        Returns:
            (is_correct: bool, score: float, message: str)
        """
        expected = task.get("expected")

        if candidate_output is None:
            return False, 0.0, "Candidate output was None or computation failed."

        # 1. Boolean check
        if isinstance(expected, bool):
            if isinstance(candidate_output, bool) and candidate_output == expected:
                return True, 1.0, f"Passed: Exact boolean match ({candidate_output})."
            return False, 0.0, f"Failed: Expected boolean {expected}, got {candidate_output}."

        # 2. Integer / Numeric check
        if isinstance(expected, (int, float)):
            try:
                cand_num = float(candidate_output)
                exp_num = float(expected)
                tolerance = 0.1 if isinstance(expected, float) else 0.01
                if math.isclose(cand_num, exp_num, abs_tol=tolerance):
                    return True, 1.0, f"Passed: Numerical match ({cand_num} ≈ {exp_num})."
                return False, 0.0, f"Failed: Expected {exp_num}, got {cand_num}."
            except (ValueError, TypeError):
                pass

        # 3. Tuple / Shape check
        if isinstance(expected, tuple):
            if candidate_output == expected or tuple(candidate_output) == expected:
                return True, 1.0, f"Passed: Tuple structure match {candidate_output}."
            return False, 0.0, f"Failed: Expected {expected}, got {candidate_output}."

        # 4. String / Substring check
        if isinstance(expected, str):
            cand_str = str(candidate_output).strip().lower()
            exp_str = expected.strip().lower()
            if exp_str in cand_str or cand_str in exp_str:
                return True, 1.0, f"Passed: Semantic keyword match ('{expected}')."
            return False, 0.0, f"Failed: Expected '{expected}', got '{candidate_output}'."

        return False, 0.0, f"Failed: Unrecognized comparison for {expected}."
