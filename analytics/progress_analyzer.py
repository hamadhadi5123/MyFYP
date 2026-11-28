"""
Progress Analyzer for DataMind.
Unified analytical facade aggregating learning metrics, decreasing dependence,
probability calibration, and autonomy trajectory for supervisor dashboards.
"""

from typing import Dict, Any, List, Optional
import sqlite3
import plotly.graph_objects as go
import pandas as pd

from analytics.learning_metrics import (
    calculate_independent_success_rate,
    calculate_skill_improvement,
    calculate_skill_mastery_breakdown
)
from analytics.dependency_metrics import (
    calculate_assistance_dependency_rate,
    calculate_session_assistance_trajectory
)
from analytics.calibration_metrics import (
    compute_calibration_curve_data,
    calculate_aggregate_brier_score,
    calculate_confidence_calibration
)
from analytics.autonomy_metrics import (
    calculate_autonomy_distribution,
    calculate_autonomy_progression_series
)
from database.repositories import (
    LearnerStateRepository,
    AttemptRepository,
    AutonomyEventRepository,
    SkillRepository
)


class ProgressAnalyzer:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.state_repo = LearnerStateRepository(conn)
        self.attempt_repo = AttemptRepository(conn)
        self.event_repo = AutonomyEventRepository(conn)
        self.skill_repo = SkillRepository(conn)

    def generate_full_report(self, user_id: int) -> Dict[str, Any]:
        """Aggregate all scientific evaluation metrics for learner dashboard."""
        skills = self.state_repo.get_all_for_user(user_id)
        attempts = self.attempt_repo.get_history_for_user(user_id)
        events = self.event_repo.get_events_for_user(user_id)

        isr = calculate_independent_success_rate(attempts)
        adr = calculate_assistance_dependency_rate(attempts)
        brier = calculate_aggregate_brier_score(attempts)
        cal_meta = calculate_confidence_calibration(attempts)
        mastery = calculate_skill_mastery_breakdown(skills, attempts)
        autonomy_dist = calculate_autonomy_distribution(attempts)
        trajectory = calculate_session_assistance_trajectory(attempts)
        prog_series = calculate_autonomy_progression_series(attempts)

        return {
            "user_id": user_id,
            "total_attempts": len(attempts),
            "independent_success_rate": isr,
            "assistance_dependency_rate": adr,
            "brier_score": brier,
            "confidence_calibration": cal_meta,
            "skill_mastery": mastery,
            "autonomy_distribution": autonomy_dist,
            "assistance_trajectory": trajectory,
            "progression_series": prog_series,
            "events_count": len(events)
        }

    # =========================================================================
    # Visual Chart Generators (Plotly)
    # =========================================================================

    @staticmethod
    def build_skill_mastery_chart(mastery_data: List[Dict[str, Any]]) -> go.Figure:
        """Horizontal bar chart showing empirical success probability per skill."""
        if not mastery_data:
            fig = go.Figure()
            fig.update_layout(title="No Skill Data Available")
            return fig

        df_m = pd.DataFrame(mastery_data)
        colors = ["#EF4444" if p < 0.3 else ("#F97316" if p < 0.5 else ("#3B82F6" if p < 0.7 else ("#8B5CF6" if p < 0.85 else "#10B981"))) for p in df_m["probability"]]

        fig = go.Figure(go.Bar(
            x=df_m["probability"],
            y=df_m["skill_name"],
            orientation="h",
            marker=dict(color=colors),
            text=[f"{p:.1%} (Lvl {lvl})" for p, lvl in zip(df_m["probability"], df_m["current_level"])],
            textposition="auto"
        ))
        fig.update_layout(
            title="🧠 Per-Skill Mastery Probability (Beta-Binomial)",
            xaxis=dict(title="Empirical Success Probability P(Success)", range=[0, 1.05]),
            yaxis=dict(title=""),
            height=320,
            margin=dict(l=20, r=20, t=40, b=20),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#94A3B8")
        )
        return fig

    @staticmethod
    def build_autonomy_progression_chart(prog_series: List[Dict[str, Any]]) -> go.Figure:
        """Line chart showing transfer of responsibility over attempt timeline."""
        if not prog_series:
            fig = go.Figure()
            fig.update_layout(title="No Attempt History")
            return fig

        df_p = pd.DataFrame(prog_series)
        fig = go.Figure()

        # Autonomy Level
        fig.add_trace(go.Scatter(
            x=df_p["attempt_number"],
            y=df_p["autonomy_level"],
            mode="lines+markers",
            name="Active Autonomy Level",
            line=dict(color="#10B981", width=3),
            marker=dict(size=8)
        ))

        # Recommended Level
        fig.add_trace(go.Scatter(
            x=df_p["attempt_number"],
            y=df_p["recommended_level"],
            mode="lines",
            name="AI Recommended Level",
            line=dict(color="#3B82F6", width=2, dash="dash")
        ))

        fig.update_layout(
            title="📈 Autonomy Progression (Scaffolding Fading Over Attempts)",
            xaxis=dict(title="Chronological Attempt Number"),
            yaxis=dict(title="Autonomy Dial Level", range=[-0.5, 4.5], tickvals=[0, 1, 2, 3, 4]),
            height=320,
            margin=dict(l=20, r=20, t=40, b=20),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#94A3B8")
        )
        return fig

    @staticmethod
    def build_calibration_curve_chart(attempts: List[Dict[str, Any]]) -> go.Figure:
        """Reliability calibration curve comparing predicted vs observed success."""
        bins = compute_calibration_curve_data(attempts, num_bins=5)
        fig = go.Figure()

        # Perfect calibration line
        fig.add_trace(go.Scatter(
            x=[0, 1],
            y=[0, 1],
            mode="lines",
            name="Ideal Calibration",
            line=dict(color="#64748B", dash="dot")
        ))

        # Observed empirical bins
        valid_bins = [b for b in bins if b["empirical_success_rate"] is not None]
        if valid_bins:
            fig.add_trace(go.Scatter(
                x=[b["predicted_mean"] for b in valid_bins],
                y=[b["empirical_success_rate"] for b in valid_bins],
                mode="lines+markers",
                name="DataMind Empirical",
                line=dict(color="#F59E0B", width=3),
                marker=dict(size=9)
            ))

        fig.update_layout(
            title="🎯 Probability Reliability Diagram (Brier Calibration)",
            xaxis=dict(title="Mean Predicted Probability", range=[0, 1.05]),
            yaxis=dict(title="Empirical Success Rate", range=[0, 1.05]),
            height=320,
            margin=dict(l=20, r=20, t=40, b=20),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#94A3B8")
        )
        return fig
