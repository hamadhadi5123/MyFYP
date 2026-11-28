"""
Descriptive statistics and correlation engine for DataMind.
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, Optional


def calculate_descriptive_stats(df: pd.DataFrame) -> Dict[str, Any]:
    """Compute central tendency, dispersion, and quartiles for numeric columns."""
    num_df = df.select_dtypes(include=[np.number])
    if num_df.empty:
        return {"numeric_stats": {}, "columns": []}

    desc = num_df.describe().round(4).to_dict()
    # Add mode and median explicitly
    median_vals = num_df.median().round(4).to_dict()
    skew_vals = num_df.skew().round(4).to_dict()

    for col in num_df.columns:
        if col in desc:
            desc[col]["median"] = median_vals.get(col, None)
            desc[col]["skewness"] = skew_vals.get(col, None)

    return {
        "numeric_stats": desc,
        "columns": list(num_df.columns)
    }


def calculate_correlation_matrix(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Calculate Pearson correlation matrix.
    Note: Adheres strictly to the pedagogical principle:
    Correlation does NOT imply causation.
    """
    num_df = df.select_dtypes(include=[np.number])
    if num_df.shape[1] < 2:
        return {
            "has_correlation": False,
            "message": "At least 2 numeric columns are required to compute a correlation matrix.",
            "matrix": {}
        }

    corr = num_df.corr().round(4)
    return {
        "has_correlation": True,
        "columns": list(corr.columns),
        "matrix": corr.to_dict(),
        "disclaimer": "Crucial Statistical Principle: Correlation measures linear association; it does NOT prove causation."
    }
