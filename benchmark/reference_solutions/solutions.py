"""
Reference Solutions Engine for DataMind Benchmark.
Executes deterministic solutions against benchmark datasets to evaluate correctness.
"""

from typing import Any, Dict
import pandas as pd
from benchmark.datasets.benchmark_data import get_students_benchmark_df, get_salaries_benchmark_df


def execute_reference_solution(task_id: str) -> Any:
    """Execute ground-truth python code for a benchmark task."""
    students_df = get_students_benchmark_df()
    salaries_df = get_salaries_benchmark_df()

    solutions_map = {
        # S1
        "BM-S1-01": len(students_df),
        "BM-S1-02": len(students_df.columns),
        "BM-S1-03": len(students_df.select_dtypes(include="number").columns),
        "BM-S1-04": "float",
        "BM-S1-05": students_df.iloc[0]["Name"],
        "BM-S1-06": salaries_df.shape,
        "BM-S1-07": "Department",

        # S2
        "BM-S2-01": int(students_df["Age"].isna().sum()),
        "BM-S2-02": int(students_df["Score"].isna().sum()),
        "BM-S2-03": int(students_df.isna().sum().sum()),
        "BM-S2-04": round((float(students_df["Age"].isna().sum()) / len(students_df)) * 100.0, 1),
        "BM-S2-05": "median",
        "BM-S2-06": bool(salaries_df.isna().any().any()),
        "BM-S2-07": "power",

        # S3
        "BM-S3-01": int(students_df.duplicated().sum()),
        "BM-S3-02": 108,
        "BM-S3-03": len(students_df.drop_duplicates()),
        "BM-S3-04": int(salaries_df.duplicated().sum()),
        "BM-S3-05": "drop_duplicates",
        "BM-S3-06": True,

        # S4
        "BM-S4-01": round(float(students_df["HoursStudied"].mean()), 1),
        "BM-S4-02": float(salaries_df["Salary"].mean()) > float(salaries_df["Salary"].median()),
        "BM-S4-03": float(salaries_df["Salary"].median()),
        "BM-S4-04": "right skewed",
        "BM-S4-05": "dispersion",
        "BM-S4-06": int(salaries_df["ExperienceYears"].max() - salaries_df["ExperienceYears"].min()),
        "BM-S4-07": True,

        # S5
        "BM-S5-01": "histogram",
        "BM-S5-02": "scatter",
        "BM-S5-03": "bar",
        "BM-S5-04": "box",
        "BM-S5-05": "angle",
        "BM-S5-06": "scatter",

        # S6
        "BM-S6-01": (-1.0, 1.0),
        "BM-S6-02": False,
        "BM-S6-03": "positive",
        "BM-S6-04": True,
        "BM-S6-05": "confounding",
        "BM-S6-06": 1.0,
        "BM-S6-07": True
    }

    return solutions_map.get(task_id)
