"""
Plotly visualization generator for DataMind.
Creates interactive, responsive, theme-consistent charts for exploratory data analysis.
"""

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from typing import Optional


# Unified Design System Theme Palette
THEME_TEMPLATE = "plotly_dark"
COLOR_SEQUENCE = ["#2563EB", "#14B8A6", "#F59E0B", "#EF4444", "#8B5CF6", "#10B981", "#EC4899"]


def apply_theme_layout(fig, theme="dark"):
    """Apply consistent styling to Plotly figures according to theme (dark / light)."""
    if theme == "light":
        fig.update_layout(
            template="plotly_white",
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#F8FAFC",
            font=dict(family="Segoe UI, sans-serif", color="#0F172A", size=12),
            margin=dict(l=40, r=40, t=50, b=40),
            legend=dict(
                bgcolor="rgba(255, 255, 255, 0.9)",
                bordercolor="#E2E8F0",
                borderwidth=1
            )
        )
        fig.update_xaxes(gridcolor="#E2E8F0", zerolinecolor="#CBD5E1")
        fig.update_yaxes(gridcolor="#E2E8F0", zerolinecolor="#CBD5E1")
    else:
        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#111C2E",
            plot_bgcolor="#0B1220",
            font=dict(family="Segoe UI, sans-serif", color="#F8FAFC", size=12),
            margin=dict(l=40, r=40, t=50, b=40),
            legend=dict(
                bgcolor="rgba(17, 28, 46, 0.8)",
                bordercolor="#334155",
                borderwidth=1
            )
        )
        fig.update_xaxes(gridcolor="#1E293B", zerolinecolor="#334155")
        fig.update_yaxes(gridcolor="#1E293B", zerolinecolor="#334155")
    return fig


def apply_dark_layout(fig):
    """Backward-compatible helper inspecting session state if available."""
    try:
        import streamlit as st
        current_theme = st.session_state.get("theme", "dark")
    except Exception:
        current_theme = "dark"
    return apply_theme_layout(fig, theme=current_theme)


def create_histogram(df: pd.DataFrame, col: str, nbins: int = 25):
    fig = px.histogram(
        df, x=col, nbins=nbins,
        title=f"Distribution of {col}",
        color_discrete_sequence=["#2563EB"]
    )
    return apply_dark_layout(fig)


def create_bar_chart(df: pd.DataFrame, x_col: str, y_col: Optional[str] = None):
    if y_col:
        grouped = df.groupby(x_col)[y_col].mean().reset_index().head(15)
        fig = px.bar(
            grouped, x=x_col, y=y_col,
            title=f"Mean {y_col} by {x_col}",
            color_discrete_sequence=["#14B8A6"]
        )
    else:
        counts = df[x_col].value_counts().reset_index().head(15)
        counts.columns = [x_col, "Count"]
        fig = px.bar(
            counts, x=x_col, y="Count",
            title=f"Frequency Count of {x_col}",
            color_discrete_sequence=["#14B8A6"]
        )
    return apply_dark_layout(fig)


def create_scatter_plot(df: pd.DataFrame, x_col: str, y_col: str, color_col: Optional[str] = None):
    fig = px.scatter(
        df, x=x_col, y=y_col, color=color_col,
        title=f"{y_col} vs {x_col}",
        color_discrete_sequence=COLOR_SEQUENCE,
        opacity=0.8
    )
    return apply_dark_layout(fig)


def create_box_plot(df: pd.DataFrame, y_col: str, x_col: Optional[str] = None):
    fig = px.box(
        df, x=x_col, y=y_col,
        title=f"Box Plot of {y_col}" + (f" grouped by {x_col}" if x_col else ""),
        color_discrete_sequence=["#F59E0B"]
    )
    return apply_dark_layout(fig)


def create_correlation_heatmap(df: pd.DataFrame):
    num_df = df.select_dtypes(include=[np.number])
    if num_df.shape[1] < 2:
        return None
    corr = num_df.corr().round(2)
    fig = px.imshow(
        corr,
        text_auto=True,
        aspect="auto",
        color_continuous_scale="RdBu_r",
        title="Pearson Correlation Heatmap (Note: Correlation ≠ Causation)"
    )
    return apply_dark_layout(fig)
