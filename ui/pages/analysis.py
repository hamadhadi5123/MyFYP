"""
Data Analysis Workspace for DataMind.
Executes actual verified Pandas and NumPy calculations (missing values, duplicates, stats, correlation).
Never hallucinates numerical results.
"""

import streamlit as st
import pandas as pd
from pathlib import Path

from data_engine.dataset_loader import load_dataframe
from data_engine.data_profiler import profile_dataset
from data_engine.statistics import calculate_descriptive_stats, calculate_correlation_matrix
from data_engine.visualization import create_correlation_heatmap


def render_analysis():
    st.markdown("## 🔬 Data Analysis Workspace")

    active_path = st.session_state.get("active_dataset_path")
    active_name = st.session_state.get("active_dataset_name")

    if not active_path or not Path(active_path).exists():
        st.warning("⚠️ No active dataset selected. Please go to **Datasets** and upload or select a dataset.")
        return

    try:
        df = load_dataframe(active_path)
    except Exception as ex:
        st.error(f"Error loading dataset: {str(ex)}")
        return

    st.caption(f"Analyzing workspace dataset: **{active_name}** ({len(df):,} rows, {len(df.columns)} columns)")

    # 1. Dataset Profiling Summary
    profile = profile_dataset(df)

    p1, p2, p3, p4, p5 = st.columns(5)
    with p1:
        st.metric("Total Rows", f"{profile['rows']:,}")
    with p2:
        st.metric("Columns", profile['columns'])
    with p3:
        st.metric("Missing Cells", profile['total_missing'], delta=f"{profile['missing_cells_pct']}% nulls", delta_color="inverse")
    with p4:
        st.metric("Duplicate Rows", profile['duplicates'], delta=f"{profile['duplicates_pct']}%", delta_color="inverse")
    with p5:
        st.metric("Memory Usage", f"{profile['memory_mb']} MB")

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    # 2. Tabs: Missing Values, Descriptive Stats, Correlation, Cleaning Preview
    tab_nulls, tab_stats, tab_corr, tab_clean = st.tabs([
        "❓ Missing Value Analysis",
        "📊 Descriptive Statistics",
        "🔗 Correlation Interpretation",
        "🧹 Cleaning Preview"
    ])

    with tab_nulls:
        st.markdown("### ❓ Missing Values per Column")
        missing_data = []
        for col in df.columns:
            cnt = profile["missing_counts"][col]
            pct = profile["missing_percentages"][col]
            dtype = profile["dtypes"][col]
            missing_data.append({
                "Column": col,
                "Data Type": dtype,
                "Missing Count": cnt,
                "Missing %": f"{pct}%",
                "Status": "⚠️ Has Nulls" if cnt > 0 else "✅ Complete"
            })
        st.dataframe(pd.DataFrame(missing_data), use_container_width=True)

        if profile["total_missing"] > 0:
            st.info("💡 **Pedagogical Strategy Tip:** For continuous numerical columns with outliers, consider Median imputation; for normally distributed data, Mean imputation is appropriate.")
        else:
            st.success("🎉 No missing values detected in this dataset.")

    with tab_stats:
        st.markdown("### 📊 Descriptive Statistics (Numerical Columns)")
        stats_result = calculate_descriptive_stats(df)
        if stats_result["numeric_stats"]:
            stats_df = pd.DataFrame(stats_result["numeric_stats"])
            st.dataframe(stats_df, use_container_width=True)
            st.caption("Includes Count, Mean, Std Dev, Min, 25%, 50% (Median), 75%, Max, and Skewness.")
        else:
            st.warning("No numeric columns found in this dataset.")

    with tab_corr:
        st.markdown("### 🔗 Pearson Correlation Matrix")
        corr_result = calculate_correlation_matrix(df)
        if corr_result["has_correlation"]:
            corr_df = pd.DataFrame(corr_result["matrix"])
            st.dataframe(corr_df, use_container_width=True)

            # Heatmap
            fig = create_correlation_heatmap(df)
            if fig:
                st.plotly_chart(fig, use_container_width=True)

            st.markdown(
                f"""
                <div style="background:#172438; border-left:4px solid #F59E0B; border-radius:6px; padding:12px; margin-top:12px;">
                    <span style="color:#F59E0B; font-weight:700;">⚠️ Academic Principle:</span>
                    <span style="color:#CBD5E1; font-size:13px;"> {corr_result['disclaimer']}</span>
                </div>
                """,
                unsafe_allow_html=True
            )
        else:
            st.info(corr_result["message"])

    with tab_clean:
        st.markdown("### 🧹 Data Cleaning Simulation (Non-Destructive)")
        st.write("Preview how data cleaning transformations affect row count without altering your original raw file.")

        clean_col1, clean_col2 = st.columns(2)
        with clean_col1:
            clean_action = st.selectbox(
                "Choose simulated cleaning strategy",
                [
                    "Drop rows with any missing values",
                    "Impute missing numeric values with Median",
                    "Remove duplicate records"
                ]
            )

        sim_df = df.copy()
        if clean_action == "Drop rows with any missing values":
            sim_df = sim_df.dropna()
        elif clean_action == "Impute missing numeric values with Median":
            num_cols = sim_df.select_dtypes(include=["number"]).columns
            for c in num_cols:
                sim_df[c] = sim_df[c].fillna(sim_df[c].median())
        elif clean_action == "Remove duplicate records":
            sim_df = sim_df.drop_duplicates()

        st.write(f"**Cleaned Dataset Preview:** {len(sim_df):,} rows remaining (Original had {len(df):,} rows):")
        st.dataframe(sim_df.head(15), use_container_width=True)
