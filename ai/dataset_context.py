"""
Dataset Grounding Context Builder for Outgrow (Phase 5, Layer 2).
Grounds LLM prompts in empirical dataset schema, column dtypes, missing values,
and summary distributions to eliminate hallucinated column names and improper types.
"""

import hashlib
from typing import Dict, Any, Optional
import pandas as pd
import numpy as np
from ai.guardrails import GuardrailPipeline


class DatasetContext:
    """Extracts schema, summary statistics, and safe previews for LLM prompt grounding."""

    @staticmethod
    def compute_signature(df: pd.DataFrame) -> str:
        """Calculate deterministic signature for dataset structure and summary."""
        raw_sig = f"{df.shape[0]}_{df.shape[1]}_{'_'.join(df.columns)}"
        return hashlib.md5(raw_sig.encode("utf-8")).hexdigest()[:12]

    @classmethod
    def generate_context_prompt(cls, df: pd.DataFrame, max_sample_rows: int = 3) -> str:
        """
        Generate grounded markdown summary of the dataset for system injection.
        """
        if df is None or df.empty:
            return "Active Dataset: [None loaded]"

        n_rows, n_cols = df.shape
        lines = [
            f"### Active Dataset Grounding Context",
            f"- **Dimensions:** {n_rows} rows × {n_cols} columns",
            f"- **Columns & Distributions:**",
        ]

        for col in df.columns:
            dtype_str = str(df[col].dtype)
            missing = int(df[col].isna().sum())
            missing_pct = round((missing / n_rows) * 100, 1) if n_rows > 0 else 0.0

            stat_desc = f"`{col}` ({dtype_str}) | Missing: {missing} ({missing_pct}%)"

            if pd.api.types.is_numeric_dtype(df[col]):
                non_null = df[col].dropna()
                if len(non_null) > 0:
                    c_min = round(float(non_null.min()), 2)
                    c_max = round(float(non_null.max()), 2)
                    c_med = round(float(non_null.median()), 2)
                    stat_desc += f" | Min: {c_min}, Max: {c_max}, Median: {c_med}"
            else:
                unique_cnt = int(df[col].nunique())
                top_vals = [str(v) for v in df[col].dropna().unique()[:3]]
                stat_desc += f" | Unique: {unique_cnt} (e.g., {', '.join(top_vals)})"

            lines.append(f"  * {stat_desc}")

        # Format sample observations
        lines.append(f"\n- **Sample Observations (Head {min(max_sample_rows, n_rows)}):**")
        sample_df = df.head(max_sample_rows).copy()
        try:
            lines.append(sample_df.to_string(index=False))
        except Exception:
            lines.append(str(sample_df))

        raw_context = "\n".join(lines)
        _, safe_context, _ = GuardrailPipeline.redact_output(raw_context)
        return safe_context
