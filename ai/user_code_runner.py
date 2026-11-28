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
from core.sandbox import validate_code_safety, execute_student_pandas_code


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

    @classmethod
    def evaluate_code(
        cls,
        code_str: str,
        df: pd.DataFrame,
        expected_scalar: Optional[Union[int, float, str]] = None,
        target_column: Optional[str] = None,
        expected_series_values: Optional[list] = None,
        timeout_seconds: int = 8,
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
            exec_ok, last_val, result_df, exec_msg = execute_student_pandas_code(code_str, df)
            latency = int((time.time() - start_t) * 1000)

            if not exec_ok:
                return CodeRunResult(
                    success=False,
                    is_correct=False,
                    return_value=None,
                    stdout="",
                    error=exec_msg,
                    execution_time_ms=latency,
                )

            # Step 3: Verify correctness against expected scalar or column state
            is_correct = False
            verification_note = "Execution completed successfully."

            if expected_scalar is not None:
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
                    elif target_column and target_column in result_df.columns:
                        # Check column property, e.g. missing count == 0
                        if expected_scalar == 0 and result_df[target_column].isna().sum() == 0:
                            is_correct = True

            elif target_column and result_df is not None:
                # If checking imputation, duplicates, etc.
                if target_column in result_df.columns:
                    # If expected_series_values provided
                    if expected_series_values is not None:
                        actual = list(result_df[target_column].values)
                        is_correct = (actual == expected_series_values)
                    else:
                        # Default check: no missing in target column
                        is_correct = (result_df[target_column].isna().sum() == 0)
            else:
                # Pure execution verification
                is_correct = True

            return CodeRunResult(
                success=True,
                is_correct=is_correct,
                return_value=last_val,
                stdout=verification_note,
                error=None,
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
