"""
Task Manager for DataMind.
Evaluates student submissions against verified analytical rubrics and ground truth
for all 6 Core Skills (S1 to S6).
"""

from typing import Tuple, Dict, Any, List, Optional
import pandas as pd
import numpy as np
from core.sandbox import (
    validate_code_safety,
    execute_student_pandas_code,
    evaluate_student_code_submission,
)


def evaluate_s1_inspection_task(
    student_rows: int,
    student_cols: int,
    student_numeric_count: int,
    df: pd.DataFrame
) -> Tuple[bool, float, str]:
    """S1: Dataset Inspection Task Evaluator."""
    actual_rows, actual_cols = df.shape
    actual_numeric = len(df.select_dtypes(include=[np.number]).columns)

    correct_rows = (student_rows == actual_rows)
    correct_cols = (student_cols == actual_cols)
    correct_numeric = (student_numeric_count == actual_numeric)

    correct_count = sum([correct_rows, correct_cols, correct_numeric])
    score = round(correct_count / 3.0, 2)
    is_success = (score >= 0.67)

    if score == 1.0:
        msg = (
            f"✅ **Perfect Inspection!**\n"
            f"- Rows: `{actual_rows}` | Columns: `{actual_cols}` | Numeric Columns: `{actual_numeric}`\n"
            f"Ground-truth dataset shape verified."
        )
    elif score >= 0.67:
        msg = (
            f"⚠️ **Partial Match ({score*100:.0f}%):**\n"
            f"- Expected: `{actual_rows}` rows, `{actual_cols}` cols, `{actual_numeric}` numeric.\n"
            f"- You answered: `{student_rows}` rows, `{student_cols}` cols, `{student_numeric_count}` numeric."
        )
    else:
        msg = (
            f"❌ **Incorrect Inspection:**\n"
            f"- Ground truth: `{actual_rows}` rows, `{actual_cols}` columns, `{actual_numeric}` numeric columns.\n"
            f"Inspect the dataset summary using `df.shape` and `df.info()`."
        )
    return is_success, score, msg


def evaluate_s2_missing_values_task(
    student_columns_identified: List[str],
    student_handling_choice: str,
    df: pd.DataFrame
) -> Tuple[bool, float, str]:
    """S2: Missing Value Analysis Task Evaluator."""
    actual_null_cols = [c for c in df.columns if df[c].isnull().sum() > 0]
    student_cols_set = {c.strip().lower() for c in student_columns_identified}
    actual_cols_set = {c.strip().lower() for c in actual_null_cols}

    correct_identification = (student_cols_set == actual_cols_set)
    valid_strategies = ["mean", "median", "mode", "impute", "imputation"]
    valid_strategy = any(strat in student_handling_choice.lower() for strat in valid_strategies)

    if correct_identification and valid_strategy:
        score = 1.0
        msg = (
            f"✅ **Verified Correct!**\n"
            f"- Identified Columns: `{', '.join(actual_null_cols) if actual_null_cols else 'None (0 nulls)'}`\n"
            f"- Proposed Strategy: Valid statistical imputation choice."
        )
        return True, score, msg
    elif correct_identification and not valid_strategy:
        score = 0.5
        msg = (
            f"⚠️ **Partial Success:**\n"
            f"- Correct columns identified (`{', '.join(actual_null_cols)}`).\n"
            f"- Strategy critique: Simply dropping rows on small datasets causes loss of statistical power."
        )
        return False, score, msg
    else:
        score = 0.0
        msg = (
            f"❌ **Incorrect Identification:**\n"
            f"- Actual columns with missing data: `{', '.join(actual_null_cols) if actual_null_cols else 'None'}`."
        )
        return False, score, msg


# Backward-compatible alias
evaluate_missing_value_task = evaluate_s2_missing_values_task


def evaluate_s3_duplicates_task(
    student_dup_count: int,
    student_action: str,
    df: pd.DataFrame
) -> Tuple[bool, float, str]:
    """S3: Duplicate Detection Task Evaluator."""
    actual_dups = int(df.duplicated().sum())
    correct_count = (student_dup_count == actual_dups)
    valid_action = ("drop" in student_action.lower() or "keep" in student_action.lower())

    if correct_count and valid_action:
        score = 1.0
        msg = f"✅ **Correct!** Actual duplicate rows: `{actual_dups}`. Action '{student_action}' verified."
        return True, score, msg
    elif correct_count:
        score = 0.5
        msg = f"⚠️ Correct count (`{actual_dups}`), but action should specify whether to remove duplicates."
        return False, score, msg
    else:
        score = 0.0
        msg = f"❌ **Incorrect Count:** Actual duplicate rows in dataset: `{actual_dups}`."
        return False, score, msg


def evaluate_s4_descriptive_task(
    column_name: str,
    student_mean: float,
    student_skew_choice: str,
    df: pd.DataFrame
) -> Tuple[bool, float, str]:
    """S4: Descriptive Statistics Task Evaluator."""
    if column_name not in df.columns or not np.issubdtype(df[column_name].dtype, np.number):
        return False, 0.0, f"Column '{column_name}' is not a valid numeric column in the dataset."

    series = df[column_name].dropna()
    actual_mean = float(series.mean())
    actual_median = float(series.median())

    mean_err = abs(student_mean - actual_mean)
    mean_correct = (mean_err <= 0.1 * abs(actual_mean) if actual_mean != 0 else mean_err <= 0.5)

    actual_skew = "Right Skewed" if actual_mean > actual_median + 0.1 else ("Left Skewed" if actual_mean < actual_median - 0.1 else "Symmetric")
    skew_correct = (student_skew_choice.lower() in actual_skew.lower())

    if mean_correct and skew_correct:
        score = 1.0
        msg = (
            f"✅ **Verified Statistics!**\n"
            f"- Column: `{column_name}`\n"
            f"- Actual Mean: `{actual_mean:.2f}` | Actual Median: `{actual_median:.2f}`\n"
            f"- Distribution: `{actual_skew}`"
        )
        return True, score, msg
    elif mean_correct:
        score = 0.5
        msg = f"⚠️ Mean is approximately correct (`{actual_mean:.2f}`), but distribution shape is `{actual_skew}`."
        return False, score, msg
    else:
        score = 0.0
        msg = f"❌ Mean calculation error. Expected: `{actual_mean:.2f}`, You answered: `{student_mean}`."
        return False, score, msg


def evaluate_s5_visualization_task(
    column_name: str,
    chart_choice: str,
    df: pd.DataFrame
) -> Tuple[bool, float, str]:
    """S5: Data Visualization Task Evaluator."""
    if column_name not in df.columns:
        return False, 0.0, f"Column '{column_name}' not found."

    is_numeric = np.issubdtype(df[column_name].dtype, np.number)
    chart_lower = chart_choice.lower()

    if is_numeric:
        if "histogram" in chart_lower or "box" in chart_lower or "scatter" in chart_lower:
            return True, 1.0, f"✅ **Correct!** For continuous numeric variable `{column_name}`, a {chart_choice} is the optimal choice."
        else:
            return False, 0.3, f"⚠️ A bar chart is meant for discrete categories. Continuous column `{column_name}` requires a Histogram or Box Plot."
    else:
        if "bar" in chart_lower or "pie" in chart_lower or "count" in chart_lower:
            return True, 1.0, f"✅ **Correct!** For categorical variable `{column_name}`, a {chart_choice} is the optimal choice."
        else:
            return False, 0.3, f"⚠️ For categorical column `{column_name}`, a Bar Chart is appropriate; histograms require continuous data."


def evaluate_s6_correlation_task(
    col1: str,
    col2: str,
    student_direction: str,
    proves_causation: str,
    df: pd.DataFrame
) -> Tuple[bool, float, str]:
    """S6: Correlation Interpretation Task Evaluator."""
    num_cols = list(df.select_dtypes(include=[np.number]).columns)
    if col1 not in num_cols or col2 not in num_cols:
        return False, 0.0, "Both columns must be numeric to evaluate correlation."

    corr_val = float(df[[col1, col2]].dropna().corr().iloc[0, 1])
    actual_dir = "Positive" if corr_val > 0.1 else ("Negative" if corr_val < -0.1 else "Near-Zero")

    dir_correct = (student_direction.lower() in actual_dir.lower())
    # Crucial scientific principle: correlation does NOT prove causation!
    causation_correct = ("no" in proves_causation.lower() or "false" in proves_causation.lower())

    if dir_correct and causation_correct:
        score = 1.0
        msg = (
            f"✅ **Perfect Statistical Interpretation!**\n"
            f"- Pearson $r$: `{corr_val:.3f}` ({actual_dir} linear association)\n"
            f"- Causal Understanding: Verified. You correctly stated that correlation does NOT prove causation!"
        )
        return True, score, msg
    elif not causation_correct:
        score = 0.2
        msg = (
            f"❌ **Severe Statistical Fallacy:** You claimed correlation proves causation! "
            f"Even with $r={corr_val:.3f}$, correlation only measures linear co-variation."
        )
        return False, score, msg
    else:
        score = 0.5
        msg = f"⚠️ Direction mismatch. Ground-truth $r = {corr_val:.3f}$ ({actual_dir})."
        return False, score, msg
