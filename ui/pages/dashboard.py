"""
Dashboard Page for DataMind.
Displays student welcome, headline progress metrics, quick actions, and recent datasets.
"""

import streamlit as st
import pandas as pd
from database.connection import get_db_connection
from database.repositories import DatasetRepository, LearnerStateRepository, AttemptRepository
from ui.components.charts import render_decreasing_dependence_curve
import config


def render_dashboard():
    user_id = st.session_state.get("user_id")
    full_name = st.session_state.get("full_name", "Student")

    # Header
    st.markdown(
        f"""
        <div style="margin-bottom: 24px;">
            <h1 style="margin: 0; font-size: 28px;">Welcome back, <span class="dm-accent-title">{full_name}</span>! 👋</h1>
            <p style="color: #94A3B8; margin-top: 4px; font-size: 14px;">
                Capability-Preserving AI Co-Pilot — An AI that upskills you instead of deskilling you.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    conn = get_db_connection()
    try:
        ds_repo = DatasetRepository(conn)
        state_repo = LearnerStateRepository(conn)
        attempt_repo = AttemptRepository(conn)

        datasets = ds_repo.get_for_user(user_id)
        skills_state = state_repo.get_all_for_user(user_id)
        attempts = attempt_repo.get_history_for_user(user_id)
    finally:
        conn.close()

    # Stat Cards Row
    total_datasets = len(datasets)
    total_attempts = len(attempts)
    successful_attempts = sum(1 for a in attempts if a["actual_outcome"] == 1)
    success_rate = (successful_attempts / total_attempts * 100) if total_attempts > 0 else 0.0

    avg_level = (
        sum(s["current_level"] for s in skills_state) / len(skills_state)
        if skills_state else 2.0
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(
            f"""
            <div class="dm-stat-card">
                <div class="dm-stat-lbl">📁 Datasets</div>
                <div class="dm-stat-val">{total_datasets}</div>
                <div style="font-size:11px; color:#94A3B8; margin-top:4px;">Uploaded & ready</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with c2:
        st.markdown(
            f"""
            <div class="dm-stat-card">
                <div class="dm-stat-lbl">⚡ Tasks Solved</div>
                <div class="dm-stat-val">{total_attempts}</div>
                <div style="font-size:11px; color:#10B981; margin-top:4px;">Verified attempts</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with c3:
        st.markdown(
            f"""
            <div class="dm-stat-card">
                <div class="dm-stat-lbl">🎯 Mean Autonomy</div>
                <div class="dm-stat-val">Level {avg_level:.1f}</div>
                <div style="font-size:11px; color:#60A5FA; margin-top:4px;">Across 6 core skills</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with c4:
        st.markdown(
            f"""
            <div class="dm-stat-card">
                <div class="dm-stat-lbl">🏆 Success Rate</div>
                <div class="dm-stat-val">{success_rate:.0f}%</div>
                <div style="font-size:11px; color:#F59E0B; margin-top:4px;">Independent accuracy</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)

    # Middle Row: Quick Actions & Decreasing Dependence Curve
    col_left, col_right = st.columns([1, 1.4])

    with col_left:
        st.markdown("<div class='dm-card'>", unsafe_allow_html=True)
        st.markdown("### ⚡ Quick Navigation")
        st.write("Select an action to continue your data analysis journey:")

        q1, q2 = st.columns(2)
        with q1:
            if st.button("📁 Upload Dataset", use_container_width=True):
                st.session_state["current_page"] = "Datasets"
                st.rerun()
            if st.button("🔬 Data Analysis", use_container_width=True):
                st.session_state["current_page"] = "Analysis"
                st.rerun()
        with q2:
            if st.button("🤖 AI Co-Pilot", use_container_width=True):
                st.session_state["current_page"] = "AI Co-Pilot"
                st.rerun()
            if st.button("📈 Learning Curve", use_container_width=True):
                st.session_state["current_page"] = "Learning Progress"
                st.rerun()

        st.markdown("---")
        active_name = st.session_state.get("active_dataset_name")
        if active_name:
            st.success(f"📊 Active Workspace Dataset: **{active_name}**")
        else:
            st.info("💡 Tip: Upload `student_data.csv` to test the end-to-end Missing Values task.")
        st.markdown("</div>", unsafe_allow_html=True)

    with col_right:
        st.markdown("<div class='dm-card'>", unsafe_allow_html=True)
        st.markdown("### 📉 Decreasing Dependence Preview")
        if not attempts:
            is_dark = (st.session_state.get("theme", "dark") == "dark")
            card_bg = "rgba(17, 28, 46, 0.55)" if is_dark else "rgba(240, 247, 255, 0.7)"
            card_brd = "#1E293B" if is_dark else "#DBEAFE"
            txt_hdr = "#F8FAFC" if is_dark else "#0F172A"
            txt_sub = "#94A3B8" if is_dark else "#64748B"
            st.markdown(
                f"""
                <div style="background: {card_bg}; border: 1px dashed {card_brd}; border-radius: 12px; padding: 26px 20px; text-align: center; margin-bottom: 12px;">
                    <div style="font-size: 32px; margin-bottom: 6px;">📉</div>
                    <div style="font-size: 15px; font-weight: 700; color: {txt_hdr}; margin-bottom: 6px;">
                        No Practice Sessions Recorded Yet
                    </div>
                    <p style="color: {txt_sub}; font-size: 13px; line-height: 1.5; margin: 0 auto 14px auto; max-width: 380px;">
                        As you complete practice tasks in the <b>AI Co-Pilot</b>, DataMind plots your increasing student autonomy (green) and fading AI assistance (red) here.
                    </p>
                    <div style="display: flex; gap: 8px; justify-content: center; flex-wrap: wrap;">
                        <span style="font-size: 11px; font-weight: 600; background: rgba(16, 185, 129, 0.15); color: #10B981; border: 1px solid rgba(16, 185, 129, 0.3); border-radius: 20px; padding: 3px 10px;">🟢 Learner Autonomy</span>
                        <span style="font-size: 11px; font-weight: 600; background: rgba(239, 68, 68, 0.15); color: #EF4444; border: 1px solid rgba(239, 68, 68, 0.3); border-radius: 20px; padding: 3px 10px;">🔴 Fading Assistance</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
            if st.button("🚀 Start Practice in AI Co-Pilot", use_container_width=True, type="primary"):
                st.session_state["current_page"] = "AI Co-Pilot"
                st.rerun()
        else:
            fig = render_decreasing_dependence_curve(attempts)
            st.plotly_chart(fig, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    # Bottom Row: Recent Datasets
    st.markdown("### 📄 Recent Datasets")
    if not datasets:
        st.markdown(
            """
            <div style="background:#111C2E; border:1px dashed #334155; border-radius:10px; padding:24px; text-align:center;">
                <p style="color:#94A3B8; margin:0;">No datasets uploaded yet. Click 'Upload Dataset' above or load sample data in the Datasets tab.</p>
            </div>
            """,
            unsafe_allow_html=True
        )
    else:
        ds_data = [
            {
                "Filename": d["filename"],
                "Format": d["file_type"].upper(),
                "Rows": f"{d['row_count']:,}",
                "Columns": d["column_count"],
                "Size (KB)": f"{d['file_size']/1024:.1f}",
                "Uploaded At": str(d["created_at"])[:16]
            }
            for d in datasets[:5]
        ]
        st.dataframe(pd.DataFrame(ds_data), use_container_width=True)
