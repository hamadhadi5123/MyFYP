"""
Learning Progress & Research Metrics Page for DataMind.
Visualizes the Decreasing Dependence Curve, Beta-Binomial skill states,
probability calibration, and autonomy audit history under Wood, Bruner & Ross (1976).
"""

import streamlit as st
import pandas as pd

from database.connection import get_db_connection
from database.repositories import (
    LearnerStateRepository,
    AttemptRepository,
    AutonomyEventRepository,
    SkillRepository
)
from ui.components.charts import render_decreasing_dependence_curve
from analytics.progress_analyzer import ProgressAnalyzer
from learner.prediction_error import calculate_aggregate_brier_score
import config


def render_learning_progress():
    user_id = st.session_state.get("user_id")

    st.markdown("## 🎓 Learning Analytics & Research Metrics")
    st.caption("Theoretical Basis: Wood, Bruner & Ross (1976) — Scaffolding Fading and Decreasing Dependence.")

    conn = get_db_connection()
    try:
        analyzer = ProgressAnalyzer(conn)
        state_repo = LearnerStateRepository(conn)
        attempt_repo = AttemptRepository(conn)
        event_repo = AutonomyEventRepository(conn)

        skills = state_repo.get_all_for_user(user_id)
        attempts = attempt_repo.get_history_for_user(user_id)
        events = event_repo.get_events_for_user(user_id)
        report = analyzer.generate_full_report(user_id)
    finally:
        conn.close()

    # 1. Headline Research Metrics (Honest Empty State vs Empirical Telemetry)
    if not attempts:
        st.markdown(
            """
            <div class="dm-card" style="padding: 24px; border-left: 4px solid #2563EB;">
                <h4 style="margin:0 0 8px 0; color:#2563EB;">🚀 Empirical Telemetry Ready</h4>
                <p style="margin:0; font-size:14px; color:#64748B;">
                    No verified task attempts have been recorded for your account yet.
                    To generate your <b>Decreasing Dependence Curve</b> and compute your <b>Brier Calibration Score</b>,
                    head over to the <b>AI Co-Pilot</b> tab and submit your first analytical task!
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )
    else:
        isr = report["independent_success_rate"]
        adr = report["assistance_dependency_rate"]
        brier = report["brier_score"]
        cal_meta = report["confidence_calibration"]

        m1, m2, m3, m4, m5 = st.columns(5)
        with m1:
            st.metric("Independent Success", f"{isr:.1f}%", help="ISR = (Independent Successful Tasks / Total Independent Tasks) * 100")
        with m2:
            st.metric("Assistance Dependency", f"{adr:.1f}%", help="ADR = (Assisted Attempts / Total Attempts) * 100 (Lower indicates fading)", delta=f"-{100-adr:.1f}% unaided", delta_color="inverse")
        with m3:
            st.metric("Total Attempts", f"{report['total_attempts']}", help="All problem-solving attempts recorded")
        with m4:
            st.metric("Avg Confidence", f"{cal_meta['average_confidence']:.1f} / 5", help="Self-rated subjective certainty")
        with m5:
            st.metric("Brier Calibration", f"{brier:.3f}", help="Mean squared error (P(Success) - y)². Lower score = better model calibration (0.00 is optimal).")

        # Metacognitive awareness status banner
        st.markdown(
            f"""
            <div class="dm-card" style="padding: 10px 16px; margin: 10px 0; border-left: 3px solid #3B82F6;">
                <span style="font-size:13px; color:#94A3B8;">🎯 <b>Metacognitive Calibration Status:</b></span>
                <span style="font-size:13px; font-weight:600; color:#38BDF8; margin-left:8px;">{cal_meta['calibration_status']}</span>
                <span style="font-size:12px; color:#64748B; margin-left:12px;">(Overconfidence: {cal_meta['overconfidence_rate']}% | Underconfidence: {cal_meta['underconfidence_rate']}%)</span>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    # 2. Charts: Decreasing Dependence Curve & Autonomy Progression
    col_c1, col_c2 = st.columns(2)
    with col_c1:
        st.markdown("<div class='dm-card'>", unsafe_allow_html=True)
        fig_dep = render_decreasing_dependence_curve(attempts)
        st.plotly_chart(fig_dep, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with col_c2:
        st.markdown("<div class='dm-card'>", unsafe_allow_html=True)
        fig_prog = analyzer.build_autonomy_progression_chart(report["progression_series"])
        st.plotly_chart(fig_prog, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    # 3. Charts: Per-Skill Mastery & Reliability Calibration Diagram
    col_c3, col_c4 = st.columns(2)
    with col_c3:
        st.markdown("<div class='dm-card'>", unsafe_allow_html=True)
        fig_skill = analyzer.build_skill_mastery_chart(report["skill_mastery"])
        st.plotly_chart(fig_skill, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with col_c4:
        st.markdown("<div class='dm-card'>", unsafe_allow_html=True)
        fig_cal = analyzer.build_calibration_curve_chart(attempts)
        st.plotly_chart(fig_cal, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    # 4. Per-Skill Beta-Binomial Learner States
    st.markdown("### 🧠 Per-Skill Beta-Binomial Mastery States")
    st.caption("Conjugate Beta-Binomial parameter updates per student per skill (Prior: α=2.0, β=2.0).")
    skill_rows = []
    for s in skills:
        a = float(s["alpha"])
        b = float(s["beta"])
        p = float(s["predicted_probability"])
        lvl = int(s["current_level"])
        rec = int(s["recommended_level"])
        lvl_info = config.AUTONOMY_LEVELS.get(lvl, config.AUTONOMY_LEVELS[2])

        status = "🏆 Independent" if lvl >= 3 else ("💡 Guided" if lvl >= 2 else "🛠️ Assisted")

        # Resilient category lookup across DB join and config.CORE_SKILLS
        cat = s.get("category")
        if not cat:
            cat = next(
                (c.get("category") for c in config.CORE_SKILLS 
                 if str(c.get("id")) == str(s.get("skill_id")) or c.get("code") == s.get("skill_code")),
                "Data Analysis"
            )

        skill_rows.append({
            "Code": s.get("skill_code", "S?"),
            "Skill Domain": s.get("skill_name", "Skill"),
            "Category": cat,
            "Alpha (α)": f"{a:.1f}",
            "Beta (β)": f"{b:.1f}",
            "P(Success)": f"{p * 100:.1f}%",
            "Current Dial": f"L{lvl}: {lvl_info['short_name']}",
            "AI Recommended": f"Level {rec}",
            "Mastery Status": status
        })

    if skill_rows:
        df_skills = pd.DataFrame(skill_rows)
        st.dataframe(df_skills, use_container_width=True, hide_index=True)

    # 5. Recent Autonomy Transition Audit Log
    st.markdown("### 📋 Autonomy Transition Audit Events")
    if not events:
        st.caption("No autonomy level transitions recorded yet. Changes in recommended or selected levels will appear here.")
    else:
        event_rows = []
        for e in events:
            event_rows.append({
                "Timestamp": e["created_at"],
                "Skill": f"{e['skill_code']}: {e['skill_name']}",
                "Previous Level": f"Level {e['previous_level']}",
                "New Level": f"Level {e['new_level']}",
                "Transition Reason": e["reason"]
            })
        st.dataframe(pd.DataFrame(event_rows), use_container_width=True, hide_index=True)
