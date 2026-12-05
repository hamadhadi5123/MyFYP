"""
Subprocess Safe Code Execution Sandbox for Outgrow (Phase 3).
Executes student Pandas and NumPy analysis scripts with:
- Static AST validation (blocks os, sys, subprocess, eval, open, disk I/O).
- Watchdog execution timeout (protects against infinite loops).
- Isolated subprocess or memory-safe namespace.
- Automated ground-truth scalar and DataFrame verification.
"""

import sys
import time
import math
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Any, Optional, Tuple, Union
from dataclasses import dataclass
import pandas as pd
import numpy as np
from core.sandbox import validate_code_safety, execute_student_pandas_code_with_output


@dataclass
class CodeRunResult:
    success: bool
    is_correct: bool
    return_value: Any
    stdout: str
    error: Optional[str]
    execution_time_ms: int
    resulting_df: Optional[pd.DataFrame] = None


class UserCodeRunner:
    """Safe runner for student data science code."""

    @staticmethod
    def _verify_with_spec(
        spec: Dict[str, Any],
        orig_df: pd.DataFrame,
        result_df: Optional[pd.DataFrame],
        last_val: Any,
    ) -> Tuple[bool, Optional[str]]:
        """Validate transformed DataFrame and scalar output against strict probe specs."""
        spec_type = spec.get("type")
        col = spec.get("col")

        def _check_scalar(expected: Any) -> Tuple[bool, Optional[str]]:
            if last_val is None:
                return False, f"Please assign the final answer ({expected}) to `result`."
            try:
                if math.isclose(float(last_val), float(expected), rel_tol=1e-2, abs_tol=1e-2):
                    return True, None
                return False, f"Computed result `{last_val}` does not match expected `{expected}`."
            except (TypeError, ValueError):
                if str(last_val).strip().lower() == str(expected).strip().lower():
                    return True, None
                return False, f"Computed result `{last_val}` does not match expected `{expected}`."

        def _check_column_values(expected_vals: list) -> Tuple[bool, Optional[str]]:
            if result_df is None or not col or col not in result_df.columns:
                return False, f"Target column `{col}` missing in resulting DataFrame."
            req_rows = spec.get("require_same_rows")
            if req_rows is not None and len(result_df) != req_rows:
                return False, f"Expected {req_rows} rows in `df`, found {len(result_df)}."
            if spec.get("require_zero_nulls") and int(result_df[col].isna().sum()) > 0:
                return False, f"Column `{col}` still contains {int(result_df[col].isna().sum())} missing values."
            if len(result_df) != len(expected_vals):
                return False, f"Row count mismatch in `{col}`."

            # Detect numeric vs categorical/string ground truth
            non_null_expected = [v for v in expected_vals if not pd.isna(v)]
            is_numeric_expected = bool(non_null_expected) and all(
                isinstance(v, (int, float, np.number)) and not isinstance(v, bool)
                for v in non_null_expected
            )

            if is_numeric_expected:
                try:
                    actual_arr = pd.to_numeric(result_df[col], errors="coerce").to_numpy(dtype=float)
                    expected_arr = np.array(expected_vals, dtype=float)
                except Exception:
                    return False, f"Column `{col}` could not be converted to numeric values."
                if not np.all(np.isclose(actual_arr, expected_arr, rtol=1e-2, atol=1e-2, equal_nan=True)):
                    return False, f"Values in `{col}` do not match expected mathematical ground truth."
                return True, None

            # Categorical / string ground-truth comparison (handles string mode imputation, etc.)
            for a_val, e_val in zip(result_df[col].tolist(), expected_vals):
                if pd.isna(e_val):
                    if not pd.isna(a_val):
                        return False, f"Values in `{col}` do not match expected ground truth."
                elif pd.isna(a_val) or str(a_val).strip() != str(e_val).strip():
                    return False, f"Values in `{col}` do not match expected ground truth."
            return True, None

        if spec_type == "column_close":
            return _check_column_values(spec.get("expected_values", []))

        if spec_type == "column_and_scalar":
            ok_col, msg_col = _check_column_values(spec.get("expected_values", []))
            if not ok_col:
                return False, msg_col
            return _check_scalar(spec.get("expected_scalar"))

        if spec_type in ("dedup_subset", "dedup_and_scalar"):
            subset = spec.get("subset", [])
            if result_df is None or any(c not in result_df.columns for c in subset):
                return False, f"Required deduplication column(s) {subset} missing from `df`."
            exp_rows = spec.get("expected_rows")
            if exp_rows is not None and len(result_df) != exp_rows:
                return False, f"Expected {exp_rows} unique rows after deduplication, got {len(result_df)}."
            if int(result_df.duplicated(subset=subset).sum()) > 0:
                return False, f"Duplicates still exist on columns {subset}."
            exp_keys = spec.get("expected_keys")
            if exp_keys is not None and len(subset) == 1:
                if result_df[subset[0]].tolist() != exp_keys:
                    return False, "Preserved row order/keys do not match expected `keep` strategy."
            if spec_type == "dedup_and_scalar":
                return _check_scalar(spec.get("expected_scalar"))
            return True, None

        if spec_type == "scalar_result":
            if spec.get("require_numeric") and (
                result_df is None or not col or col not in result_df.columns or not pd.api.types.is_numeric_dtype(result_df[col])
            ):
                return False, f"Column `{col}` must be cast to a numeric dtype before aggregating."
            return _check_scalar(spec.get("expected"))

        if spec_type in ("filter_bounds", "filter_and_scalar"):
            if result_df is None or not col or col not in result_df.columns:
                return False, f"Column `{col}` missing from filtered DataFrame."
            exp_rows = spec.get("expected_rows")
            if exp_rows is not None and len(result_df) != exp_rows:
                return False, f"Expected {exp_rows} clean rows after outlier removal, got {len(result_df)}."
            if "min_val" in spec and len(result_df) > 0:
                if not bool((result_df[col] >= float(spec["min_val"]) - 1e-6).all()):
                    return False, f"Rows below valid lower bound still remain in `{col}`."
            if "max_val" in spec and len(result_df) > 0:
                if not bool((result_df[col] <= float(spec["max_val"]) + 1e-6).all()):
                    return False, f"Outliers exceeding valid upper bound still remain in `{col}`."
            if spec_type == "filter_and_scalar":
                return _check_scalar(spec.get("expected_scalar"))
            return True, None

        return False, "Unsupported validation specification."

    @classmethod
    def evaluate_code(
        cls,
        code_str: str,
        df: pd.DataFrame,
        expected_scalar: Optional[Union[int, float, str]] = None,
        target_column: Optional[str] = None,
        expected_series_values: Optional[list] = None,
        timeout_seconds: int = 8,
        validation_spec: Optional[Dict[str, Any]] = None,
    ) -> CodeRunResult:
        """
        Execute code safely, capture outputs, and verify correctness against pedagogical criteria.
        """
        start_t = time.time()

        # Step 1: AST Safety Validation
        is_safe, safety_err = validate_code_safety(code_str)
        if not is_safe:
            latency = int((time.time() - start_t) * 1000)
            return CodeRunResult(
                success=False,
                is_correct=False,
                return_value=None,
                stdout="",
                error=f"Security Sandbox Violation: {safety_err}",
                execution_time_ms=latency,
            )

        # Step 2: Execute in memory sandbox
        try:
            exec_ok, last_val, result_df, exec_msg, captured_stdout = execute_student_pandas_code_with_output(code_str, df)
            latency = int((time.time() - start_t) * 1000)

            if not exec_ok:
                return CodeRunResult(
                    success=False,
                    is_correct=False,
                    return_value=None,
                    stdout=captured_stdout.strip(),
                    error=exec_msg,
                    execution_time_ms=latency,
                )

            # Step 3: Verify correctness against strict spec or expected scalar/column state
            is_correct = False
            verification_note = captured_stdout.strip() or "Execution completed successfully."
            fail_reason: Optional[str] = None

            if validation_spec:
                is_correct, fail_reason = cls._verify_with_spec(
                    spec=validation_spec,
                    orig_df=df,
                    result_df=result_df,
                    last_val=last_val,
                )
            elif expected_scalar is not None:
                # Check if last_val matches expected_scalar
                if last_val is not None:
                    if isinstance(expected_scalar, (int, float)) and isinstance(last_val, (int, float, np.number)):
                        is_correct = bool(math.isclose(float(last_val), float(expected_scalar), rel_tol=1e-3, abs_tol=1e-3))
                    elif str(last_val).strip().lower() == str(expected_scalar).strip().lower():
                        is_correct = True
                    else:
                        is_correct = False
                elif result_df is not None:
                    # Check if result_df length matches expected_scalar (e.g. after drop_duplicates or filter)
                    if len(result_df) == expected_scalar:
                        is_correct = True
                    elif target_column and target_column in result_df.columns and target_column in df.columns:
                        # Only treat expected_scalar==0 as zero-null check when source column actually had missing values
                        if expected_scalar == 0 and int(df[target_column].isna().sum()) > 0 and int(result_df[target_column].isna().sum()) == 0:
                            is_correct = True

            elif target_column and result_df is not None:
                # If checking imputation, duplicates, etc.
                if target_column in result_df.columns:
                    if expected_series_values is not None:
                        actual = list(result_df[target_column].values)
                        is_correct = (actual == expected_series_values)
                    elif target_column in df.columns and int(df[target_column].isna().sum()) > 0:
                        is_correct = (result_df[target_column].isna().sum() == 0)
            else:
                # Pure execution verification
                is_correct = True

            return CodeRunResult(
                success=True,
                is_correct=is_correct,
                return_value=last_val,
                stdout=verification_note,
                error=fail_reason,
                execution_time_ms=latency,
                resulting_df=result_df,
            )

        except Exception as ex:
            latency = int((time.time() - start_t) * 1000)
            return CodeRunResult(
                success=False,
                is_correct=False,
                return_value=None,
                stdout="",
                error=f"Runtime Exception: {str(ex)}",
                execution_time_ms=latency,
            )
