"""
Data Visualization Page for DataMind.
Interactive Plotly charts (histogram, bar, scatter, box, heatmap).
"""

import streamlit as st
import pandas as pd
from pathlib import Path

from data_engine.dataset_loader import load_dataframe
from data_engine.visualization import (
    create_histogram,
    create_bar_chart,
    create_scatter_plot,
    create_box_plot,
    create_correlation_heatmap
)


def render_visualization():
    st.markdown("## 📈 Data Visualization")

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

    st.caption(f"Visualizing: **{active_name}** ({len(df):,} rows)")

    numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
    all_cols = list(df.columns)

    # Controls Bar
    c1, c2, c3 = st.columns(3)
    with c1:
        chart_type = st.selectbox(
            "Chart Type",
            ["Histogram", "Bar Chart", "Scatter Plot", "Box Plot", "Correlation Heatmap"]
        )

    fig = None
    if chart_type == "Histogram":
        with c2:
            x_col = st.selectbox("Numeric Column", numeric_cols if numeric_cols else all_cols)
        with c3:
            bins = st.slider("Bins", 5, 50, 20)
        if x_col:
            fig = create_histogram(df, x_col, nbins=bins)

    elif chart_type == "Bar Chart":
        with c2:
            x_col = st.selectbox("Category / Group Column (X)", all_cols)
        with c3:
            y_col = st.selectbox("Value Column (Y - Optional)", [None] + numeric_cols)
        if x_col:
            fig = create_bar_chart(df, x_col, y_col)

    elif chart_type == "Scatter Plot":
        with c2:
            x_col = st.selectbox("X-Axis (Numeric)", numeric_cols if numeric_cols else all_cols)
        with c3:
            y_col = st.selectbox("Y-Axis (Numeric)", [c for c in numeric_cols if c != x_col] or numeric_cols)
        if x_col and y_col:
            fig = create_scatter_plot(df, x_col, y_col)

    elif chart_type == "Box Plot":
        with c2:
            y_col = st.selectbox("Continuous Variable (Y)", numeric_cols if numeric_cols else all_cols)
        with c3:
            x_col = st.selectbox("Group By (X - Optional)", [None] + all_cols)
        if y_col:
            fig = create_box_plot(df, y_col, x_col)

    elif chart_type == "Correlation Heatmap":
        fig = create_correlation_heatmap(df)

    if fig:
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Please select compatible numeric columns for this chart type.")
