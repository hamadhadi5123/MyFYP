"""
Isomorphic Transfer Evaluation Probe Generator (Phase 4).
Generates dynamic, randomized numerical evaluation tasks for skills S1-S6.
Ensures zero test-set memorization by synthesizing fresh datasets and computing
deterministic mathematical ground truth.
"""

import random
import uuid
from typing import Dict, Any, Optional, Tuple
import pandas as pd
import numpy as np


class ProbeGenerator:
    """Generates isomorphic transfer tasks with deterministic solutions."""

    @classmethod
    def generate_probe(cls, skill_code: str = "S1") -> Dict[str, Any]:
        """
        Generate a self-contained randomized task for the specified skill code.
        """
        skill = skill_code.upper()
        probe_id = f"probe_{skill}_{uuid.uuid4().hex[:8]}"

        if skill == "S1":
            return cls._generate_s1_probe(probe_id)
        elif skill == "S2":
            return cls._generate_s2_probe(probe_id)
        elif skill == "S3":
            return cls._generate_s3_probe(probe_id)
        elif skill == "S4":
            return cls._generate_s4_probe(probe_id)
        elif skill == "S5":
            return cls._generate_s5_probe(probe_id)
        elif skill == "S6":
            return cls._generate_s6_probe(probe_id)
        else:
            return cls._generate_s1_probe(probe_id)

    @classmethod
    def _generate_s1_probe(cls, probe_id: str) -> Dict[str, Any]:
        """S1: Missing Value Imputation with Median."""
        col_names = ["ExamScore", "CustomerAge", "IncomeUSD", "ResponseTime", "Temperature"]
        last_col = getattr(cls, "_last_s1_col", None)
        available = [c for c in col_names if c != last_col]
        col = random.choice(available if available else col_names)
        cls._last_s1_col = col

        # Generate 10-15 numbers with 2-3 missing
        vals = [float(random.randint(20, 80)) for _ in range(12)]
        clean_vals = list(vals)
        # Calculate true median of non-missing
        med = float(np.median(clean_vals[2:]))  # Will mask first 2

        df_dict = {
            "ID": list(range(101, 113)),
            col: [None, None] + clean_vals[2:],
            "Group": [random.choice(["A", "B"]) for _ in range(12)],
        }
        df = pd.DataFrame(df_dict)

        instruction = (
            f"Dataset `df` has missing values in column `{col}`.\n"
            f"1. Compute the median of `{col}`.\n"
            f"2. Impute the missing values in `{col}` with this median value using `.fillna()`.\n"
            f"3. Verify no missing values remain in `{col}`."
        )

        return {
            "probe_id": probe_id,
            "skill_code": "S1",
            "title": f"Missing Value Imputation on {col}",
            "instruction": instruction,
            "df": df,
            "target_column": col,
            "expected_scalar": 0,  # 0 missing remaining
            "expected_median": round(med, 2),
            "reference_solution": f"df['{col}'] = df['{col}'].fillna(df['{col}'].median())",
        }

    @classmethod
    def _generate_s2_probe(cls, probe_id: str) -> Dict[str, Any]:
        """S2: Deduplication."""
        names = ["Alice", "Bob", "Charlie", "David", "Eve"]
        chosen = [random.choice(names) for _ in range(6)]
        # Duplicate two rows
        all_names = chosen + [chosen[0], chosen[1]]
        df = pd.DataFrame({"Name": all_names, "Score": [random.randint(50, 100) for _ in all_names]})

        expected_rows = len(df.drop_duplicates(subset=["Name"]))

        return {
            "probe_id": probe_id,
            "skill_code": "S2",
            "title": "Remove Duplicate Records",
            "instruction": "Drop duplicate records in `df` based on the `Name` column, keeping the first occurrence.",
            "df": df,
            "target_column": "Name",
            "expected_scalar": expected_rows,
            "reference_solution": "df = df.drop_duplicates(subset=['Name'])",
        }

    @classmethod
    def _generate_s3_probe(cls, probe_id: str) -> Dict[str, Any]:
        """S3: Datatype Conversion (Currency String to Float)."""
        raw_prices = [f"${random.randint(10, 99)}.{random.randint(10, 99)}" for _ in range(8)]
        clean_floats = [float(p.replace("$", "")) for p in raw_prices]
        expected_sum = round(sum(clean_floats), 2)

        df = pd.DataFrame({"Item": [f"Item_{i}" for i in range(8)], "Price": raw_prices})

        return {
            "probe_id": probe_id,
            "skill_code": "S3",
            "title": "Clean and Cast Currency String to Float",
            "instruction": "Strip the '$' symbol from the `Price` column in `df` and cast it to `float`. Assign the total sum to `result`.",
            "df": df,
            "target_column": "Price",
            "expected_scalar": expected_sum,
            "reference_solution": "df['Price'] = df['Price'].str.replace('$', '', regex=False).astype(float)\nresult = round(df['Price'].sum(), 2)",
        }

    @classmethod
    def _generate_s4_probe(cls, probe_id: str) -> Dict[str, Any]:
        """S4: GroupBy Aggregation."""
        categories = ["Electronics", "Clothing", "Groceries"]
        cats = [random.choice(categories) for _ in range(12)]
        amounts = [random.randint(10, 150) for _ in range(12)]
        df = pd.DataFrame({"Category": cats, "Amount": amounts})

        # True mean for first category present
        target_cat = cats[0]
        expected_mean = round(float(df[df["Category"] == target_cat]["Amount"].mean()), 2)

        return {
            "probe_id": probe_id,
            "skill_code": "S4",
            "title": f"Group Aggregation by Category",
            "instruction": f"Compute the mean `Amount` grouped by `Category` in `df`. Find the mean for '{target_cat}' and assign it to `result`.",
            "df": df,
            "target_column": "Amount",
            "expected_scalar": expected_mean,
            "reference_solution": f"result = round(df.groupby('Category')['Amount'].mean()['{target_cat}'], 2)",
        }

    @classmethod
    def _generate_s5_probe(cls, probe_id: str) -> Dict[str, Any]:
        """S5: Outlier Filtering via Threshold."""
        vals = [random.randint(10, 50) for _ in range(10)] + [999]  # Obvious outlier
        df = pd.DataFrame({"Value": vals})
        filtered_df = df[df["Value"] <= 100]
        expected_count = len(filtered_df)

        return {
            "probe_id": probe_id,
            "skill_code": "S5",
            "title": "Filter Anomalous Outliers",
            "instruction": "Filter `df` to remove extreme outliers where `Value > 100`. Keep only rows where `Value <= 100`.",
            "df": df,
            "target_column": "Value",
            "expected_scalar": expected_count,
            "reference_solution": "df = df[df['Value'] <= 100]",
        }

    @classmethod
    def _generate_s6_probe(cls, probe_id: str) -> Dict[str, Any]:
        """S6: Min-Max Feature Scaling."""
        vals = [float(random.randint(10, 100)) for _ in range(8)]
        v_min = min(vals)
        v_max = max(vals)
        df = pd.DataFrame({"Feature": vals})

        return {
            "probe_id": probe_id,
            "skill_code": "S6",
            "title": "Min-Max Feature Scaling",
            "instruction": "Scale `Feature` between 0 and 1 using min-max normalization: `(x - min) / (max - min)`.",
            "df": df,
            "target_column": "Feature",
            "expected_scalar": 0.0,  # New min is 0.0
            "reference_solution": "df['Feature'] = (df['Feature'] - df['Feature'].min()) / (df['Feature'].max() - df['Feature'].min())",
        }
