"""
Safe Tool Registry for Outgrow (Phase 5, Layer 3).
Defines strictly allowlisted deterministic analytical tools callable by the tutor
to inspect datasets without executing arbitrary code or disk operations.
"""

from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np


class ToolRegistry:
    """Allowlisted analytical tools for safe pedagogical inspection."""

    @staticmethod
    def get_column_summary(df: pd.DataFrame, column: str) -> Dict[str, Any]:
        """Return distributional summary of a given column."""
        if column not in df.columns:
            return {"error": f"Column '{column}' does not exist in dataset."}

        series = df[column]
        summary = {
            "name": column,
            "dtype": str(series.dtype),
            "total_count": len(series),
            "missing_count": int(series.isna().sum()),
            "missing_percentage": round(float(series.isna().mean()) * 100, 2),
            "distinct_count": int(series.nunique()),
        }

        if pd.api.types.is_numeric_dtype(series):
            clean = series.dropna()
            if len(clean) > 0:
                summary.update({
                    "min": float(clean.min()),
                    "max": float(clean.max()),
                    "mean": round(float(clean.mean()), 2),
                    "median": round(float(clean.median()), 2),
                    "std": round(float(clean.std()), 2) if len(clean) > 1 else 0.0,
                })
        return summary

    @staticmethod
    def detect_missing_summary(df: pd.DataFrame) -> Dict[str, Any]:
        """Detect missing value counts and percentages across all columns."""
        missing = df.isna().sum()
        cols_with_missing = {
            col: {"count": int(missing[col]), "pct": round(float(missing[col] / len(df)) * 100, 2)}
            for col in df.columns if missing[col] > 0
        }
        return {
            "total_rows": len(df),
            "columns_with_missing": cols_with_missing,
            "has_missing": len(cols_with_missing) > 0
        }

    @staticmethod
    def detect_outliers_iqr(df: pd.DataFrame, column: str, multiplier: float = 1.5) -> Dict[str, Any]:
        """Detect outliers using the 1.5 * IQR rule."""
        if column not in df.columns or not pd.api.types.is_numeric_dtype(df[column]):
            return {"error": f"Column '{column}' must be a numeric column."}

        clean = df[column].dropna()
        if len(clean) < 4:
            return {"outlier_count": 0, "outlier_indices": []}

        q25, q75 = np.percentile(clean, [25, 75])
        iqr = q75 - q25
        lower_bound = q25 - multiplier * iqr
        upper_bound = q75 + multiplier * iqr

        outliers = df[(df[column] < lower_bound) | (df[column] > upper_bound)]
        return {
            "column": column,
            "lower_bound": round(float(lower_bound), 2),
            "upper_bound": round(float(upper_bound), 2),
            "outlier_count": int(len(outliers)),
            "outlier_indices": list(outliers.index[:10]),
        }

    @staticmethod
    def get_tool_definitions() -> List[Dict[str, Any]]:
        """Return JSON-schema compatible specifications of allowlisted tools."""
        return [
            {
                "name": "get_column_summary",
                "description": "Get summary statistics and missing rate for a specific column in the active dataset.",
                "parameters": {"column": "string"}
            },
            {
                "name": "detect_missing_summary",
                "description": "Scan all columns in dataset and return counts and percentages of missing values.",
                "parameters": {}
            },
            {
                "name": "detect_outliers_iqr",
                "description": "Detect numerical outliers using Interquartile Range (IQR) method.",
                "parameters": {"column": "string", "multiplier": "number"}
            }
        ]
