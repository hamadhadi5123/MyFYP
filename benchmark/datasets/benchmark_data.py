"""
Benchmark Datasets Generator and Fixtures for DataMind.
Generates verified synthetic datasets with known ground truth for reproducible benchmarking:
1. Students Performance Dataset (Numeric + Categorical with Nulls & Duplicates)
2. Employee Salaries Dataset (Skewed distribution, outliers)
3. Sales Transactions Dataset (Correlations, time series)
"""

import pandas as pd
import numpy as np
from pathlib import Path


def get_students_benchmark_df() -> pd.DataFrame:
    """Deterministic student dataset with known missing values and duplicates."""
    data = {
        "StudentID": [101, 102, 103, 104, 105, 106, 107, 108, 108, 109],  # Note row 108 is duplicate
        "Name": ["Alice", "Bob", "Charlie", "David", "Eva", "Frank", "Grace", "Hannah", "Hannah", "Ian"],
        "Age": [20, 21, np.nan, 22, 20, np.nan, 23, 21, 21, 22],          # 2 nulls
        "Score": [85.0, 92.0, 78.0, np.nan, 88.0, 65.0, 95.0, 70.0, 70.0, 82.0], # 1 null
        "HoursStudied": [15, 20, 10, 8, 18, 5, 22, 12, 12, 16],
        "Passed": [1, 1, 1, 0, 1, 0, 1, 1, 1, 1]
    }
    return pd.DataFrame(data)


def get_salaries_benchmark_df() -> pd.DataFrame:
    """Salary dataset with known central tendency, skewness, and outliers."""
    data = {
        "EmpID": list(range(1, 11)),
        "Department": ["IT", "HR", "IT", "Sales", "IT", "Finance", "Sales", "HR", "Finance", "Executive"],
        "Salary": [50000, 52000, 55000, 48000, 58000, 62000, 51000, 53000, 65000, 250000],  # 250k is severe outlier
        "ExperienceYears": [2, 3, 4, 1, 5, 6, 2, 3, 7, 20],
        "PerformanceRating": [3.5, 4.0, 3.8, 3.2, 4.5, 4.2, 3.6, 3.9, 4.8, 5.0]
    }
    return pd.DataFrame(data)
