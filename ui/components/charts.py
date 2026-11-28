"""
Plotly charts component for DataMind.
Renders the Decreasing Dependence Curve under Wood, Bruner & Ross (1976).
"""

import plotly.graph_objects as go
from typing import List, Dict, Any


def render_decreasing_dependence_curve(history: List[Dict[str, Any]]) -> go.Figure:
    """
    Renders the Headline Research Metric: Decreasing Dependence Curve.
    Tracks rising student autonomy and fading AI assistance over sessions
    under Wood, Bruner & Ross (1976) Scaffolding & Fading Theory.
    """
    # Inspect active UI theme (Dark vs Light)
    try:
        import streamlit as st
        is_dark = (st.session_state.get("theme", "dark") == "dark")
    except Exception:
        is_dark = True

    fig = go.Figure()

    if len(history) == 0:
        # Elegant, uncluttered empty state figure
        fig.add_annotation(
            text=(
                "<span style='font-size: 32px;'>📉</span><br><br>"
                f"<b style='font-size: 15px; color: {'#F8FAFC' if is_dark else '#0F172A'};'>No Practice Sessions Recorded Yet</b><br>"
                f"<span style='font-size: 12px; color: {'#94A3B8' if is_dark else '#64748B'};'>"
                "Complete practice tasks in the <b>AI Co-Pilot</b> to plot your empirical autonomy fading curve.</span>"
            ),
            xref="paper", yref="paper",
            x=0.5, y=0.5,
            showarrow=False,
            align="center"
        )
        fig.update_layout(
            template="plotly_dark" if is_dark else "plotly_white",
            paper_bgcolor="#111C2E" if is_dark else "#FFFFFF",
            plot_bgcolor="#111C2E" if is_dark else "#FFFFFF",
            xaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
            yaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
            margin=dict(l=20, r=20, t=25, b=25),
            height=260
        )
        return fig

    sessions = list(range(1, len(history) + 1))
    autonomy_levels = [int(h["autonomy_level"]) for h in history]
    
    # Check if empirical assistance counts are logged in history
    has_empirical_counts = any(int(h.get("assistance_count", 0)) > 0 for h in history)
    if has_empirical_counts:
        assistance_needed = [int(h.get("assistance_count", 0)) for h in history]
        assistance_label = "AI Assistance Requests (Empirical)"
    else:
        assistance_needed = [4 - int(h["autonomy_level"]) for h in history]
        assistance_label = "Assistance Requirement (Fading Scale)"

    # 1. Learner Autonomy Curve (Green)
    fig.add_trace(go.Scatter(
        x=sessions,
        y=autonomy_levels,
        mode="lines+markers",
        name="Learner Autonomy (Level 0–4)",
        line=dict(color="#10B981", width=3),
        marker=dict(size=8, color="#10B981"),
        hovertemplate="Session %{x}<br>Autonomy Tier: %{y}<extra></extra>"
    ))

    # 2. AI Assistance Dependence (Fading Scaffolding - Red Dashed)
    fig.add_trace(go.Scatter(
        x=sessions,
        y=assistance_needed,
        mode="lines+markers",
        name=assistance_label,
        line=dict(color="#EF4444", width=2.5, dash="dash"),
        marker=dict(size=7, color="#EF4444", symbol="square"),
        hovertemplate="Session %{x}<br>Assistance Score: %{y}<extra></extra>"
    ))

    # Layout styling matching Gudanta dark or crisp light theme
    fig.update_layout(
        title="<b>Decreasing Dependence Curve</b> (Empirical Telemetry)",
        title_font=dict(size=14, color="#F8FAFC" if is_dark else "#0F172A"),
        template="plotly_dark" if is_dark else "plotly_white",
        paper_bgcolor="#111C2E" if is_dark else "#FFFFFF",
        plot_bgcolor="#0B1220" if is_dark else "#F8FAFC",
        font=dict(family="Segoe UI, sans-serif", color="#94A3B8" if is_dark else "#475569"),
        xaxis=dict(
            title="Learning Sessions / Interaction Steps",
            gridcolor="#1E293B" if is_dark else "#E2E8F0",
            zerolinecolor="#334155" if is_dark else "#CBD5E1",
            dtick=1
        ),
        yaxis=dict(
            title="Autonomy Tier",
            gridcolor="#1E293B" if is_dark else "#E2E8F0",
            zerolinecolor="#334155" if is_dark else "#CBD5E1",
            tickvals=[0, 1, 2, 3, 4],
            ticktext=["L0: Do for me", "L1: Do+explain", "L2: Prompt me", "L3: Check work", "L4: Hands-off"]
        ),
        margin=dict(l=85, r=25, t=45, b=45),
        height=300,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            bgcolor="rgba(17, 28, 46, 0.8)" if is_dark else "rgba(255, 255, 255, 0.9)",
            bordercolor="#334155" if is_dark else "#E2E8F0",
            borderwidth=1
        )
    )

    return fig
