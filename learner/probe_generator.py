"""
Isomorphic Transfer Evaluation Probe Generator (Phase 4).
Generates dynamic, randomized, progressively scaled numerical evaluation tasks for skills S1-S6:
- Supports 3 progressive difficulty tiers (Tier 1: Foundation, Tier 2: Applied, Tier 3: Challenge)
- Tracks recently served variant keys to guarantee a fresh question on every correct answer
- Computes deterministic mathematical ground truth, tailored Level-2 faded skeletons,
  and strict validation specifications to prevent trivial shortcuts or repeated submissions.
"""

from __future__ import annotations

import random
import uuid
from typing import Any, Dict, List, Optional, Sequence
import numpy as np
import pandas as pd


DIFFICULTY_LABELS = {
    1: "Tier 1: Foundation",
    2: "Tier 2: Applied",
    3: "Tier 3: Challenge",
}


class ProbeGenerator:
    """Generates progressively harder isomorphic transfer tasks with deterministic solutions."""

    _last_variants: Dict[str, str] = {}

    @classmethod
    def recommend_difficulty(
        cls,
        autonomy_level: int = 0,
        solved_count: int = 0,
    ) -> int:
        """
        Compute target task difficulty (1=Foundation, 2=Applied, 3=Challenge)
        from current learner autonomy level and verified skill solves.
        """
        lvl = max(0, int(autonomy_level or 0))
        solved = max(0, int(solved_count or 0))
        if lvl >= 3 or solved >= 4:
            return 3
        if lvl >= 2 or solved >= 2:
            return 2
        return 1

    @classmethod
    def _pick_variant(
        cls,
        skill_code: str,
        variants: Sequence[Any],
        exclude_keys: Optional[Sequence[str]] = None,
        key_fn=None,
    ) -> Any:
        """Select a variant avoiding recent/last served keys so consecutive questions always differ."""
        excluded = set(exclude_keys or [])
        last_key = cls._last_variants.get(skill_code)
        if last_key:
            excluded.add(last_key)

        get_key = key_fn if key_fn is not None else (lambda item: str(item))
        candidates = [v for v in variants if get_key(v) not in excluded]
        if not candidates and last_key:
            candidates = [v for v in variants if get_key(v) != last_key]
        if not candidates:
            candidates = list(variants)

        chosen = random.choice(candidates)
        cls._last_variants[skill_code] = get_key(chosen)
        return chosen

    @classmethod
    def generate_probe(
        cls,
        skill_code: str = "S1",
        difficulty: Optional[int] = None,
        autonomy_level: Optional[int] = None,
        exclude_variants: Optional[Sequence[str]] = None,
        solved_count: int = 0,
    ) -> Dict[str, Any]:
        """
        Generate a self-contained randomized task for the specified skill code and difficulty tier.
        """
        skill = (skill_code or "S1").split(":")[0].strip().upper()
        if difficulty is None:
            tier = cls.recommend_difficulty(autonomy_level=autonomy_level or 0, solved_count=solved_count)
        else:
            tier = max(1, min(3, int(difficulty)))

        probe_id = f"probe_{skill}_d{tier}_{uuid.uuid4().hex[:8]}"
        excluded = list(exclude_variants or [])

        generators = {
            "S1": cls._generate_s1_probe,
            "S2": cls._generate_s2_probe,
            "S3": cls._generate_s3_probe,
            "S4": cls._generate_s4_probe,
            "S5": cls._generate_s5_probe,
            "S6": cls._generate_s6_probe,
        }
        gen_fn = generators.get(skill, cls._generate_s1_probe)
        return gen_fn(probe_id=probe_id, difficulty=tier, exclude_variants=excluded)

    # ------------------------------------------------------------------
    # S1: Missing Values Identification & Imputation
    # ------------------------------------------------------------------
    @classmethod
    def _generate_s1_probe(
        cls,
        probe_id: str,
        difficulty: int = 1,
        exclude_variants: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        if difficulty == 1:
            specs = [
                ("s1_d1_income", "IncomeUSD", "Segment", ("Retail", "Tech"), (35, 110), 2),
                ("s1_d1_age", "CustomerAge", "Region", ("North", "South"), (21, 64), 3),
                ("s1_d1_score", "ExamScore", "Cohort", ("Alpha", "Beta"), (52, 96), 2),
                ("s1_d1_latency", "ResponseMs", "Server", ("EU", "US"), (80, 290), 3),
                ("s1_d1_temp", "SensorTemp", "Zone", ("Lab1", "Lab2"), (18, 42), 2),
            ]
            v_key, col, grp_col, grp_vals, (lo, hi), n_missing = cls._pick_variant(
                "S1", specs, exclude_variants, key_fn=lambda x: x[0]
            )
            n_rows = random.randint(11, 15)
            vals: List[Optional[float]] = [float(random.randint(lo, hi)) for _ in range(n_rows)]
            missing_idx = sorted(random.sample(range(n_rows), n_missing))
            for idx in missing_idx:
                vals[idx] = None

            df = pd.DataFrame({
                "RecordID": list(range(101, 101 + n_rows)),
                col: vals,
                grp_col: [random.choice(grp_vals) for _ in range(n_rows)],
            })
            expected_df = df.copy()
            expected_df[col] = expected_df[col].fillna(expected_df[col].median())
            med = float(df[col].median())

            return {
                "probe_id": probe_id,
                "variant_key": v_key,
                "difficulty": 1,
                "difficulty_label": DIFFICULTY_LABELS[1],
                "skill_code": "S1",
                "title": f"Median Imputation on {col}",
                "instruction": (
                    f"Dataset `df` contains {n_missing} missing values in `{col}`.\n"
                    f"1. Compute the median of `{col}`.\n"
                    f"2. Fill all missing values in `{col}` with its median using `.fillna()`.\n"
                    f"3. Ensure zero `NaN` values remain in `{col}`."
                ),
                "df": df,
                "target_column": col,
                "expected_scalar": 0,
                "expected_median": round(med, 2),
                "reference_solution": f"df['{col}'] = df['{col}'].fillna(df['{col}'].median())",
                "skeleton": (
                    f"# Tier 1 Faded Skeleton (S1):\n"
                    f"col = '{col}'\n"
                    f"df[col] = df[col].fillna(df[col].___())\n"
                ),
                "validation_spec": {
                    "type": "column_close",
                    "col": col,
                    "expected_values": [round(float(x), 4) for x in expected_df[col].tolist()],
                    "require_zero_nulls": True,
                    "require_same_rows": len(df),
                },
            }

        if difficulty == 2:
            specs = [
                ("s1_d2_salary_mean", "MonthlySalary", "Department", ("Engineering", "Sales"), (3200, 8800), "mean"),
                ("s1_d2_bill_median", "InvoiceAmount", "Tier", ("Standard", "Enterprise"), (120, 640), "median"),
                ("s1_d2_rating_median", "DeliveryScore", "Warehouse", ("East", "West"), (60, 99), "median"),
                ("s1_d2_energy_mean", "PowerKWh", "Facility", ("PlantA", "PlantB"), (210, 540), "mean"),
            ]
            v_key, col, grp_col, grp_vals, (lo, hi), stat_fn = cls._pick_variant(
                "S1", specs, exclude_variants, key_fn=lambda x: x[0]
            )
            n_rows = 12
            vals_d2: List[Optional[float]] = [float(random.randint(lo, hi)) for _ in range(n_rows)]
            for idx in random.sample(range(n_rows), 3):
                vals_d2[idx] = None
            df = pd.DataFrame({
                "CaseID": list(range(201, 201 + n_rows)),
                grp_col: [grp_vals[i % 2] for i in range(n_rows)],
                col: vals_d2,
            })
            expected_df = df.copy()
            fill_val = expected_df[col].median() if stat_fn == "median" else expected_df[col].mean()
            expected_df[col] = expected_df[col].fillna(fill_val)
            expected_mean = round(float(expected_df[col].mean()), 2)

            return {
                "probe_id": probe_id,
                "variant_key": v_key,
                "difficulty": 2,
                "difficulty_label": DIFFICULTY_LABELS[2],
                "skill_code": "S1",
                "title": f"Impute `{col}` ({stat_fn.title()}) & Summarize",
                "instruction": (
                    f"1. Replace all missing values in `{col}` with the column `{stat_fn}`.\n"
                    f"2. After imputation, assign the overall mean of `{col}` rounded to 2 decimals to `result`."
                ),
                "df": df,
                "target_column": col,
                "expected_scalar": expected_mean,
                "reference_solution": (
                    f"df['{col}'] = df['{col}'].fillna(df['{col}'].{stat_fn}())\n"
                    f"result = round(float(df['{col}'].mean()), 2)"
                ),
                "skeleton": (
                    f"# Tier 2 Faded Skeleton (S1):\n"
                    f"df['{col}'] = df['{col}'].fillna(df['{col}'].___())\n"
                    f"result = round(float(df['{col}'].___()), 2)\n"
                ),
                "validation_spec": {
                    "type": "column_and_scalar",
                    "col": col,
                    "expected_values": [round(float(x), 4) for x in expected_df[col].tolist()],
                    "expected_scalar": expected_mean,
                    "require_zero_nulls": True,
                },
            }

        # Difficulty 3: Group-wise conditional median imputation + post-imputation metric
        specs_d3 = [
            ("s1_d3_grp_spend", "OrderSpend", "Segment", ("VIP", "Regular"), (180, 320), (45, 110)),
            ("s1_d3_grp_wait", "WaitMinutes", "Clinic", ("Cardio", "General"), (35, 65), (8, 22)),
            ("s1_d3_grp_yield", "BatchYield", "Line", ("HighSpeed", "Manual"), (78, 97), (52, 74)),
        ]
        v_key, col, grp_col, grp_vals, (hi_lo, hi_hi), (lo_lo, lo_hi) = cls._pick_variant(
            "S1", specs_d3, exclude_variants, key_fn=lambda x: x[0]
        )
        groups = [grp_vals[0]] * 6 + [grp_vals[1]] * 6
        vals_d3: List[Optional[float]] = (
            [float(random.randint(hi_lo, hi_hi)) for _ in range(5)]
            + [None]
            + [float(random.randint(lo_lo, lo_hi)) for _ in range(5)]
            + [None]
        )
        df = pd.DataFrame({
            "RowID": list(range(301, 313)),
            grp_col: groups,
            col: vals_d3,
        })
        expected_df = df.copy()
        expected_df[col] = expected_df[col].fillna(expected_df.groupby(grp_col)[col].transform("median"))
        expected_mean = round(float(expected_df[col].mean()), 2)

        return {
            "probe_id": probe_id,
            "variant_key": v_key,
            "difficulty": 3,
            "difficulty_label": DIFFICULTY_LABELS[3],
            "skill_code": "S1",
            "title": f"Group-Conditional Median Imputation ({grp_col} -> {col})",
            "instruction": (
                f"Groups `{grp_vals[0]}` and `{grp_vals[1]}` have different scales in `{col}`.\n"
                f"1. Impute missing `{col}` values using each `{grp_col}`'s own median (`groupby('{grp_col}')['{col}'].transform('median')`).\n"
                f"2. Assign the new overall mean of `{col}` rounded to 2 decimals to `result`."
            ),
            "df": df,
            "target_column": col,
            "expected_scalar": expected_mean,
            "reference_solution": (
                f"df['{col}'] = df['{col}'].fillna(df.groupby('{grp_col}')['{col}'].transform('median'))\n"
                f"result = round(float(df['{col}'].mean()), 2)"
            ),
            "skeleton": (
                f"# Tier 3 Challenge (Group-wise Imputation):\n"
                f"df['{col}'] = df['{col}'].fillna(df.groupby('{grp_col}')['{col}'].___('median'))\n"
                f"result = round(float(df['{col}'].___()), 2)\n"
            ),
            "validation_spec": {
                "type": "column_and_scalar",
                "col": col,
                "expected_values": [round(float(x), 4) for x in expected_df[col].tolist()],
                "expected_scalar": expected_mean,
                "require_zero_nulls": True,
            },
        }

    # ------------------------------------------------------------------
    # S2: Duplicate Detection & Deduplication
    # ------------------------------------------------------------------
    @classmethod
    def _generate_s2_probe(
        cls,
        probe_id: str,
        difficulty: int = 1,
        exclude_variants: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        if difficulty == 1:
            specs = [
                ("s2_d1_name", "Name", "Score", ["Alice", "Bob", "Charlie", "David", "Eve"]),
                ("s2_d1_email", "Email", "Clicks", ["a@x.io", "b@x.io", "c@x.io", "d@x.io", "e@x.io"]),
                ("s2_d1_sku", "ProductSKU", "Units", ["SKU-10", "SKU-22", "SKU-35", "SKU-48", "SKU-59"]),
                ("s2_d1_patient", "PatientCode", "VisitDay", ["P-101", "P-102", "P-103", "P-104", "P-105"]),
            ]
            v_key, col, metric_col, pool = cls._pick_variant(
                "S2", specs, exclude_variants, key_fn=lambda x: x[0]
            )
            unique_sample = random.sample(pool, random.randint(4, 5))
            all_keys = unique_sample + [unique_sample[0], unique_sample[1]]
            df = pd.DataFrame({
                col: all_keys,
                metric_col: [random.randint(40, 120) for _ in all_keys],
            })
            expected_df = df.drop_duplicates(subset=[col], keep="first")

            return {
                "probe_id": probe_id,
                "variant_key": v_key,
                "difficulty": 1,
                "difficulty_label": DIFFICULTY_LABELS[1],
                "skill_code": "S2",
                "title": f"Deduplicate Records by `{col}`",
                "instruction": f"Remove duplicate rows in `df` based on `{col}`, keeping the first occurrence.",
                "df": df,
                "target_column": col,
                "expected_scalar": len(expected_df),
                "reference_solution": f"df = df.drop_duplicates(subset=['{col}'], keep='first')",
                "skeleton": (
                    f"# Tier 1 Faded Skeleton (S2):\n"
                    f"df = df.___(subset=['{col}'], keep='first')\n"
                ),
                "validation_spec": {
                    "type": "dedup_subset",
                    "subset": [col],
                    "expected_rows": len(expected_df),
                    "expected_keys": expected_df[col].tolist(),
                },
            }

        if difficulty == 2:
            specs_d2 = [
                ("s2_d2_order_last", "OrderID", "TotalUSD", "UpdatedStep", ["ORD-1", "ORD-2", "ORD-3", "ORD-4", "ORD-5"]),
                ("s2_d2_student_last", "StudentID", "QuizScore", "AttemptNo", ["STU-11", "STU-12", "STU-13", "STU-14"]),
                ("s2_d2_acct_last", "AccountNo", "Balance", "Seq", ["AC-70", "AC-71", "AC-72", "AC-73", "AC-74"]),
            ]
            v_key, col, metric_col, step_col, pool = cls._pick_variant(
                "S2", specs_d2, exclude_variants, key_fn=lambda x: x[0]
            )
            rows = []
            for key in pool:
                rows.append({col: key, step_col: 1, metric_col: random.randint(20, 60)})
            for dup_key in random.sample(pool, 2):
                rows.append({col: dup_key, step_col: 2, metric_col: random.randint(70, 150)})
            df = pd.DataFrame(rows)
            expected_df = df.drop_duplicates(subset=[col], keep="last")
            expected_sum = int(expected_df[metric_col].sum())

            return {
                "probe_id": probe_id,
                "variant_key": v_key,
                "difficulty": 2,
                "difficulty_label": DIFFICULTY_LABELS[2],
                "skill_code": "S2",
                "title": f"Keep Latest Record per `{col}` (`keep='last'`)",
                "instruction": (
                    f"1. Drop duplicate `{col}` rows in `df`, keeping the latest (`keep='last'`) entry.\n"
                    f"2. Assign the sum of `{metric_col}` across the deduplicated rows to `result`."
                ),
                "df": df,
                "target_column": col,
                "expected_scalar": expected_sum,
                "reference_solution": (
                    f"df = df.drop_duplicates(subset=['{col}'], keep='last')\n"
                    f"result = int(df['{metric_col}'].sum())"
                ),
                "skeleton": (
                    f"# Tier 2 Faded Skeleton (S2):\n"
                    f"df = df.drop_duplicates(subset=['{col}'], keep='___')\n"
                    f"result = int(df['{metric_col}'].___())\n"
                ),
                "validation_spec": {
                    "type": "dedup_and_scalar",
                    "subset": [col],
                    "expected_rows": len(expected_df),
                    "expected_scalar": expected_sum,
                },
            }

        # Difficulty 3: Normalize whitespace/casing + composite/priority dedup keeping highest score
        specs_d3 = [
            ("s2_d3_norm_cust", "Customer", "Channel", "Revenue", [("  alice ", "Web"), ("ALICE", "Web"), ("Bob", "App"), ("bob ", "App"), ("Cara", "Web")]),
            ("s2_d3_norm_vendor", "Vendor", "Region", "Rating", [(" acme", "US"), ("ACME ", "US"), ("Nova", "EU"), ("nova", "EU"), ("Zenith", "APAC")]),
        ]
        v_key, col, sec_col, val_col, pairs = cls._pick_variant(
            "S2", specs_d3, exclude_variants, key_fn=lambda x: x[0]
        )
        df = pd.DataFrame({
            col: [p[0] for p in pairs],
            sec_col: [p[1] for p in pairs],
            val_col: [45, 92, 88, 30, 76],
        })
        expected_df = df.copy()
        expected_df[col] = expected_df[col].str.strip().str.lower()
        expected_df = expected_df.sort_values(val_col, ascending=False).drop_duplicates(
            subset=[col, sec_col], keep="first"
        )
        expected_sum = int(expected_df[val_col].sum())

        return {
            "probe_id": probe_id,
            "variant_key": v_key,
            "difficulty": 3,
            "difficulty_label": DIFFICULTY_LABELS[3],
            "skill_code": "S2",
            "title": f"Normalize Strings & Deduplicate Highest `{val_col}`",
            "instruction": (
                f"1. Strip whitespace and lowercase `{col}` (`df['{col}'].str.strip().str.lower()`).\n"
                f"2. Sort descending by `{val_col}` and drop duplicates on `['{col}', '{sec_col}']` keeping highest `{val_col}` (`keep='first'`).\n"
                f"3. Assign the total sum of `{val_col}` to `result`."
            ),
            "df": df,
            "target_column": col,
            "expected_scalar": expected_sum,
            "reference_solution": (
                f"df['{col}'] = df['{col}'].str.strip().str.lower()\n"
                f"df = df.sort_values('{val_col}', ascending=False).drop_duplicates(subset=['{col}', '{sec_col}'], keep='first')\n"
                f"result = int(df['{val_col}'].sum())"
            ),
            "skeleton": (
                f"# Tier 3 Challenge (Canonicalize + Priority Dedup):\n"
                f"df['{col}'] = df['{col}'].str.___().str.___()\n"
                f"df = df.sort_values('{val_col}', ascending=False).drop_duplicates(subset=['{col}', '{sec_col}'], keep='first')\n"
                f"result = int(df['{val_col}'].sum())\n"
            ),
            "validation_spec": {
                "type": "dedup_and_scalar",
                "subset": [col, sec_col],
                "expected_rows": len(expected_df),
                "expected_scalar": expected_sum,
            },
        }

    # ------------------------------------------------------------------
    # S3: Datatype Conversion & String Cleaning
    # ------------------------------------------------------------------
    @classmethod
    def _generate_s3_probe(
        cls,
        probe_id: str,
        difficulty: int = 1,
        exclude_variants: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        if difficulty == 1:
            specs = [
                ("s3_d1_usd", "Price", "$", "", "sum"),
                ("s3_d1_pct", "DiscountPct", "", "%", "mean"),
                ("s3_d1_euro", "FeeEUR", "€", "", "sum"),
                ("s3_d1_kg", "WeightKg", "", " kg", "sum"),
            ]
            v_key, col, prefix, suffix, agg = cls._pick_variant(
                "S3", specs, exclude_variants, key_fn=lambda x: x[0]
            )
            nums = [round(random.uniform(12.0, 95.0), 2) for _ in range(8)]
            raw_vals = [f"{prefix}{v:.2f}{suffix}" for v in nums]
            df = pd.DataFrame({"Item": [f"Item_{i}" for i in range(8)], col: raw_vals})
            expected_val = round(float(sum(nums) if agg == "sum" else np.mean(nums)), 2)

            if prefix and suffix:
                clean_expr = f"df['{col}'].str.replace('{prefix}', '', regex=False).str.replace('{suffix}', '', regex=False).astype(float)"
            else:
                tok = prefix or suffix
                clean_expr = f"df['{col}'].str.replace('{tok}', '', regex=False).astype(float)"

            return {
                "probe_id": probe_id,
                "variant_key": v_key,
                "difficulty": 1,
                "difficulty_label": DIFFICULTY_LABELS[1],
                "skill_code": "S3",
                "title": f"Clean `{col}` Strings & Cast to Float",
                "instruction": (
                    f"Remove `'{prefix or suffix}'` from `{col}`, cast it to `float`, "
                    f"and assign the rounded `{agg}` (`round(..., 2)`) to `result`."
                ),
                "df": df,
                "target_column": col,
                "expected_scalar": expected_val,
                "reference_solution": f"df['{col}'] = {clean_expr}\nresult = round(float(df['{col}'].{agg}()), 2)",
                "skeleton": (
                    f"# Tier 1 Faded Skeleton (S3):\n"
                    f"df['{col}'] = df['{col}'].str.replace('{prefix or suffix}', '', regex=False).___(float)\n"
                    f"result = round(float(df['{col}'].___()), 2)\n"
                ),
                "validation_spec": {
                    "type": "scalar_result",
                    "col": col,
                    "expected": expected_val,
                    "require_numeric": True,
                },
            }

        if difficulty == 2:
            specs_d2 = [
                ("s3_d2_comma_usd", "Revenue", "$", ",", "USD "),
                ("s3_d2_space_eur", "Budget", "€", ",", " "),
                ("s3_d2_comma_units", "Shipments", "", ",", " units"),
            ]
            v_key, col, sym, comma, extra = cls._pick_variant(
                "S3", specs_d2, exclude_variants, key_fn=lambda x: x[0]
            )
            nums = [round(random.uniform(1100.0, 4800.0), 2) for _ in range(6)]
            raw_vals = [f"{extra}{sym}{v:,.2f}".strip() if extra != " units" else f"{v:,.2f}{extra}" for v in nums]
            df = pd.DataFrame({"Batch": [f"B{i+1}" for i in range(6)], col: raw_vals})
            expected_mean = round(float(np.mean(nums)), 2)

            chain = f"df['{col}']"
            if sym:
                chain += f".str.replace('{sym}', '', regex=False)"
            if comma:
                chain += f".str.replace('{comma}', '', regex=False)"
            if extra.strip():
                chain += f".str.replace('{extra.strip()}', '', regex=False)"
            chain += ".str.strip().astype(float)"

            return {
                "probe_id": probe_id,
                "variant_key": v_key,
                "difficulty": 2,
                "difficulty_label": DIFFICULTY_LABELS[2],
                "skill_code": "S3",
                "title": f"Multi-Token Cleanup & Numeric Cast on `{col}`",
                "instruction": (
                    f"Column `{col}` mixes formatting characters (`{sym or ''}`, commas `,`, `{extra.strip()}`).\n"
                    f"1. Strip all non-numeric tokens/whitespace and cast `{col}` to `float`.\n"
                    f"2. Assign the mean of `{col}` rounded to 2 decimals to `result`."
                ),
                "df": df,
                "target_column": col,
                "expected_scalar": expected_mean,
                "reference_solution": f"df['{col}'] = {chain}\nresult = round(float(df['{col}'].mean()), 2)",
                "skeleton": (
                    f"# Tier 2 Faded Skeleton (S3):\n"
                    f"df['{col}'] = df['{col}'].str.replace(',', '', regex=False)  # also remove '{sym or extra.strip()}'\n"
                    f"result = round(float(df['{col}'].astype(float).___()), 2)\n"
                ),
                "validation_spec": {
                    "type": "scalar_result",
                    "col": col,
                    "expected": expected_mean,
                    "require_numeric": True,
                },
            }

        # Difficulty 3: Mixed currency + invalid sentinels ('N/A', 'TBD', '--') with pd.to_numeric(..., errors='coerce')
        specs_d3 = [
            ("s3_d3_coerce_rev", "NetSales", ["$1,250.50", "N/A", "$840.25", "--", "$2,100.00", "TBD", "$610.75"]),
            ("s3_d3_coerce_cost", "CloudCost", ["$420.00", "TBD", "$1,050.80", "N/A", "$315.40", "--", "$890.20"]),
        ]
        v_key, col, sample_pool = cls._pick_variant("S3", specs_d3, exclude_variants, key_fn=lambda x: x[0])
        jitter = random.randint(10, 80)
        # Add small random variation to numeric entries
        clean_vals = []
        raw_d3 = []
        for s in sample_pool:
            if s.startswith("$"):
                base = float(s.replace("$", "").replace(",", "")) + jitter
                clean_vals.append(base)
                raw_d3.append(f"${base:,.2f}")
            else:
                raw_d3.append(s)
        df = pd.DataFrame({"Entry": [f"E{i+1}" for i in range(len(raw_d3))], col: raw_d3})
        expected_sum = round(float(sum(clean_vals)), 2)

        return {
            "probe_id": probe_id,
            "variant_key": v_key,
            "difficulty": 3,
            "difficulty_label": DIFFICULTY_LABELS[3],
            "skill_code": "S3",
            "title": f"Coerce Corrupted Currency Strings (`{col}`)",
            "instruction": (
                f"`{col}` mixes formatted `$` amounts with invalid tokens (`N/A`, `TBD`, `--`).\n"
                f"1. Remove `$` and `,`, then convert `{col}` using `pd.to_numeric(..., errors='coerce')`.\n"
                f"2. Assign the sum of valid numeric values rounded to 2 decimals to `result`."
            ),
            "df": df,
            "target_column": col,
            "expected_scalar": expected_sum,
            "reference_solution": (
                f"cleaned = df['{col}'].str.replace('$', '', regex=False).str.replace(',', '', regex=False)\n"
                f"df['{col}'] = pd.to_numeric(cleaned, errors='coerce')\n"
                f"result = round(float(df['{col}'].sum()), 2)"
            ),
            "skeleton": (
                f"# Tier 3 Challenge (Regex/Token Clean + Coerce):\n"
                f"cleaned = df['{col}'].str.replace('$', '', regex=False).str.replace(',', '', regex=False)\n"
                f"df['{col}'] = pd.to_numeric(cleaned, errors='___')\n"
                f"result = round(float(df['{col}'].sum()), 2)\n"
            ),
            "validation_spec": {
                "type": "scalar_result",
                "col": col,
                "expected": expected_sum,
                "require_numeric": True,
            },
        }

    # ------------------------------------------------------------------
    # S4: GroupBy & Aggregation
    # ------------------------------------------------------------------
    @classmethod
    def _generate_s4_probe(
        cls,
        probe_id: str,
        difficulty: int = 1,
        exclude_variants: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        if difficulty == 1:
            specs = [
                ("s4_d1_cat_amt", "Category", "Amount", ["Electronics", "Clothing", "Groceries"], "mean"),
                ("s4_d1_reg_rev", "Region", "Revenue", ["North", "South", "West"], "sum"),
                ("s4_d1_dept_sal", "Department", "Bonus", ["Sales", "R&D", "Support"], "median"),
                ("s4_d1_tier_min", "PlanTier", "UsageMin", ["Free", "Pro", "Team"], "max"),
            ]
            v_key, grp_col, val_col, cats_pool, agg = cls._pick_variant(
                "S4", specs, exclude_variants, key_fn=lambda x: x[0]
            )
            cats = [cats_pool[i % len(cats_pool)] for i in range(12)]
            random.shuffle(cats)
            vals = [random.randint(15, 160) for _ in range(12)]
            df = pd.DataFrame({grp_col: cats, val_col: vals})
            target_cat = random.choice(cats_pool)
            grouped_series = getattr(df.groupby(grp_col)[val_col], agg)()
            expected_val = round(float(grouped_series[target_cat]), 2)

            return {
                "probe_id": probe_id,
                "variant_key": v_key,
                "difficulty": 1,
                "difficulty_label": DIFFICULTY_LABELS[1],
                "skill_code": "S4",
                "title": f"GroupBy `{agg.title()}` by `{grp_col}`",
                "instruction": (
                    f"Group `df` by `{grp_col}`, compute the `{agg}` of `{val_col}`, "
                    f"and assign the rounded value (`round(..., 2)`) for `'{target_cat}'` to `result`."
                ),
                "df": df,
                "target_column": val_col,
                "expected_scalar": expected_val,
                "reference_solution": f"result = round(float(df.groupby('{grp_col}')['{val_col}'].{agg}()['{target_cat}']), 2)",
                "skeleton": (
                    f"# Tier 1 Faded Skeleton (S4):\n"
                    f"grouped = df.___('{grp_col}')['{val_col}'].___()\n"
                    f"result = round(float(grouped['{target_cat}']), 2)\n"
                ),
                "validation_spec": {"type": "scalar_result", "col": val_col, "expected": expected_val},
            }

        if difficulty == 2:
            specs_d2 = [
                ("s4_d2_spread_reg", "Region", "Margin", ["EMEA", "NA", "APAC"]),
                ("s4_d2_spread_chan", "Channel", "OrderVal", ["Web", "Mobile", "Partner"]),
                ("s4_d2_spread_team", "Squad", "StoryPts", ["Core", "AI", "Data"]),
            ]
            v_key, grp_col, val_col, pool = cls._pick_variant("S4", specs_d2, exclude_variants, key_fn=lambda x: x[0])
            cats = [pool[i % 3] for i in range(12)]
            vals = [random.randint(25, 220) for _ in range(12)]
            df = pd.DataFrame({grp_col: cats, val_col: vals})
            means = df.groupby(grp_col)[val_col].mean()
            expected_spread = round(float(means.max() - means.min()), 2)

            return {
                "probe_id": probe_id,
                "variant_key": v_key,
                "difficulty": 2,
                "difficulty_label": DIFFICULTY_LABELS[2],
                "skill_code": "S4",
                "title": f"Group Mean Range Across `{grp_col}`",
                "instruction": (
                    f"1. Compute the mean `{val_col}` per `{grp_col}`.\n"
                    f"2. Calculate the difference between the highest group mean and lowest group mean, rounded to 2 decimals, and assign it to `result`."
                ),
                "df": df,
                "target_column": val_col,
                "expected_scalar": expected_spread,
                "reference_solution": (
                    f"means = df.groupby('{grp_col}')['{val_col}'].mean()\n"
                    f"result = round(float(means.max() - means.min()), 2)"
                ),
                "skeleton": (
                    f"# Tier 2 Faded Skeleton (S4):\n"
                    f"means = df.groupby('{grp_col}')['{val_col}'].___()\n"
                    f"result = round(float(means.___() - means.___()), 2)\n"
                ),
                "validation_spec": {"type": "scalar_result", "col": val_col, "expected": expected_spread},
            }

        # Difficulty 3: Pre-filter valid rows + group aggregate
        specs_d3 = [
            ("s4_d3_filter_paid", "Status", "Paid", "Channel", ["Direct", "Partner", "Ads"], "NetTotal"),
            ("s4_d3_filter_active", "State", "Active", "Tier", ["Bronze", "Silver", "Gold"], "Spend"),
        ]
        v_key, status_col, valid_flag, grp_col, grp_vals, val_col = cls._pick_variant(
            "S4", specs_d3, exclude_variants, key_fn=lambda x: x[0]
        )
        rows = []
        for i in range(14):
            rows.append({
                status_col: valid_flag if i % 4 != 0 else "Cancelled",
                grp_col: grp_vals[i % len(grp_vals)],
                val_col: random.randint(40, 260),
            })
        df = pd.DataFrame(rows)
        valid_df = df[df[status_col] == valid_flag]
        target_grp = valid_df[grp_col].iloc[0]
        expected_sum = round(float(valid_df.groupby(grp_col)[val_col].sum()[target_grp]), 2)

        return {
            "probe_id": probe_id,
            "variant_key": v_key,
            "difficulty": 3,
            "difficulty_label": DIFFICULTY_LABELS[3],
            "skill_code": "S4",
            "title": f"Filtered GroupBy Sum (`{status_col} == '{valid_flag}'`)",
            "instruction": (
                f"1. Filter rows where `{status_col} == '{valid_flag}'`.\n"
                f"2. Group by `{grp_col}`, sum `{val_col}`, and assign the sum for `'{target_grp}'` rounded to 2 decimals to `result`."
            ),
            "df": df,
            "target_column": val_col,
            "expected_scalar": expected_sum,
            "reference_solution": (
                f"valid = df[df['{status_col}'] == '{valid_flag}']\n"
                f"result = round(float(valid.groupby('{grp_col}')['{val_col}'].sum()['{target_grp}']), 2)"
            ),
            "skeleton": (
                f"# Tier 3 Challenge (Filter + GroupBy):\n"
                f"valid = df[df['{status_col}'] == '{valid_flag}']\n"
                f"result = round(float(valid.groupby('{grp_col}')['{val_col}'].___()['{target_grp}']), 2)\n"
            ),
            "validation_spec": {"type": "scalar_result", "col": val_col, "expected": expected_sum},
        }

    # ------------------------------------------------------------------
    # S5: Outlier Detection & Filtering
    # ------------------------------------------------------------------
    @classmethod
    def _generate_s5_probe(
        cls,
        probe_id: str,
        difficulty: int = 1,
        exclude_variants: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        if difficulty == 1:
            specs = [
                ("s5_d1_val", "Value", 10, 55, 100, [850, 999]),
                ("s5_d1_lat", "LatencyMs", 20, 120, 250, [2400, 3100]),
                ("s5_d1_qty", "OrderQty", 1, 15, 30, [450]),
                ("s5_d1_temp", "CoreTempC", 32, 68, 85, [195, 220]),
            ]
            v_key, col, lo, hi, thresh, spikes = cls._pick_variant(
                "S5", specs, exclude_variants, key_fn=lambda x: x[0]
            )
            vals = [random.randint(lo, hi) for _ in range(10)] + list(spikes)
            random.shuffle(vals)
            df = pd.DataFrame({"ObsID": list(range(1, len(vals) + 1)), col: vals})
            expected_df = df[df[col] <= thresh]

            return {
                "probe_id": probe_id,
                "variant_key": v_key,
                "difficulty": 1,
                "difficulty_label": DIFFICULTY_LABELS[1],
                "skill_code": "S5",
                "title": f"Threshold Outlier Filter on `{col}`",
                "instruction": f"Filter `df` to keep only non-anomalous rows where `{col} <= {thresh}`.",
                "df": df,
                "target_column": col,
                "expected_scalar": len(expected_df),
                "reference_solution": f"df = df[df['{col}'] <= {thresh}]",
                "skeleton": (
                    f"# Tier 1 Faded Skeleton (S5):\n"
                    f"df = df[df['{col}'] ___ {thresh}]\n"
                ),
                "validation_spec": {
                    "type": "filter_bounds",
                    "col": col,
                    "expected_rows": len(expected_df),
                    "max_val": thresh,
                },
            }

        if difficulty == 2:
            specs_d2 = [
                ("s5_d2_bpm", "HeartRateBPM", 55, 110, 45, 150, [-12, 240, 290]),
                ("s5_d2_volt", "VoltageV", 215, 235, 200, 250, [15, 480]),
                ("s5_d2_ph", "SensorScore", 35, 75, 20, 90, [-5, 165, 210]),
            ]
            v_key, col, n_lo, n_hi, lo_b, hi_b, spikes = cls._pick_variant(
                "S5", specs_d2, exclude_variants, key_fn=lambda x: x[0]
            )
            vals = [random.randint(n_lo, n_hi) for _ in range(10)] + list(spikes)
            random.shuffle(vals)
            df = pd.DataFrame({"ReadingID": list(range(1, len(vals) + 1)), col: vals})
            expected_df = df[(df[col] >= lo_b) & (df[col] <= hi_b)]

            return {
                "probe_id": probe_id,
                "variant_key": v_key,
                "difficulty": 2,
                "difficulty_label": DIFFICULTY_LABELS[2],
                "skill_code": "S5",
                "title": f"Two-Sided Range Outlier Filter on `{col}`",
                "instruction": (
                    f"Filter `df` to remove both low and high sensor spikes outside the valid band "
                    f"[{lo_b}, {hi_b}] (`({lo_b} <= df['{col}']) & (df['{col}'] <= {hi_b})`)."
                ),
                "df": df,
                "target_column": col,
                "expected_scalar": len(expected_df),
                "reference_solution": f"df = df[(df['{col}'] >= {lo_b}) & (df['{col}'] <= {hi_b})]",
                "skeleton": (
                    f"# Tier 2 Faded Skeleton (S5):\n"
                    f"df = df[(df['{col}'] ___ {lo_b}) & (df['{col}'] ___ {hi_b})]\n"
                ),
                "validation_spec": {
                    "type": "filter_bounds",
                    "col": col,
                    "expected_rows": len(expected_df),
                    "min_val": lo_b,
                    "max_val": hi_b,
                },
            }

        # Difficulty 3: 1.5*IQR fence removal + post-filter mean result
        specs_d3 = [
            ("s5_d3_iqr_cost", "ShippingCost", [22, 24, 25, 26, 27, 28, 29, 30, 31, 33, 185]),
            ("s5_d3_iqr_resp", "ApiTimeMs", [110, 114, 118, 120, 122, 125, 128, 130, 132, 136, -90, 520]),
        ]
        v_key, col, base_vals = cls._pick_variant("S5", specs_d3, exclude_variants, key_fn=lambda x: x[0])
        shift = random.randint(0, 12)
        vals = [v + shift for v in base_vals]
        df = pd.DataFrame({"SampleID": list(range(1, len(vals) + 1)), col: vals})

        q1 = df[col].quantile(0.25)
        q3 = df[col].quantile(0.75)
        iqr = q3 - q1
        low_f = float(q1 - 1.5 * iqr)
        high_f = float(q3 + 1.5 * iqr)
        expected_df = df[(df[col] >= low_f) & (df[col] <= high_f)]
        expected_mean = round(float(expected_df[col].mean()), 2)

        return {
            "probe_id": probe_id,
            "variant_key": v_key,
            "difficulty": 3,
            "difficulty_label": DIFFICULTY_LABELS[3],
            "skill_code": "S5",
            "title": f"IQR Fence Outlier Removal (`{col}`)",
            "instruction": (
                f"1. Compute `q1 = df['{col}'].quantile(0.25)`, `q3 = df['{col}'].quantile(0.75)`, and `iqr = q3 - q1`.\n"
                f"2. Filter `df` to keep rows within `[q1 - 1.5 * iqr, q3 + 1.5 * iqr]`.\n"
                f"3. Assign the cleaned mean `round(float(df['{col}'].mean()), 2)` to `result`."
            ),
            "df": df,
            "target_column": col,
            "expected_scalar": expected_mean,
            "reference_solution": (
                f"q1 = df['{col}'].quantile(0.25)\n"
                f"q3 = df['{col}'].quantile(0.75)\n"
                f"iqr = q3 - q1\n"
                f"df = df[(df['{col}'] >= q1 - 1.5 * iqr) & (df['{col}'] <= q3 + 1.5 * iqr)]\n"
                f"result = round(float(df['{col}'].mean()), 2)"
            ),
            "skeleton": (
                f"# Tier 3 Challenge (Tukey 1.5x IQR Filter):\n"
                f"q1, q3 = df['{col}'].quantile(0.25), df['{col}'].quantile(0.75)\n"
                f"iqr = q3 - q1\n"
                f"df = df[(df['{col}'] >= q1 - 1.5 * iqr) & (df['{col}'] <= q3 + 1.5 * iqr)]\n"
                f"result = round(float(df['{col}'].___()), 2)\n"
            ),
            "validation_spec": {
                "type": "filter_and_scalar",
                "col": col,
                "expected_rows": len(expected_df),
                "expected_scalar": expected_mean,
                "min_val": low_f,
                "max_val": high_f,
            },
        }

    # ------------------------------------------------------------------
    # S6: Feature Scaling & Normalization
    # ------------------------------------------------------------------
    @classmethod
    def _generate_s6_probe(
        cls,
        probe_id: str,
        difficulty: int = 1,
        exclude_variants: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        if difficulty == 1:
            specs = [
                ("s6_d1_feat", "Feature", 10, 100),
                ("s6_d1_area", "FloorArea", 400, 2800),
                ("s6_d1_speed", "BandwidthMbps", 25, 450),
                ("s6_d1_credit", "CreditPoints", 300, 850),
            ]
            v_key, col, lo, hi = cls._pick_variant("S6", specs, exclude_variants, key_fn=lambda x: x[0])
            vals = sorted([float(random.randint(lo, hi)) for _ in range(7)])
            # Ensure non-zero range
            if vals[-1] == vals[0]:
                vals[-1] += 10.0
            random.shuffle(vals)
            df = pd.DataFrame({col: vals})
            scaled = (df[col] - df[col].min()) / (df[col].max() - df[col].min())

            return {
                "probe_id": probe_id,
                "variant_key": v_key,
                "difficulty": 1,
                "difficulty_label": DIFFICULTY_LABELS[1],
                "skill_code": "S6",
                "title": f"Min-Max Normalize `{col}` to [0, 1]",
                "instruction": f"Scale `{col}` in `df` between `0` and `1` using `(x - min) / (max - min)`.",
                "df": df,
                "target_column": col,
                "expected_scalar": 0.0,
                "reference_solution": f"df['{col}'] = (df['{col}'] - df['{col}'].min()) / (df['{col}'].max() - df['{col}'].min())",
                "skeleton": (
                    f"# Tier 1 Faded Skeleton (S6):\n"
                    f"df['{col}'] = (df['{col}'] - df['{col}'].___()) / (df['{col}'].___() - df['{col}'].min())\n"
                ),
                "validation_spec": {
                    "type": "column_close",
                    "col": col,
                    "expected_values": [round(float(x), 4) for x in scaled.tolist()],
                    "require_same_rows": len(df),
                },
            }

        if difficulty == 2:
            specs_d2 = [
                ("s6_d2_zscore_lat", "ResponseSec"),
                ("s6_d2_zscore_spend", "AnnualSpend"),
                ("s6_d2_zscore_eng", "EnergyIndex"),
            ]
            v_key, col = cls._pick_variant("S6", specs_d2, exclude_variants, key_fn=lambda x: x[0])
            vals = [float(random.randint(15, 180)) for _ in range(8)]
            if max(vals) == min(vals):
                vals[0] += 12.0
            df = pd.DataFrame({"Unit": [f"U{i+1}" for i in range(8)], col: vals})
            z_series = (df[col] - df[col].mean()) / df[col].std()
            expected_max_z = round(float(z_series.max()), 2)

            return {
                "probe_id": probe_id,
                "variant_key": v_key,
                "difficulty": 2,
                "difficulty_label": DIFFICULTY_LABELS[2],
                "skill_code": "S6",
                "title": f"Z-Score Standardization on `{col}`",
                "instruction": (
                    f"1. Standardize `{col}` using `(df['{col}'] - df['{col}'].mean()) / df['{col}'].std()`.\n"
                    f"2. Assign the maximum standardized Z-score (`round(float(df['{col}'].max()), 2)`) to `result`."
                ),
                "df": df,
                "target_column": col,
                "expected_scalar": expected_max_z,
                "reference_solution": (
                    f"df['{col}'] = (df['{col}'] - df['{col}'].mean()) / df['{col}'].std()\n"
                    f"result = round(float(df['{col}'].max()), 2)"
                ),
                "skeleton": (
                    f"# Tier 2 Faded Skeleton (Z-Score):\n"
                    f"df['{col}'] = (df['{col}'] - df['{col}'].___()) / df['{col}'].___()\n"
                    f"result = round(float(df['{col}'].max()), 2)\n"
                ),
                "validation_spec": {
                    "type": "column_and_scalar",
                    "col": col,
                    "expected_values": [round(float(x), 4) for x in z_series.tolist()],
                    "expected_scalar": expected_max_z,
                },
            }

        # Difficulty 3: Custom range scaling [lo_t, hi_t] + scaled mean verification
        specs_d3 = [
            ("s6_d3_range_100", "RawMetric", 0.0, 100.0),
            ("s6_d3_range_neg", "SignalAmp", -1.0, 1.0),
        ]
        v_key, col, r_lo, r_hi = cls._pick_variant("S6", specs_d3, exclude_variants, key_fn=lambda x: x[0])
        vals = [float(random.randint(25, 240)) for _ in range(8)]
        if max(vals) == min(vals):
            vals[0] += 15.0
        df = pd.DataFrame({"Sample": [f"S{i+1}" for i in range(8)], col: vals})
        norm01 = (df[col] - df[col].min()) / (df[col].max() - df[col].min())
        scaled_custom = r_lo + norm01 * (r_hi - r_lo)
        expected_mean = round(float(scaled_custom.mean()), 2)

        return {
            "probe_id": probe_id,
            "variant_key": v_key,
            "difficulty": 3,
            "difficulty_label": DIFFICULTY_LABELS[3],
            "skill_code": "S6",
            "title": f"Rescale `{col}` to Custom Range [{int(r_lo)}, {int(r_hi)}]",
            "instruction": (
                f"1. Min-Max rescale `{col}` into the custom interval `[{int(r_lo)}, {int(r_hi)}]`: "
                f"`{int(r_lo)} + ((x - min) / (max - min)) * {int(r_hi - r_lo)}`.\n"
                f"2. Assign the mean of the rescaled `{col}` rounded to 2 decimals to `result`."
            ),
            "df": df,
            "target_column": col,
            "expected_scalar": expected_mean,
            "reference_solution": (
                f"norm = (df['{col}'] - df['{col}'].min()) / (df['{col}'].max() - df['{col}'].min())\n"
                f"df['{col}'] = {r_lo} + norm * {r_hi - r_lo}\n"
                f"result = round(float(df['{col}'].mean()), 2)"
            ),
            "skeleton": (
                f"# Tier 3 Challenge (Custom Interval Scaling):\n"
                f"norm = (df['{col}'] - df['{col}'].min()) / (df['{col}'].___() - df['{col}'].min())\n"
                f"df['{col}'] = {r_lo} + norm * {r_hi - r_lo}\n"
                f"result = round(float(df['{col}'].mean()), 2)\n"
            ),
            "validation_spec": {
                "type": "column_and_scalar",
                "col": col,
                "expected_values": [round(float(x), 4) for x in scaled_custom.tolist()],
                "expected_scalar": expected_mean,
            },
        }

    # ------------------------------------------------------------------
    # Dynamic Tasks Grounded Directly in User-Uploaded Datasets (S1-S6)
    # ------------------------------------------------------------------
    @classmethod
    def generate_probe_from_dataframe(
        cls,
        df: pd.DataFrame,
        skill_code: str = "S1",
        dataset_name: str = "Uploaded Dataset",
        dataset_id: Optional[Any] = None,
        autonomy_level: int = 0,
        solved_count: int = 0,
        exclude_variants: Optional[Sequence[str]] = None,
        revision: int = 0,
    ) -> Dict[str, Any]:
        """
        Build a verified, concrete S1-S6 analytical task grounded directly in
        the user's active uploaded DataFrame (supports both small & large CSV/Excel datasets).
        """
        skill = (skill_code or "S1").split(":")[0].strip().upper()
        tier = cls.recommend_difficulty(autonomy_level=autonomy_level, solved_count=solved_count)
        diff_label = DIFFICULTY_LABELS[tier]
        ds_label = dataset_name or "Uploaded Dataset"
        work_df = df.copy()
        cols = [str(c) for c in work_df.columns]
        numeric_cols = [c for c in cols if pd.api.types.is_numeric_dtype(work_df[c])]
        non_id_numeric = [
            c for c in numeric_cols
            if not any(tok in c.lower() for tok in ("id", "code", "zip", "index"))
            and work_df[c].dropna().shape[0] > 0
        ]
        preferred_numeric = non_id_numeric or [c for c in numeric_cols if work_df[c].dropna().shape[0] > 0] or numeric_cols
        categorical_cols = [c for c in cols if not pd.api.types.is_numeric_dtype(work_df[c])]
        excluded = set(exclude_variants or [])
        last_variant = list(exclude_variants)[-1] if exclude_variants else None

        def _pick_col(candidates: List[str], prefix: str) -> str:
            unseen = [c for c in candidates if f"{prefix}_{c}" not in excluded]
            return (unseen or candidates)[0]

        def _pick_from_pool(candidates: List[Dict[str, Any]]) -> Dict[str, Any]:
            """Pick the first unseen variant from candidates, falling back without repeating last_variant."""
            for item in candidates:
                if item.get("variant_key") not in excluded:
                    return item
            for item in candidates:
                if item.get("variant_key") != last_variant:
                    return item
            return candidates[0]

        probe_id = f"custom_ds_{dataset_id or 'mem'}_r{revision}_{skill}_d{tier}_{uuid.uuid4().hex[:6]}"
        n_rows, n_cols = work_df.shape

        # ---------------- S1: Missing Values ----------------
        if skill == "S1":
            null_cols = [c for c in cols if int(work_df[c].isna().sum()) > 0]
            null_num = [c for c in null_cols if c in numeric_cols]
            ordered_nulls = null_num + [c for c in null_cols if c not in null_num]

            if ordered_nulls:
                col = _pick_col(ordered_nulls, "custom_s1")
                n_miss = int(work_df[col].isna().sum())
                expected_df = work_df.copy()

                if col in numeric_cols:
                    med_val = float(work_df[col].median())
                    expected_df[col] = expected_df[col].fillna(med_val)
                    return {
                        "probe_id": probe_id,
                        "variant_key": f"custom_s1_{col}",
                        "difficulty": tier,
                        "difficulty_label": diff_label,
                        "skill_code": "S1",
                        "is_custom_dataset": True,
                        "dataset_name": ds_label,
                        "title": f"[{ds_label}] Impute Missing Values in `{col}`",
                        "instruction": (
                            f"Your uploaded dataset `df` ({n_rows:,} rows x {n_cols} cols) has `{n_miss:,}` missing value(s) in `{col}`.\n"
                            f"1. Impute all missing values in `{col}` using the column median `.fillna(df['{col}'].median())`.\n"
                            f"2. Assign back to `df['{col}']` so zero `NaN` values remain."
                        ),
                        "df": work_df,
                        "target_column": col,
                        "expected_scalar": 0,
                        "reference_solution": f"df['{col}'] = df['{col}'].fillna(df['{col}'].median())",
                        "skeleton": f"df['{col}'] = df['{col}'].___(df['{col}'].___())\n",
                        "validation_spec": {
                            "type": "column_close",
                            "col": col,
                            "expected_values": expected_df[col].tolist(),
                            "require_zero_nulls": True,
                            "require_same_rows": n_rows,
                        },
                    }

                mode_series = work_df[col].dropna().mode()
                fill_val = mode_series.iloc[0] if not mode_series.empty else "Unknown"
                expected_df[col] = expected_df[col].fillna(fill_val)
                return {
                    "probe_id": probe_id,
                    "variant_key": f"custom_s1_{col}",
                    "difficulty": tier,
                    "difficulty_label": diff_label,
                    "skill_code": "S1",
                    "is_custom_dataset": True,
                    "dataset_name": ds_label,
                    "title": f"[{ds_label}] Impute Categorical Nulls in `{col}`",
                    "instruction": (
                        f"Your uploaded dataset `df` ({n_rows:,} rows x {n_cols} cols) has `{n_miss:,}` missing value(s) in `{col}`.\n"
                        f"1. Fill missing entries in `{col}` using its mode `df['{col}'].mode()[0]`.\n"
                        f"2. Assign back to `df['{col}']` so zero `NaN` values remain."
                    ),
                    "df": work_df,
                    "target_column": col,
                    "expected_scalar": 0,
                    "reference_solution": f"df['{col}'] = df['{col}'].fillna(df['{col}'].mode()[0])",
                    "skeleton": f"df['{col}'] = df['{col}'].fillna(df['{col}'].___()[0])\n",
                    "validation_spec": {
                        "type": "column_close",
                        "col": col,
                        "expected_values": expected_df[col].tolist(),
                        "require_zero_nulls": True,
                        "require_same_rows": n_rows,
                    },
                }

            s1_pool: List[Dict[str, Any]] = []
            audit_cols = preferred_numeric + [c for c in cols if c not in preferred_numeric]
            for c in audit_cols:
                s1_pool.append({
                    "probe_id": probe_id,
                    "variant_key": f"custom_s1_audit_{c}",
                    "difficulty": tier,
                    "difficulty_label": diff_label,
                    "skill_code": "S1",
                    "is_custom_dataset": True,
                    "dataset_name": ds_label,
                    "title": f"[{ds_label}] Audit Missing Values in `{c}`",
                    "instruction": (
                        f"Uploaded dataset `df` ({n_rows:,} rows x {n_cols} cols) currently has 0 missing values in `{c}`.\n"
                        f"Verify the missing count in `{c}` by assigning `int(df['{c}'].isna().sum())` to `result`."
                    ),
                    "df": work_df,
                    "target_column": c,
                    "expected_scalar": 0,
                    "reference_solution": f"result = int(df['{c}'].isna().sum())",
                    "skeleton": f"result = int(df['{c}'].___().sum())\n",
                    "validation_spec": {"type": "scalar_result", "col": c, "expected": 0},
                })
            total_nulls = int(work_df.isna().sum().sum())
            s1_pool.append({
                "probe_id": probe_id,
                "variant_key": "custom_s1_total_nulls",
                "difficulty": tier,
                "difficulty_label": diff_label,
                "skill_code": "S1",
                "is_custom_dataset": True,
                "dataset_name": ds_label,
                "title": f"[{ds_label}] Total Missing Cells Across Entire Dataset",
                "instruction": (
                    f"Audit all `{n_cols}` columns simultaneously in `df`.\n"
                    f"Compute total null cells across the dataset and assign `int(df.isna().sum().sum())` to `result`."
                ),
                "df": work_df,
                "target_column": audit_cols[0],
                "expected_scalar": total_nulls,
                "reference_solution": "result = int(df.isna().sum().sum())",
                "skeleton": "result = int(df.isna().___().sum())\n",
                "validation_spec": {"type": "scalar_result", "col": audit_cols[0], "expected": total_nulls},
            })
            complete_rows = int(work_df.dropna().shape[0])
            s1_pool.append({
                "probe_id": probe_id,
                "variant_key": "custom_s1_complete_rows",
                "difficulty": tier,
                "difficulty_label": diff_label,
                "skill_code": "S1",
                "is_custom_dataset": True,
                "dataset_name": ds_label,
                "title": f"[{ds_label}] Verify Complete Non-Null Row Count",
                "instruction": (
                    f"Check data completeness on `{ds_label}` ({n_rows:,} rows):\n"
                    f"Count rows with zero nulls via `int(len(df.dropna()))` and assign to `result`."
                ),
                "df": work_df,
                "target_column": audit_cols[0],
                "expected_scalar": complete_rows,
                "reference_solution": "result = int(len(df.dropna()))",
                "skeleton": "result = int(len(df.___()))\n",
                "validation_spec": {"type": "scalar_result", "col": audit_cols[0], "expected": complete_rows},
            })
            c0 = audit_cols[0]
            non_null_c0 = int(work_df[c0].notna().sum())
            s1_pool.append({
                "probe_id": probe_id,
                "variant_key": f"custom_s1_notnull_{c0}",
                "difficulty": tier,
                "difficulty_label": diff_label,
                "skill_code": "S1",
                "is_custom_dataset": True,
                "dataset_name": ds_label,
                "title": f"[{ds_label}] Count Valid Non-Null Entries in `{c0}`",
                "instruction": (
                    f"Verify non-missing records in column `{c0}`:\n"
                    f"Assign `int(df['{c0}'].notna().sum())` to `result`."
                ),
                "df": work_df,
                "target_column": c0,
                "expected_scalar": non_null_c0,
                "reference_solution": f"result = int(df['{c0}'].notna().sum())",
                "skeleton": f"result = int(df['{c0}'].___().sum())\n",
                "validation_spec": {"type": "scalar_result", "col": c0, "expected": non_null_c0},
            })
            return _pick_from_pool(s1_pool)

        # ---------------- S2: Duplicates ----------------
        if skill == "S2":
            exact_dups = int(work_df.duplicated().sum())
            if exact_dups > 0:
                expected_df = work_df.drop_duplicates()
                col = cols[0]
                return {
                    "probe_id": probe_id,
                    "variant_key": f"custom_s2_exact_{len(expected_df)}",
                    "difficulty": tier,
                    "difficulty_label": diff_label,
                    "skill_code": "S2",
                    "is_custom_dataset": True,
                    "dataset_name": ds_label,
                    "title": f"[{ds_label}] Remove {exact_dups:,} Exact Duplicate Rows",
                    "instruction": (
                        f"Your uploaded dataset `df` ({n_rows:,} rows) contains `{exact_dups:,}` exact duplicate row(s).\n"
                        f"Remove exact duplicates from `df` using `df = df.drop_duplicates()`."
                    ),
                    "df": work_df,
                    "target_column": col,
                    "expected_scalar": len(expected_df),
                    "reference_solution": "df = df.drop_duplicates()",
                    "skeleton": "df = df.___()\n",
                    "validation_spec": {
                        "type": "dedup_subset",
                        "subset": cols,
                        "expected_rows": len(expected_df),
                    },
                }

            key_dups = [
                c for c in cols
                if any(tok in c.lower() for tok in ("id", "code", "email", "key"))
                and 0 < int(work_df.duplicated(subset=[c]).sum()) < n_rows - 1
            ]
            if key_dups:
                key_col = _pick_col(key_dups, "custom_s2")
                n_kdup = int(work_df.duplicated(subset=[key_col]).sum())
                expected_df = work_df.drop_duplicates(subset=[key_col], keep="first")
                return {
                    "probe_id": probe_id,
                    "variant_key": f"custom_s2_{key_col}",
                    "difficulty": tier,
                    "difficulty_label": diff_label,
                    "skill_code": "S2",
                    "is_custom_dataset": True,
                    "dataset_name": ds_label,
                    "title": f"[{ds_label}] Deduplicate Repeated `{key_col}` Records",
                    "instruction": (
                        f"Your uploaded dataset `df` has `{n_kdup:,}` duplicate entries in key column `{key_col}`.\n"
                        f"Deduplicate `df` on `subset=['{key_col}']` keeping the first record."
                    ),
                    "df": work_df,
                    "target_column": key_col,
                    "expected_scalar": len(expected_df),
                    "reference_solution": f"df = df.drop_duplicates(subset=['{key_col}'], keep='first')",
                    "skeleton": f"df = df.drop_duplicates(subset=['{key_col}'], keep='___')\n",
                    "validation_spec": {
                        "type": "dedup_subset",
                        "subset": [key_col],
                        "expected_rows": len(expected_df),
                    },
                }

            col0 = cols[0]
            s2_pool: List[Dict[str, Any]] = [
                {
                    "probe_id": probe_id,
                    "variant_key": "custom_s2_audit",
                    "difficulty": tier,
                    "difficulty_label": diff_label,
                    "skill_code": "S2",
                    "is_custom_dataset": True,
                    "dataset_name": ds_label,
                    "title": f"[{ds_label}] Audit Duplicate Rows",
                    "instruction": (
                        f"Uploaded dataset `df` ({n_rows:,} rows x {n_cols} cols) currently contains `0` exact duplicate rows.\n"
                        f"Audit duplicate rows programmatically by assigning `int(df.duplicated().sum())` to `result`."
                    ),
                    "df": work_df,
                    "target_column": col0,
                    "expected_scalar": 0,
                    "reference_solution": "result = int(df.duplicated().sum())",
                    "skeleton": "result = int(df.___().sum())\n",
                    "validation_spec": {"type": "scalar_result", "col": col0, "expected": 0},
                },
                {
                    "probe_id": probe_id,
                    "variant_key": "custom_s2_unique_rows",
                    "difficulty": tier,
                    "difficulty_label": diff_label,
                    "skill_code": "S2",
                    "is_custom_dataset": True,
                    "dataset_name": ds_label,
                    "title": f"[{ds_label}] Verify Unique Row Count After Deduplication",
                    "instruction": (
                        f"Verify how many unique records exist in `df` by computing `int(len(df.drop_duplicates()))` and assigning to `result`."
                    ),
                    "df": work_df,
                    "target_column": col0,
                    "expected_scalar": int(len(work_df.drop_duplicates())),
                    "reference_solution": "result = int(len(df.drop_duplicates()))",
                    "skeleton": "result = int(len(df.___()))\n",
                    "validation_spec": {"type": "scalar_result", "col": col0, "expected": int(len(work_df.drop_duplicates()))},
                },
            ]
            for c in cols[:3]:
                n_u = int(work_df[c].nunique(dropna=True))
                s2_pool.append({
                    "probe_id": probe_id,
                    "variant_key": f"custom_s2_nunique_{c}",
                    "difficulty": tier,
                    "difficulty_label": diff_label,
                    "skill_code": "S2",
                    "is_custom_dataset": True,
                    "dataset_name": ds_label,
                    "title": f"[{ds_label}] Count Distinct Values in `{c}`",
                    "instruction": f"Compute cardinality of `{c}` by assigning `int(df['{c}'].nunique(dropna=True))` to `result`.",
                    "df": work_df,
                    "target_column": c,
                    "expected_scalar": n_u,
                    "reference_solution": f"result = int(df['{c}'].nunique(dropna=True))",
                    "skeleton": f"result = int(df['{c}'].___(dropna=True))\n",
                    "validation_spec": {"type": "scalar_result", "col": c, "expected": n_u},
                })
                n_cd = int(work_df[c].duplicated().sum())
                s2_pool.append({
                    "probe_id": probe_id,
                    "variant_key": f"custom_s2_coldup_{c}",
                    "difficulty": tier,
                    "difficulty_label": diff_label,
                    "skill_code": "S2",
                    "is_custom_dataset": True,
                    "dataset_name": ds_label,
                    "title": f"[{ds_label}] Count Repeated Values in Column `{c}`",
                    "instruction": f"Identify repeated values in `{c}` by assigning `int(df['{c}'].duplicated().sum())` to `result`.",
                    "df": work_df,
                    "target_column": c,
                    "expected_scalar": n_cd,
                    "reference_solution": f"result = int(df['{c}'].duplicated().sum())",
                    "skeleton": f"result = int(df['{c}'].___().sum())\n",
                    "validation_spec": {"type": "scalar_result", "col": c, "expected": n_cd},
                })
            return _pick_from_pool(s2_pool)

        # ---------------- S3: Datatype Conversion & String Cleaning ----------------
        if skill == "S3":
            dirty_num_cols: List[str] = []
            for c in categorical_cols:
                sample = work_df[c].dropna().astype(str).head(500)
                if sample.empty:
                    continue
                if sample.str.contains(r"\d", regex=True).mean() >= 0.6:
                    parsed = pd.to_numeric(sample.str.replace(r"[^0-9.\-]", "", regex=True), errors="coerce")
                    if parsed.notna().mean() >= 0.6:
                        dirty_num_cols.append(c)

            if dirty_num_cols:
                unseen_dirty = [c for c in dirty_num_cols if f"custom_s3_{c}" not in excluded]
                if unseen_dirty:
                    col = unseen_dirty[0]
                    cleaned = pd.to_numeric(
                        work_df[col].astype(str).str.replace(r"[^0-9.\-]", "", regex=True),
                        errors="coerce",
                    )
                    expected_mean = round(float(cleaned.mean()), 2) if cleaned.notna().any() else 0.0
                    return {
                        "probe_id": probe_id,
                        "variant_key": f"custom_s3_{col}",
                        "difficulty": tier,
                        "difficulty_label": diff_label,
                        "skill_code": "S3",
                        "is_custom_dataset": True,
                        "dataset_name": ds_label,
                        "title": f"[{ds_label}] Clean & Cast `{col}` to Numeric Float",
                        "instruction": (
                            f"Column `{col}` in uploaded dataset `df` stores formatted numeric strings.\n"
                            f"1. Strip non-numeric characters using `.str.replace(r'[^0-9.\\-]', '', regex=True)` and cast via `pd.to_numeric(..., errors='coerce')` back to `df['{col}']`.\n"
                            f"2. Assign `round(float(df['{col}'].mean()), 2)` to `result`."
                        ),
                        "df": work_df,
                        "target_column": col,
                        "expected_scalar": expected_mean,
                        "reference_solution": (
                            f"df['{col}'] = pd.to_numeric(df['{col}'].astype(str).str.replace(r'[^0-9.\\-]', '', regex=True), errors='coerce')\n"
                            f"result = round(float(df['{col}'].mean()), 2)"
                        ),
                        "skeleton": (
                            f"df['{col}'] = pd.to_numeric(df['{col}'].astype(str).str.replace(r'[^0-9.\\-]', '', regex=True), errors='coerce')\n"
                            f"result = round(float(df['{col}'].___()), 2)\n"
                        ),
                        "validation_spec": {
                            "type": "scalar_result",
                            "col": col,
                            "expected": expected_mean,
                            "require_numeric": True,
                        },
                    }

            s3_pool: List[Dict[str, Any]] = []
            for c in preferred_numeric:
                num_s = pd.to_numeric(work_df[c], errors="coerce")
                expected_mean = round(float(num_s.mean()), 2) if num_s.notna().any() else 0.0
                expected_sum = round(float(num_s.sum()), 2) if num_s.notna().any() else 0.0
                s3_pool.append({
                    "probe_id": probe_id,
                    "variant_key": f"custom_s3_cast_{c}",
                    "difficulty": tier,
                    "difficulty_label": diff_label,
                    "skill_code": "S3",
                    "is_custom_dataset": True,
                    "dataset_name": ds_label,
                    "title": f"[{ds_label}] Enforce Float Dtype & Compute Mean on `{c}`",
                    "instruction": (
                        f"Standardize dtype of `{c}` in uploaded dataset `df` ({n_rows:,} rows):\n"
                        f"1. Cast `df['{c}'] = pd.to_numeric(df['{c}'], errors='coerce').astype(float)`.\n"
                        f"2. Assign `round(float(df['{c}'].mean()), 2)` to `result`."
                    ),
                    "df": work_df,
                    "target_column": c,
                    "expected_scalar": expected_mean,
                    "reference_solution": (
                        f"df['{c}'] = pd.to_numeric(df['{c}'], errors='coerce').astype(float)\n"
                        f"result = round(float(df['{c}'].mean()), 2)"
                    ),
                    "skeleton": (
                        f"df['{c}'] = pd.to_numeric(df['{c}'], errors='coerce').astype(___)\n"
                        f"result = round(float(df['{c}'].mean()), 2)\n"
                    ),
                    "validation_spec": {"type": "scalar_result", "col": c, "expected": expected_mean, "require_numeric": True},
                })
                s3_pool.append({
                    "probe_id": probe_id,
                    "variant_key": f"custom_s3_sum_{c}",
                    "difficulty": tier,
                    "difficulty_label": diff_label,
                    "skill_code": "S3",
                    "is_custom_dataset": True,
                    "dataset_name": ds_label,
                    "title": f"[{ds_label}] Coerce `{c}` to Float & Compute Total Sum",
                    "instruction": (
                        f"Convert `{c}` to numeric float and compute its sum:\n"
                        f"`df['{c}'] = pd.to_numeric(df['{c}'], errors='coerce').astype(float)`\n"
                        f"Assign `round(float(df['{c}'].sum()), 2)` to `result`."
                    ),
                    "df": work_df,
                    "target_column": c,
                    "expected_scalar": expected_sum,
                    "reference_solution": (
                        f"df['{c}'] = pd.to_numeric(df['{c}'], errors='coerce').astype(float)\n"
                        f"result = round(float(df['{c}'].sum()), 2)"
                    ),
                    "skeleton": (
                        f"df['{c}'] = pd.to_numeric(df['{c}'], errors='coerce').astype(float)\n"
                        f"result = round(float(df['{c}'].___()), 2)\n"
                    ),
                    "validation_spec": {"type": "scalar_result", "col": c, "expected": expected_sum, "require_numeric": True},
                })

            num_col_cnt = int(len(work_df.select_dtypes(include="number").columns))
            non_num_cnt = int(len(work_df.select_dtypes(exclude="number").columns))
            s3_pool.append({
                "probe_id": probe_id,
                "variant_key": "custom_s3_num_audit",
                "difficulty": tier,
                "difficulty_label": diff_label,
                "skill_code": "S3",
                "is_custom_dataset": True,
                "dataset_name": ds_label,
                "title": f"[{ds_label}] Audit Numeric Schema Column Count",
                "instruction": "Count the numeric columns in `df` and assign `result = int(len(df.select_dtypes(include='number').columns))`.",
                "df": work_df,
                "target_column": cols[0],
                "expected_scalar": num_col_cnt,
                "reference_solution": "result = int(len(df.select_dtypes(include='number').columns))",
                "skeleton": "result = int(len(df.select_dtypes(include='___').columns))\n",
                "validation_spec": {"type": "scalar_result", "col": cols[0], "expected": num_col_cnt},
            })
            s3_pool.append({
                "probe_id": probe_id,
                "variant_key": "custom_s3_text_audit",
                "difficulty": tier,
                "difficulty_label": diff_label,
                "skill_code": "S3",
                "is_custom_dataset": True,
                "dataset_name": ds_label,
                "title": f"[{ds_label}] Audit Non-Numeric Schema Columns",
                "instruction": "Count the non-numeric columns in `df` and assign `result = int(len(df.select_dtypes(exclude='number').columns))`.",
                "df": work_df,
                "target_column": cols[0],
                "expected_scalar": non_num_cnt,
                "reference_solution": "result = int(len(df.select_dtypes(exclude='number').columns))",
                "skeleton": "result = int(len(df.select_dtypes(exclude='___').columns))\n",
                "validation_spec": {"type": "scalar_result", "col": cols[0], "expected": non_num_cnt},
            })
            return _pick_from_pool(s3_pool)

        # ---------------- S4: GroupBy & Aggregation ----------------
        if skill == "S4":
            group_candidates = [
                c for c in categorical_cols
                if not any(tok in c.lower() for tok in ("id", "name", "email", "roll"))
                and 2 <= int(work_df[c].nunique(dropna=True)) <= 100
            ]
            if not group_candidates:
                group_candidates = [
                    c for c in categorical_cols
                    if 2 <= int(work_df[c].nunique(dropna=True)) < max(n_rows, 3)
                ]

            s4_pool: List[Dict[str, Any]] = []
            if group_candidates and preferred_numeric:
                agg_specs = [
                    ("mean", "Mean", "highest group average"),
                    ("max", "Max", "maximum group value"),
                    ("sum", "Sum", "highest group sum"),
                    ("median", "Median", "highest group median"),
                    ("min", "Min", "highest group minimum"),
                ]
                for agg_fn, agg_title, agg_desc in agg_specs:
                    for group_col in group_candidates:
                        for target_col in [c for c in preferred_numeric if c != group_col] or preferred_numeric:
                            grp_series = getattr(work_df.groupby(group_col)[target_col], agg_fn)().dropna()
                            if grp_series.empty:
                                continue
                            expected_val = round(float(grp_series.max()), 2)
                            s4_pool.append({
                                "probe_id": probe_id,
                                "variant_key": f"custom_s4_{group_col}_{target_col}_{agg_fn}",
                                "difficulty": tier,
                                "difficulty_label": diff_label,
                                "skill_code": "S4",
                                "is_custom_dataset": True,
                                "dataset_name": ds_label,
                                "title": f"[{ds_label}] Group `{target_col}` {agg_title} by `{group_col}`",
                                "instruction": (
                                    f"Using your uploaded dataset `df` ({n_rows:,} rows):\n"
                                    f"1. Group `df` by `{group_col}` and compute the `{agg_fn}` of `{target_col}`.\n"
                                    f"2. Assign the {agg_desc} `round(float(df.groupby('{group_col}')['{target_col}'].{agg_fn}().max()), 2)` to `result`."
                                ),
                                "df": work_df,
                                "target_column": target_col,
                                "group_column": group_col,
                                "expected_scalar": expected_val,
                                "reference_solution": f"result = round(float(df.groupby('{group_col}')['{target_col}'].{agg_fn}().max()), 2)",
                                "skeleton": f"result = round(float(df.groupby('{group_col}')['{target_col}'].___().max()), 2)\n",
                                "validation_spec": {"type": "scalar_result", "col": target_col, "expected": expected_val},
                            })
                for group_col in group_candidates:
                    max_sz = int(work_df.groupby(group_col).size().max())
                    s4_pool.append({
                        "probe_id": probe_id,
                        "variant_key": f"custom_s4_size_{group_col}",
                        "difficulty": tier,
                        "difficulty_label": diff_label,
                        "skill_code": "S4",
                        "is_custom_dataset": True,
                        "dataset_name": ds_label,
                        "title": f"[{ds_label}] Largest Group Record Count by `{group_col}`",
                        "instruction": f"Group `df` by `{group_col}` and assign the largest group count `int(df.groupby('{group_col}').size().max())` to `result`.",
                        "df": work_df,
                        "target_column": group_col,
                        "expected_scalar": max_sz,
                        "reference_solution": f"result = int(df.groupby('{group_col}').size().max())",
                        "skeleton": f"result = int(df.groupby('{group_col}').___().max())\n",
                        "validation_spec": {"type": "scalar_result", "col": group_col, "expected": max_sz},
                    })

            for c in preferred_numeric:
                mean_val = round(float(work_df[c].mean()), 2) if work_df[c].notna().any() else 0.0
                s4_pool.append({
                    "probe_id": probe_id,
                    "variant_key": f"custom_s4_mean_{c}",
                    "difficulty": tier,
                    "difficulty_label": diff_label,
                    "skill_code": "S4",
                    "is_custom_dataset": True,
                    "dataset_name": ds_label,
                    "title": f"[{ds_label}] Aggregate Overall Mean of `{c}`",
                    "instruction": f"Compute the overall mean of `{c}` on your uploaded dataset `df` and assign `round(float(df['{c}'].mean()), 2)` to `result`.",
                    "df": work_df,
                    "target_column": c,
                    "expected_scalar": mean_val,
                    "reference_solution": f"result = round(float(df['{c}'].mean()), 2)",
                    "skeleton": f"result = round(float(df['{c}'].___()), 2)\n",
                    "validation_spec": {"type": "scalar_result", "col": c, "expected": mean_val},
                })
                med_val = round(float(work_df[c].median()), 2) if work_df[c].notna().any() else 0.0
                s4_pool.append({
                    "probe_id": probe_id,
                    "variant_key": f"custom_s4_median_{c}",
                    "difficulty": tier,
                    "difficulty_label": diff_label,
                    "skill_code": "S4",
                    "is_custom_dataset": True,
                    "dataset_name": ds_label,
                    "title": f"[{ds_label}] Aggregate Overall Median of `{c}`",
                    "instruction": f"Compute the median of `{c}` and assign `round(float(df['{c}'].median()), 2)` to `result`.",
                    "df": work_df,
                    "target_column": c,
                    "expected_scalar": med_val,
                    "reference_solution": f"result = round(float(df['{c}'].median()), 2)",
                    "skeleton": f"result = round(float(df['{c}'].___()), 2)\n",
                    "validation_spec": {"type": "scalar_result", "col": c, "expected": med_val},
                })

            if not s4_pool:
                c0 = cols[0]
                uniq_cnt = int(work_df[c0].nunique(dropna=True))
                s4_pool.append({
                    "probe_id": probe_id,
                    "variant_key": f"custom_s4_uniq_{c0}",
                    "difficulty": tier,
                    "difficulty_label": diff_label,
                    "skill_code": "S4",
                    "is_custom_dataset": True,
                    "dataset_name": ds_label,
                    "title": f"[{ds_label}] Count Unique Categories in `{c0}`",
                    "instruction": f"Compute the unique count in `{c0}` and assign `result = int(df['{c0}'].nunique(dropna=True))`.",
                    "df": work_df,
                    "target_column": c0,
                    "expected_scalar": uniq_cnt,
                    "reference_solution": f"result = int(df['{c0}'].nunique(dropna=True))",
                    "skeleton": f"result = int(df['{c0}'].___(dropna=True))\n",
                    "validation_spec": {"type": "scalar_result", "col": c0, "expected": uniq_cnt},
                })
            return _pick_from_pool(s4_pool)

        # ---------------- S5: Outlier Detection & Filtering ----------------
        if skill == "S5":
            if preferred_numeric:
                outlier_cols: List[str] = []
                spread_cols: List[str] = []
                for c in preferred_numeric:
                    cq1 = work_df[c].quantile(0.25)
                    cq3 = work_df[c].quantile(0.75)
                    ciqr = cq3 - cq1
                    if ciqr > 0:
                        spread_cols.append(c)
                    c_low = float(cq1 - 1.5 * ciqr)
                    c_high = float(cq3 + 1.5 * ciqr)
                    if bool(((work_df[c] < c_low) | (work_df[c] > c_high)).any()):
                        outlier_cols.append(c)

                unseen_out = [c for c in outlier_cols if f"custom_s5_filter_{c}" not in excluded]
                if unseen_out:
                    col = unseen_out[0]
                    q1 = work_df[col].quantile(0.25)
                    q3 = work_df[col].quantile(0.75)
                    iqr = q3 - q1
                    low_f = float(q1 - 1.5 * iqr)
                    high_f = float(q3 + 1.5 * iqr)
                    filtered = work_df[(work_df[col] >= low_f) & (work_df[col] <= high_f)]
                    if work_df[col].notna().all() and 0 < len(filtered) < n_rows:
                        expected_mean = round(float(filtered[col].mean()), 2)
                        return {
                            "probe_id": probe_id,
                            "variant_key": f"custom_s5_filter_{col}",
                            "difficulty": tier,
                            "difficulty_label": diff_label,
                            "skill_code": "S5",
                            "is_custom_dataset": True,
                            "dataset_name": ds_label,
                            "title": f"[{ds_label}] IQR Outlier Removal on `{col}`",
                            "instruction": (
                                f"Uploaded dataset `df` contains `{n_rows - len(filtered):,}` IQR outlier(s) in `{col}`.\n"
                                f"1. Compute `q1 = df['{col}'].quantile(0.25)`, `q3 = df['{col}'].quantile(0.75)`, and `iqr = q3 - q1`.\n"
                                f"2. Filter `df` to rows within `[q1 - 1.5 * iqr, q3 + 1.5 * iqr]`.\n"
                                f"3. Assign `round(float(df['{col}'].mean()), 2)` to `result`."
                            ),
                            "df": work_df,
                            "target_column": col,
                            "expected_scalar": expected_mean,
                            "reference_solution": (
                                f"q1 = df['{col}'].quantile(0.25)\n"
                                f"q3 = df['{col}'].quantile(0.75)\n"
                                f"iqr = q3 - q1\n"
                                f"df = df[(df['{col}'] >= q1 - 1.5 * iqr) & (df['{col}'] <= q3 + 1.5 * iqr)]\n"
                                f"result = round(float(df['{col}'].mean()), 2)"
                            ),
                            "skeleton": (
                                f"q1, q3 = df['{col}'].quantile(0.25), df['{col}'].quantile(0.75)\n"
                                f"iqr = q3 - q1\n"
                                f"df = df[(df['{col}'] >= q1 - 1.5 * iqr) & (df['{col}'] <= q3 + 1.5 * iqr)]\n"
                                f"result = round(float(df['{col}'].___()), 2)\n"
                            ),
                            "validation_spec": {
                                "type": "filter_and_scalar",
                                "col": col,
                                "expected_rows": len(filtered),
                                "expected_scalar": expected_mean,
                                "min_val": low_f,
                                "max_val": high_f,
                            },
                        }

                s5_pool: List[Dict[str, Any]] = []
                for c in (outlier_cols or spread_cols or preferred_numeric):
                    q1 = work_df[c].quantile(0.25)
                    q3 = work_df[c].quantile(0.75)
                    iqr = q3 - q1
                    low_f = float(q1 - 1.5 * iqr)
                    high_f = float(q3 + 1.5 * iqr)
                    out_cnt = int(((work_df[c] < low_f) | (work_df[c] > high_f)).sum())
                    s5_pool.append({
                        "probe_id": probe_id,
                        "variant_key": f"custom_s5_audit_{c}",
                        "difficulty": tier,
                        "difficulty_label": diff_label,
                        "skill_code": "S5",
                        "is_custom_dataset": True,
                        "dataset_name": ds_label,
                        "title": f"[{ds_label}] IQR Outlier Audit on `{c}`",
                        "instruction": (
                            f"Audit `{c}` in your uploaded dataset `df` for Tukey `1.5 * IQR` outliers:\n"
                            f"Compute `q1`, `q3`, `iqr = q3 - q1` and assign `int(((df['{c}'] < q1 - 1.5 * iqr) | (df['{c}'] > q3 + 1.5 * iqr)).sum())` to `result`."
                        ),
                        "df": work_df,
                        "target_column": c,
                        "expected_scalar": out_cnt,
                        "reference_solution": (
                            f"q1 = df['{c}'].quantile(0.25)\n"
                            f"q3 = df['{c}'].quantile(0.75)\n"
                            f"iqr = q3 - q1\n"
                            f"result = int(((df['{c}'] < q1 - 1.5 * iqr) | (df['{c}'] > q3 + 1.5 * iqr)).sum())"
                        ),
                        "skeleton": (
                            f"q1, q3 = df['{c}'].quantile(0.25), df['{c}'].quantile(0.75)\n"
                            f"iqr = q3 - q1\n"
                            f"result = int(((df['{c}'] < q1 - 1.5 * iqr) | (df['{c}'] > q3 + 1.5 * iqr)).___())\n"
                        ),
                        "validation_spec": {"type": "scalar_result", "col": c, "expected": out_cnt},
                    })
                    iqr_val = round(float(iqr), 2)
                    s5_pool.append({
                        "probe_id": probe_id,
                        "variant_key": f"custom_s5_iqr_{c}",
                        "difficulty": tier,
                        "difficulty_label": diff_label,
                        "skill_code": "S5",
                        "is_custom_dataset": True,
                        "dataset_name": ds_label,
                        "title": f"[{ds_label}] Compute Interquartile Range (IQR) of `{c}`",
                        "instruction": f"Compute `iqr = q3 - q1` for `{c}` and assign `round(float(df['{c}'].quantile(0.75) - df['{c}'].quantile(0.25)), 2)` to `result`.",
                        "df": work_df,
                        "target_column": c,
                        "expected_scalar": iqr_val,
                        "reference_solution": f"result = round(float(df['{c}'].quantile(0.75) - df['{c}'].quantile(0.25)), 2)",
                        "skeleton": f"result = round(float(df['{c}'].quantile(0.75) - df['{c}'].___(0.25)), 2)\n",
                        "validation_spec": {"type": "scalar_result", "col": c, "expected": iqr_val},
                    })
                    uf_val = round(float(high_f), 2)
                    s5_pool.append({
                        "probe_id": probe_id,
                        "variant_key": f"custom_s5_upper_{c}",
                        "difficulty": tier,
                        "difficulty_label": diff_label,
                        "skill_code": "S5",
                        "is_custom_dataset": True,
                        "dataset_name": ds_label,
                        "title": f"[{ds_label}] Compute Tukey Upper Outlier Fence for `{c}`",
                        "instruction": f"Calculate the upper fence `q3 + 1.5 * (q3 - q1)` on `{c}` rounded to 2 decimals and assign to `result`.",
                        "df": work_df,
                        "target_column": c,
                        "expected_scalar": uf_val,
                        "reference_solution": (
                            f"q1, q3 = df['{c}'].quantile(0.25), df['{c}'].quantile(0.75)\n"
                            f"result = round(float(q3 + 1.5 * (q3 - q1)), 2)"
                        ),
                        "skeleton": (
                            f"q1, q3 = df['{c}'].quantile(0.25), df['{c}'].quantile(0.75)\n"
                            f"result = round(float(q3 + ___ * (q3 - q1)), 2)\n"
                        ),
                        "validation_spec": {"type": "scalar_result", "col": c, "expected": uf_val},
                    })
                return _pick_from_pool(s5_pool)

            col = cols[0]
            return {
                "probe_id": probe_id,
                "variant_key": "custom_s5_row_audit",
                "difficulty": tier,
                "difficulty_label": diff_label,
                "skill_code": "S5",
                "is_custom_dataset": True,
                "dataset_name": ds_label,
                "title": f"[{ds_label}] Inspect Dataset Row Count",
                "instruction": "No numeric columns exist for IQR outlier bounds. Assign total row count `int(len(df))` to `result`.",
                "df": work_df,
                "target_column": col,
                "expected_scalar": n_rows,
                "reference_solution": "result = int(len(df))",
                "skeleton": "result = int(___(df))\n",
                "validation_spec": {"type": "scalar_result", "col": col, "expected": n_rows},
            }

        # ---------------- S6: Feature Scaling & Normalization ----------------
        if preferred_numeric:
            scalable = [
                c for c in preferred_numeric
                if work_df[c].notna().any() and float(work_df[c].max() - work_df[c].min()) > 0
            ]
            if scalable:
                s6_pool: List[Dict[str, Any]] = []
                for col in scalable:
                    scaled = (work_df[col] - work_df[col].min()) / (work_df[col].max() - work_df[col].min())
                    expected_mean = round(float(scaled.mean()), 4)
                    s6_pool.append({
                        "probe_id": probe_id,
                        "variant_key": f"custom_s6_{col}",
                        "difficulty": tier,
                        "difficulty_label": diff_label,
                        "skill_code": "S6",
                        "is_custom_dataset": True,
                        "dataset_name": ds_label,
                        "title": f"[{ds_label}] Min-Max Normalize `{col}` to [0, 1]",
                        "instruction": (
                            f"Rescale `{col}` in your uploaded dataset `df` ({n_rows:,} rows) to `[0, 1]`:\n"
                            f"1. Assign `df['{col}'] = (df['{col}'] - df['{col}'].min()) / (df['{col}'].max() - df['{col}'].min())`.\n"
                            f"2. Assign `round(float(df['{col}'].mean()), 4)` to `result`."
                        ),
                        "df": work_df,
                        "target_column": col,
                        "expected_scalar": expected_mean,
                        "reference_solution": (
                            f"df['{col}'] = (df['{col}'] - df['{col}'].min()) / (df['{col}'].max() - df['{col}'].min())\n"
                            f"result = round(float(df['{col}'].mean()), 4)"
                        ),
                        "skeleton": (
                            f"df['{col}'] = (df['{col}'] - df['{col}'].___()) / (df['{col}'].___() - df['{col}'].min())\n"
                            f"result = round(float(df['{col}'].mean()), 4)\n"
                        ),
                        "validation_spec": {
                            "type": "column_and_scalar",
                            "col": col,
                            "expected_values": [round(float(x), 4) if not pd.isna(x) else np.nan for x in scaled.tolist()],
                            "expected_scalar": expected_mean,
                        },
                    })
                for col in scalable:
                    col_std = float(work_df[col].std())
                    if col_std > 0:
                        z_col = (work_df[col] - work_df[col].mean()) / col_std
                        expected_z_std = round(float(z_col.std()), 4)
                        s6_pool.append({
                            "probe_id": probe_id,
                            "variant_key": f"custom_s6_zscore_{col}",
                            "difficulty": tier,
                            "difficulty_label": diff_label,
                            "skill_code": "S6",
                            "is_custom_dataset": True,
                            "dataset_name": ds_label,
                            "title": f"[{ds_label}] Z-Score Standardize `{col}`",
                            "instruction": (
                                f"Apply Z-score standardization on `{col}` in `df`:\n"
                                f"1. Assign `df['{col}'] = (df['{col}'] - df['{col}'].mean()) / df['{col}'].std()`.\n"
                                f"2. Verify unit std by assigning `round(float(df['{col}'].std()), 4)` to `result`."
                            ),
                            "df": work_df,
                            "target_column": col,
                            "expected_scalar": expected_z_std,
                            "reference_solution": (
                                f"df['{col}'] = (df['{col}'] - df['{col}'].mean()) / df['{col}'].std()\n"
                                f"result = round(float(df['{col}'].std()), 4)"
                            ),
                            "skeleton": (
                                f"df['{col}'] = (df['{col}'] - df['{col}'].___()) / df['{col}'].std()\n"
                                f"result = round(float(df['{col}'].std()), 4)\n"
                            ),
                            "validation_spec": {
                                "type": "column_and_scalar",
                                "col": col,
                                "expected_values": [round(float(x), 4) if not pd.isna(x) else np.nan for x in z_col.tolist()],
                                "expected_scalar": expected_z_std,
                            },
                        })
                    sym = 2.0 * (work_df[col] - work_df[col].min()) / (work_df[col].max() - work_df[col].min()) - 1.0
                    expected_sym_mean = round(float(sym.mean()), 4)
                    s6_pool.append({
                        "probe_id": probe_id,
                        "variant_key": f"custom_s6_sym_{col}",
                        "difficulty": tier,
                        "difficulty_label": diff_label,
                        "skill_code": "S6",
                        "is_custom_dataset": True,
                        "dataset_name": ds_label,
                        "title": f"[{ds_label}] Rescale `{col}` to Symmetric Range [-1, 1]",
                        "instruction": (
                            f"Rescale `{col}` onto symmetric range `[-1, 1]`:\n"
                            f"1. Assign `df['{col}'] = 2 * (df['{col}'] - df['{col}'].min()) / (df['{col}'].max() - df['{col}'].min()) - 1`.\n"
                            f"2. Assign `round(float(df['{col}'].mean()), 4)` to `result`."
                        ),
                        "df": work_df,
                        "target_column": col,
                        "expected_scalar": expected_sym_mean,
                        "reference_solution": (
                            f"df['{col}'] = 2 * (df['{col}'] - df['{col}'].min()) / (df['{col}'].max() - df['{col}'].min()) - 1\n"
                            f"result = round(float(df['{col}'].mean()), 4)"
                        ),
                        "skeleton": (
                            f"df['{col}'] = 2 * (df['{col}'] - df['{col}'].min()) / (df['{col}'].max() - df['{col}'].min()) - ___\n"
                            f"result = round(float(df['{col}'].mean()), 4)\n"
                        ),
                        "validation_spec": {
                            "type": "column_and_scalar",
                            "col": col,
                            "expected_values": [round(float(x), 4) if not pd.isna(x) else np.nan for x in sym.tolist()],
                            "expected_scalar": expected_sym_mean,
                        },
                    })
                    col_spread = round(float(work_df[col].max() - work_df[col].min()), 4)
                    s6_pool.append({
                        "probe_id": probe_id,
                        "variant_key": f"custom_s6_range_{col}",
                        "difficulty": tier,
                        "difficulty_label": diff_label,
                        "skill_code": "S6",
                        "is_custom_dataset": True,
                        "dataset_name": ds_label,
                        "title": f"[{ds_label}] Measure Feature Value Span on `{col}`",
                        "instruction": (
                            f"Compute the scaling denominator `(max - min)` of `{col}` in `df` rounded to 4 decimals and assign to `result`."
                        ),
                        "df": work_df,
                        "target_column": col,
                        "expected_scalar": col_spread,
                        "reference_solution": f"result = round(float(df['{col}'].max() - df['{col}'].min()), 4)",
                        "skeleton": f"result = round(float(df['{col}'].max() - df['{col}'].___()), 4)\n",
                        "validation_spec": {"type": "scalar_result", "col": col, "expected": col_spread},
                    })
                return _pick_from_pool(s6_pool)

        col = cols[0]
        return {
            "probe_id": probe_id,
            "variant_key": "custom_s6_fallback",
            "difficulty": tier,
            "difficulty_label": diff_label,
            "skill_code": "S6",
            "is_custom_dataset": True,
            "dataset_name": ds_label,
            "title": f"[{ds_label}] Audit Feature Range Readiness",
            "instruction": f"No scalable numeric column with non-zero variance found. Assign `result = 0.0`.",
            "df": work_df,
            "target_column": col,
            "expected_scalar": 0.0,
            "reference_solution": "result = 0.0",
            "skeleton": "result = 0.0\n",
            "validation_spec": {"type": "scalar_result", "col": col, "expected": 0.0},
        }
