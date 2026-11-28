"""
Allowlisted Data Analysis Executor for DataMind.
Security Model: Strict Allowlisted Operation Dispatcher (AOD).
Arbitrary Python code execution is rejected by design; only predefined,
mathematically verified analytical operations corresponding to S1–S6 are executed.
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, Optional, Callable


# Allowlisted operation registry for S1–S6
ALLOWLISTED_OPERATIONS: Dict[str, str] = {
    "S1": "inspect_dataset",
    "S2": "analyze_missing_values",
    "S3": "detect_duplicates",
    "S4": "compute_descriptive_statistics",
    "S5": "inspect_distributions",
    "S6": "compute_correlation_matrix"
}


def is_code_safe(code_str: str) -> bool:
    """
    Syntactic sanity check for user-submitted code snippets in Level 3/4.
    Note: Lexical checking alone is NOT considered a complete sandbox boundary;
    the system uses allowlisted dispatch rather than unrestricted eval/exec.
    """
    dangerous_patterns = [
        "__import__", "import os", "import sys", "subprocess",
        "eval(", "exec(", "open(", "shutil", "socket", "builtins"
    ]
    code_lower = code_str.lower()
    return not any(pat in code_lower for pat in dangerous_patterns)


def inspect_dataset(df: pd.DataFrame) -> Dict[str, Any]:
    return {
        "skill": "S1",
        "shape": df.shape,
        "columns": list(df.columns),
        "dtypes": df.dtypes.astype(str).to_dict(),
        "head_sample": df.head(3).to_dict(orient="records")
    }


def analyze_missing_values(df: pd.DataFrame) -> Dict[str, Any]:
    null_counts = df.isnull().sum().to_dict()
    null_pct = ((df.isnull().sum() / (len(df) if len(df) > 0 else 1)) * 100).round(2).to_dict()
    cols_with_nulls = {k: v for k, v in null_counts.items() if v > 0}
    return {
        "skill": "S2",
        "total_missing_cells": int(df.isnull().sum().sum()),
        "columns_with_missing": cols_with_nulls,
        "missing_percentages": {k: null_pct[k] for k in cols_with_nulls},
        "recommendations": {
            col: ("median" if df[col].dtype in [np.float64, np.int64] else "mode")
            for col in cols_with_nulls
        }
    }


def detect_duplicates(df: pd.DataFrame) -> Dict[str, Any]:
    dup_count = int(df.duplicated().sum())
    return {
        "skill": "S3",
        "duplicate_rows_count": dup_count,
        "is_clean": (dup_count == 0),
        "pct_duplicate": round((dup_count / len(df)) * 100, 2) if len(df) > 0 else 0.0
    }


def compute_descriptive_statistics(df: pd.DataFrame) -> Dict[str, Any]:
    num_df = df.select_dtypes(include=[np.number])
    if num_df.empty:
        return {"skill": "S4", "error": "No numerical columns found."}
    return {
        "skill": "S4",
        "means": num_df.mean().round(2).to_dict(),
        "medians": num_df.median().round(2).to_dict(),
        "std_devs": num_df.std().round(2).to_dict()
    }


def inspect_distributions(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Skill S5: Inspect distributions, quartiles, IQR, skewness, and outliers
    to guide appropriate visual chart selection.
    """
    num_df = df.select_dtypes(include=[np.number])
    if num_df.empty:
        return {"skill": "S5", "error": "No numerical columns found for distribution analysis."}

    dist_info = {}
    for col in num_df.columns:
        series = num_df[col].dropna()
        if len(series) > 0:
            q25 = float(series.quantile(0.25))
            q50 = float(series.quantile(0.50))
            q75 = float(series.quantile(0.75))
            iqr = q75 - q25
            lower_bound = q25 - 1.5 * iqr
            upper_bound = q75 + 1.5 * iqr
            outliers = series[(series < lower_bound) | (series > upper_bound)]
            skew = float(round(series.skew(), 2)) if len(series) > 2 else 0.0
            dist_info[col] = {
                "count": int(len(series)),
                "min": float(series.min()),
                "q25": float(round(q25, 2)),
                "median": float(round(q50, 2)),
                "q75": float(round(q75, 2)),
                "max": float(series.max()),
                "iqr": float(round(iqr, 2)),
                "skewness": skew,
                "distribution_shape": "right_skewed" if skew > 0.5 else ("left_skewed" if skew < -0.5 else "approx_symmetric"),
                "outlier_count": int(len(outliers))
            }
    return {
        "skill": "S5",
        "description": "Distribution and outlier analysis for visualization",
        "distributions": dist_info
    }


def compute_correlation_matrix(df: pd.DataFrame) -> Dict[str, Any]:
    num_df = df.select_dtypes(include=[np.number])
    if num_df.shape[1] < 2:
        return {"skill": "S6", "error": "At least 2 numeric columns required for Pearson correlation."}
    corr = num_df.corr(method="pearson").round(4)
    return {
        "skill": "S6",
        "method": "Pearson product-moment correlation",
        "matrix": corr.to_dict(),
        "disclaimer": "Measures linear association only; does not prove causal mechanisms."
    }


DISPATCH_MAP: Dict[str, Callable[[pd.DataFrame], Dict[str, Any]]] = {
    "S1": inspect_dataset,
    "S2": analyze_missing_values,
    "S3": detect_duplicates,
    "S4": compute_descriptive_statistics,
    "S5": inspect_distributions,
    "S6": compute_correlation_matrix
}


def execute_verified_analysis(df: pd.DataFrame, skill_code: str) -> Dict[str, Any]:
    """
    Execute allowlisted, deterministic analytical operation on the dataframe.
    Rejects any unmapped or arbitrary execution requests.
    """
    if skill_code not in DISPATCH_MAP:
        return {
            "skill": skill_code,
            "status": "Ready for analytical query",
            "security": "Allowlisted operations only; arbitrary code execution disabled."
        }

    operation_func = DISPATCH_MAP[skill_code]
    return operation_func(df)
