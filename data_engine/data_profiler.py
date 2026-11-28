"""
Data profiling engine for DataMind.
Calculates verified actual pandas statistics (missing counts, duplicates, types).
"""

import pandas as pd
import numpy as np
from typing import Dict, Any


def profile_dataset(df: pd.DataFrame) -> Dict[str, Any]:
    """Generate comprehensive, verified data profile for a dataframe."""
    rows, cols = df.shape
    total_cells = rows * cols if rows * cols > 0 else 1

    missing_series = df.isnull().sum()
    missing_dict = missing_series.to_dict()
    missing_pct_dict = ((missing_series / (rows if rows > 0 else 1)) * 100).round(2).to_dict()
    total_missing = int(missing_series.sum())

    duplicates = int(df.duplicated().sum())

    dtypes_dict = df.dtypes.astype(str).to_dict()
    unique_dict = df.nunique().to_dict()

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    categorical_cols = df.select_dtypes(exclude=[np.number]).columns.tolist()

    memory_mb = round(df.memory_usage(deep=True).sum() / (1024 * 1024), 3)

    return {
        "rows": rows,
        "columns": cols,
        "total_cells": total_cells,
        "missing_counts": missing_dict,
        "missing_percentages": missing_pct_dict,
        "total_missing": total_missing,
        "missing_cells_pct": round((total_missing / total_cells) * 100, 2),
        "duplicates": duplicates,
        "duplicates_pct": round((duplicates / rows) * 100, 2) if rows > 0 else 0.0,
        "dtypes": dtypes_dict,
        "unique_counts": unique_dict,
        "numeric_columns": numeric_cols,
        "categorical_columns": categorical_cols,
        "memory_mb": memory_mb
    }
