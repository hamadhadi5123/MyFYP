"""
AI Co-Pilot Page for DataMind.
Integrates 5-Level Autonomy Dial, Beta-Binomial Scaffolding with Evidence Gating,
conversation persistence, dynamic multi-skill task evaluation (S1 to S6), and real assistance telemetry.
"""

import streamlit as st
import pandas as pd
from pathlib import Path
import html

from database.connection import get_db_connection
from database.repositories import (
    SkillRepository,
    ConversationRepository,
    LearnerStateRepository,
    DatasetRepository
)
from learner.learner_model import LearnerModel
from learner.probability import calculate_probability
from learner.difficulty_estimator import estimate_task_difficulty, get_difficulty_metadata
from ai.planner import AIPlanner
from data_engine.dataset_loader import load_dataframe
from core.task_manager import (
    evaluate_s1_inspection_task,
    evaluate_s2_missing_values_task,
    evaluate_s3_duplicates_task,
    evaluate_s4_descriptive_task,
    evaluate_s5_visualization_task,
    evaluate_s6_correlation_task
)
from ui.components.autonomy_dial import render_autonomy_dial
from ui.components.explanation_deck import render_explanation_deck
from learner.pheromone_scoreboard import PheromoneScoreboard
import config


def render_copilot():
    user_id = st.session_state.get("user_id")

    st.markdown("## 🤖 AI Educational Co-Pilot")
    st.caption("Theoretical Foundation: Wood, Bruner & Ross (1976) — Contingency, Fading, and Transfer of Responsibility.")

    conn = get_db_connection()
    try:
        skill_repo = SkillRepository(conn)
        conv_repo = ConversationRepository(conn)
        learner = LearnerModel(conn)

        skills = skill_repo.get_all()
        if not skills:
            st.error("No skills configured in database.")
            return

        skill_options = {s["skill_code"]: f"{s['skill_code']}: {s['skill_name']}" for s in skills}
        selected_code = st.selectbox(
            "Target Skill Domain:",
            list(skill_options.keys()),
            format_func=lambda c: skill_options[c],
            index=0  # Default S1: Dataset Inspection
        )
        selected_skill = next(s for s in skills if s["skill_code"] == selected_code)
        skill_id = selected_skill["id"]

        # Fetch learner state for this skill
        state = learner.get_skill_state(user_id, skill_id)
        alpha = float(state["alpha"])
        beta = float(state["beta"])
        prob = calculate_probability(alpha, beta)
        recom_lvl = int(state.get("recommended_level", 1))
        curr_lvl = int(state.get("current_level", recom_lvl))
        override_key = f"copilot_level_override_{selected_code}"
        active_lvl = st.session_state.get(override_key, curr_lvl)

        # Check active experimental condition (Between-Subject RCT)
        fading_active = st.session_state.get("fading_enabled", config.FADING_ENABLED)
        if not fading_active:
            st.info("🛡️ **Control Group Condition (Fading OFF):** Autonomy Dial is locked at baseline Level 1 (Do + Explain / ChatGPT mode) for randomized controlled trial evaluation.")
            active_lvl = config.CONTROL_FIXED_LEVEL
            recom_lvl = config.CONTROL_FIXED_LEVEL

        # Autonomy Dial Widget
        chosen_lvl = render_autonomy_dial(
            skill_name=selected_skill["skill_name"],
            recommended_level=recom_lvl,
            current_selected_level=active_lvl,
            prob_percent=prob * 100,
            key_prefix=f"copilot_{selected_code}"
        )
        if fading_active and chosen_lvl != active_lvl:
            st.session_state[override_key] = chosen_lvl
            learner.set_user_level(user_id, skill_id, chosen_lvl, reason="Student manual dial selection")
            st.rerun()

        # Active Dataset
        active_path = st.session_state.get("active_dataset_path")
        active_name = st.session_state.get("active_dataset_name")
        df = None
        if active_path and Path(active_path).exists():
            try:
                df = load_dataframe(active_path)
                st.info(f"📊 Active Workspace Dataset: **{html.escape(str(active_name))}** ({len(df):,} rows)")
            except Exception:
                pass
        else:
            st.warning("⚠️ No active dataset selected. Go to **Datasets** to select one for live data-backed responses.")

        # Track session assistance requests
        if "copilot_assistance_count" not in st.session_state:
            st.session_state["copilot_assistance_count"] = 0

        # Layout: Chat Interface (Left) & Task Evaluation Panel (Right)
        col_chat, col_task = st.columns([1.6, 1.2])

        with col_chat:
            st.markdown("### 💬 Scaffolding Dialogue")

            # Conversation Messages
            conv_id = conv_repo.get_or_create(user_id, st.session_state.get("active_dataset_id"))
            messages = conv_repo.get_messages(conv_id)

            chat_container = st.container(height=380)
            with chat_container:
                if not messages:
                    st.markdown(
                        f"""
                        <div class="dm-card" style="padding:16px;">
                            <span style="color:#2563EB; font-weight:700;">👋 AI Co-Pilot Ready:</span>
                            <p style="font-size:13px; margin-top:6px;">
                                Ask questions regarding <b>{html.escape(selected_skill['skill_name'])}</b>.
                                Scaffolding is currently calibrated to <b>Level {chosen_lvl} ({config.AUTONOMY_LEVELS[chosen_lvl]['name']})</b>.
                            </p>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                for msg in messages:
                    role_color = "#2563EB" if msg["role"] == "user" else config.AUTONOMY_LEVELS[msg.get("autonomy_level", 2)]["badge_color"]
                    role_icon = "👤 You" if msg["role"] == "user" else f"🤖 Co-Pilot (Level {msg.get('autonomy_level', 2)})"
                    safe_content = html.escape(str(msg["content"])).replace("\n", "<br>")
                    st.markdown(
                        f"""
                        <div style="margin-bottom:12px; padding:10px 14px; border-left:3px solid {role_color}; border-radius:6px;" class="dm-card">
                            <div style="font-size:11px; font-weight:700; color:{role_color};">{role_icon}</div>
                            <div style="font-size:13px; margin-top:4px;">{safe_content}</div>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

            # Contextual Prompt Chips matching active skill
            c_p1, c_p2 = st.columns(2)
            prompt_to_send = None
            if selected_code == "S1":
                with c_p1:
                    if st.button("❓ Inspect Shape & Types", use_container_width=True):
                        prompt_to_send = "Please inspect dataset dimensions and column data types."
                with c_p2:
                    if st.button("📋 Check Head Records", use_container_width=True):
                        prompt_to_send = "df.info(); df.head(3)"
            elif selected_code == "S2":
                with c_p1:
                    if st.button("❓ Find Missing Values", use_container_width=True):
                        prompt_to_send = "Please identify the missing values in my dataset."
                with c_p2:
                    if st.button("📝 Check My Imputation", use_container_width=True):
                        prompt_to_send = "df.fillna(df.mean())"
            elif selected_code == "S3":
                with c_p1:
                    if st.button("❓ Check Duplicates", use_container_width=True):
                        prompt_to_send = "Check if there are any duplicate rows."
                with c_p2:
                    if st.button("🧹 Deduplicate Code", use_container_width=True):
                        prompt_to_send = "df.drop_duplicates()"
            elif selected_code == "S4":
                with c_p1:
                    if st.button("📊 Calculate Summary Stats", use_container_width=True):
                        prompt_to_send = "Calculate mean, median, and standard deviation for numeric columns."
                with c_p2:
                    if st.button("📈 Check Skewness", use_container_width=True):
                        prompt_to_send = "Is the data distribution skewed or symmetric?"
            elif selected_code == "S5":
                with c_p1:
                    if st.button("📉 Recommend Chart", use_container_width=True):
                        prompt_to_send = "Which visualization is best for continuous variables?"
                with c_p2:
                    if st.button("📦 Outlier Box Plot", use_container_width=True):
                        prompt_to_send = "px.box(df, y=column)"
            else:  # S6
                with c_p1:
                    if st.button("🔗 Compute Correlation", use_container_width=True):
                        prompt_to_send = "Compute Pearson correlation between numeric variables."
                with c_p2:
                    if st.button("⚠️ Causation Check", use_container_width=True):
                        prompt_to_send = "Does high correlation between two variables prove causation?"

            # Input field
            user_input = st.text_input("Ask a question or enter code:", key="copilot_chat_input")
            if st.button("Send to Co-Pilot", type="primary") or prompt_to_send:
                query = prompt_to_send if prompt_to_send else user_input
                if query.strip():
                    # Increment assistance request counter
                    st.session_state["copilot_assistance_count"] += 1

                    # Save user message
                    conv_repo.add_message(conv_id, "user", query, chosen_lvl)

                    # Plan and generate response
                    planner = AIPlanner(conn)
                    plan_result = planner.plan_and_respond(
                        query=query,
                        autonomy_level=chosen_lvl,
                        skill_code=selected_code,
                        skill_name=selected_skill["skill_name"],
                        user_id=user_id,
                        conversation_id=conv_id,
                        dataset_id=st.session_state.get("active_dataset_id"),
                        user_role=st.session_state.get("user_role", "student"),
                        df=df
                    )
                    # Save AI message
                    conv_repo.add_message(conv_id, "assistant", plan_result["response"], chosen_lvl)
                    if plan_result.get("is_security_refusal"):
                        st.toast("🚨 Prompt injection flagged by enterprise security guardrail!", icon="🛡️")
                    st.rerun()

            if st.button("Clear Chat History", use_container_width=True):
                conv_repo.clear_messages(conv_id)
                st.session_state["copilot_assistance_count"] = 0
                st.rerun()

        # Dynamic Skill-Specific Task Submission Panel
        with col_task:
            st.markdown("### 📝 Verified Task Submission")
            st.caption(f"Task for **{selected_skill['skill_name']}** ({selected_code})")

            # Display persistent evaluation feedback from last submission if available
            last_eval = st.session_state.get(f"last_copilot_eval_{selected_code}")
            if last_eval:
                card_border = "#10B981" if last_eval["is_success"] else "#EF4444"
                status_icon = "✅ Evaluated: Success" if last_eval["is_success"] else "⚠️ Evaluated: Needs Revision"
                st.markdown(
                    f"""
                    <div class="dm-card" style="border-left: 4px solid {card_border}; margin-bottom:14px; padding:12px 14px;">
                        <span style="font-weight:700; color:{card_border};">{status_icon}</span>
                        <div style="font-size:12px; margin:4px 0 8px 0; color:#E2E8F0;">{html.escape(last_eval['eval_msg'])}</div>
                        <div style="font-size:11px; color:#94A3B8; border-top:1px solid #1E293B; padding-top:6px;">
                            🤖 <b>Learner Model Update:</b> Probability <b>{last_eval['prob_val']*100:.1f}%</b> | Brier Error: <b>{last_eval['brier_val']:.3f}</b><br>
                            🎯 <b>Model Active Level:</b> <b>Level {last_eval['next_lvl']} ({config.AUTONOMY_LEVELS[last_eval['next_lvl']]['name']})</b><br>
                            ℹ️ <i>{html.escape(last_eval['reason_val'])}</i>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            avail_cols = list(df.columns) if df is not None else ["ColA", "ColB", "ColC"]
            num_cols = list(df.select_dtypes(include=["number"]).columns) if df is not None else ["ColA"]

            # Skill-Specific Forms
            if selected_code == "S1":
                st.markdown("<div class='dm-card'><b>Task S1: Dataset Inspection</b><br><small>Inspect and report dataset dimensions and column types.</small></div>", unsafe_allow_html=True)
                s_rows = st.number_input("Total Rows:", min_value=0, value=len(df) if df is not None else 0)
                s_cols = st.number_input("Total Columns:", min_value=0, value=len(avail_cols))
                s_num = st.number_input("Total Numerical Columns:", min_value=0, value=len(num_cols))

            elif selected_code == "S2":
                st.markdown("<div class='dm-card'><b>Task S2: Missing Value Strategy</b><br><small>Identify null columns and select imputation approach.</small></div>", unsafe_allow_html=True)
                identified_cols = st.multiselect("Columns with missing data:", avail_cols, default=[])
                strategy = st.selectbox("Handling Strategy:", ["Impute with Mean", "Impute with Median", "Drop all rows with missing values"])

            elif selected_code == "S3":
                st.markdown("<div class='dm-card'><b>Task S3: Duplicate Detection</b><br><small>Count duplicate rows and choose action.</small></div>", unsafe_allow_html=True)
                s_dup_count = st.number_input("Number of Duplicate Rows:", min_value=0, value=0)
                s_dup_action = st.selectbox("Action on Duplicates:", ["Drop Duplicates (df.drop_duplicates())", "Keep All Rows"])

            elif selected_code == "S4":
                st.markdown("<div class='dm-card'><b>Task S4: Descriptive Statistics</b><br><small>Compute central tendency and identify skewness.</small></div>", unsafe_allow_html=True)
                target_col = st.selectbox("Target Column:", num_cols if num_cols else avail_cols)
                s_mean = st.number_input("Estimated / Calculated Mean:", value=0.0)
                s_skew = st.selectbox("Distribution Shape:", ["Symmetric", "Right Skewed", "Left Skewed"])

            elif selected_code == "S5":
                st.markdown("<div class='dm-card'><b>Task S5: Data Visualization</b><br><small>Match variable type with appropriate Plotly chart.</small></div>", unsafe_allow_html=True)
                vis_col = st.selectbox("Variable to Visualize:", avail_cols)
                s_chart = st.selectbox("Recommended Chart:", ["Histogram", "Box Plot", "Scatter Plot", "Bar Chart"])

            else:  # S6
                st.markdown("<div class='dm-card'><b>Task S6: Correlation Interpretation</b><br><small>Interpret linear association and evaluate causation fallacy.</small></div>", unsafe_allow_html=True)
                c_col1 = st.selectbox("First Numeric Variable:", num_cols if num_cols else avail_cols, key="s6_c1")
                c_col2 = st.selectbox("Second Numeric Variable:", [c for c in num_cols if c != c_col1] if len(num_cols) > 1 else num_cols, key="s6_c2")
                s_dir = st.selectbox("Association Direction:", ["Positive", "Negative", "Near-Zero"])
                s_causation = st.selectbox("Does high correlation prove variable X caused variable Y?", ["No — correlation never proves causation", "Yes — high r means causation"])

            confidence = st.slider("Your Confidence (1 = Guessing, 5 = Absolute certainty):", 1, 5, 3)

            # Telemetry status indicator
            hints_used = st.session_state.get("copilot_assistance_count", 0)
            if chosen_lvl in (3, 4) and hints_used == 0:
                st.info("🛡️ **Mode: Independent Attempt.** Success will update your mastery $\\alpha$!")
            else:
                st.caption(f"ℹ️ Assistance events during session: `{hints_used}` (Scaffolding telemetry active)")

            if st.button("Submit Work for Evaluation", type="primary", use_container_width=True):
                if df is None:
                    st.error("Please load or select a dataset first from the Datasets page.")
                else:
                    # Evaluate based on active skill domain
                    if selected_code == "S1":
                        is_success, score, eval_msg = evaluate_s1_inspection_task(int(s_rows), int(s_cols), int(s_num), df)
                    elif selected_code == "S2":
                        is_success, score, eval_msg = evaluate_s2_missing_values_task(identified_cols, strategy, df)
                    elif selected_code == "S3":
                        is_success, score, eval_msg = evaluate_s3_duplicates_task(int(s_dup_count), s_dup_action, df)
                    elif selected_code == "S4":
                        is_success, score, eval_msg = evaluate_s4_descriptive_task(target_col, float(s_mean), s_skew, df)
                    elif selected_code == "S5":
                        is_success, score, eval_msg = evaluate_s5_visualization_task(vis_col, s_chart, df)
                    else:  # S6
                        is_success, score, eval_msg = evaluate_s6_correlation_task(c_col1, c_col2, s_dir, s_causation, df)

                    # Determine Evidence Type (Resolves Cold-Start Deadlock P0 #1)
                    if hints_used > 0:
                        ev_type = "solution_assisted_attempt" if chosen_lvl in (0, 1) else "hint_assisted_attempt"
                    else:
                        # Submitted without asking copilot for answers -> independent prediction evidence
                        ev_type = "prediction_attempt" if chosen_lvl in (0, 1) else "independent_attempt"

                    # Determine Task Difficulty Tier (1=Easy, 2=Medium, 3=Hard)
                    task_diff = estimate_task_difficulty(selected_code)

                    # Record attempt with evidence gating
                    result = learner.record_attempt(
                        user_id=user_id,
                        skill_id=skill_id,
                        actual_outcome=1 if is_success else 0,
                        autonomy_level=chosen_lvl,
                        student_confidence=confidence,
                        score=score,
                        dataset_id=st.session_state.get("active_dataset_id"),
                        assistance_count=hints_used,
                        evidence_type=ev_type,
                        task_difficulty=task_diff,
                        fading_enabled=fading_active
                    )

                    # Reset assistance count and clear manual override so model decision applies
                    st.session_state["copilot_assistance_count"] = 0
                    if override_key in st.session_state:
                        del st.session_state[override_key]

                    if is_success:
                        st.success(eval_msg)
                        # Reinforce pheromone trail if learner recently engaged with an explanation
                        recent_mod = st.session_state.get(f"active_modality_{selected_code}")
                        if recent_mod:
                            scoreboard = PheromoneScoreboard(conn)
                            scoreboard.record_success_reinforcement(user_id, recent_mod)
                    else:
                        st.warning(eval_msg)

                    # Telemetry summary
                    is_indep = (ev_type == "independent_attempt")
                    prob_val = result.get('probability', result.get('new_probability', prob))
                    reason_val = result.get('decision_reason', result.get('reason', ''))
                    brier_val = result.get('brier_score', 0.0)
                    next_lvl = result.get('next_level', chosen_lvl)

                    st.session_state[f"last_copilot_eval_{selected_code}"] = {
                        "is_success": is_success,
                        "eval_msg": eval_msg,
                        "is_indep": is_indep,
                        "prob_val": prob_val,
                        "reason_val": reason_val,
                        "brier_val": brier_val,
                        "next_lvl": next_lvl,
                        "task_diff": task_diff,
                        "ev_type": ev_type,
                        "rec_lvl": result.get("recommended_level", 0)
                    }
                    st.rerun()

        # Approach B: Parallel Explanation Variety Deck & Stigmergic Cognitive Scoreboard
        st.markdown("<div style='margin-top:24px;'></div>", unsafe_allow_html=True)
        render_explanation_deck(
            conn=conn,
            user_id=user_id,
            skill_code=selected_code,
            skill_id=skill_id,
            autonomy_level=chosen_lvl,
            key_prefix=f"copilot_deck_{selected_code}"
        )

    finally:
        conn.close()
