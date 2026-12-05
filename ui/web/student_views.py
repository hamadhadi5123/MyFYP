"""
Student & Shared Co-Pilot Views for DataMind Streamlit Web Edition.
Backed 100% by unified services.app_service.AppService for exact parity with Desktop UI.
"""

from __future__ import annotations
import html
import io
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from services.app_service import AppService, SKILL_MAP
from learner.explanation_bandit import ExplanationBandit, MODALITIES
from ui.pages.assessments import get_questions_for_phase, evaluate_causal_why_probe
from ui.web.theme_css import autonomy_dial_svg


def _owner_key(service: AppService) -> tuple[int, str] | None:
    u = service.get_current_user()
    if not u or not u.get("id"):
        return None
    return (int(u["id"]), service._get_effective_role(u))


def _chat_history(service: AppService) -> list[dict]:
    key = _owner_key(service)
    store = st.session_state.setdefault("web_chat_store", {})
    if key is None:
        return []
    return store.setdefault(key, [])


def render_student_dashboard(service: AppService) -> None:
    user = service.get_current_user() or {}
    full_name = user.get("full_name") or "Learner"
    arm = (user.get("study_arm") or "treatment").title()
    skills_data = service.get_all_skills_dial()

    st.markdown(
        f"""
        <div class="dm-hero-banner">
          <div style="font-size:22px; font-weight:800; color:var(--dm-text);">Welcome back, {html.escape(full_name)}</div>
          <div style="margin-top:6px;">
            <span style="background:var(--dm-primary-soft); color:var(--dm-primary-text); border:1px solid var(--dm-hero-border);
                         border-radius:6px; padding:4px 10px; font-size:12px; font-weight:700;">
              Study Group: {arm} Arm • Target: Maximize Self-Reliance
            </span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("Open Co-Pilot Workspace  →", type="primary"):
        st.session_state["web_nav"] = "copilot"
        st.rerun()

    avg_prob = sum(d.get("probability", 0.5) for d in skills_data) / max(len(skills_data), 1)
    dom_lvl = max((d.get("level", 0) for d in skills_data), default=0)
    total_streak = sum(int(d.get("streak", 0)) for d in skills_data)

    conn = service.get_connection()
    solved_cnt = 0
    try:
        uid = int(user.get("id") or 1)
        row = conn.execute("SELECT COUNT(*) FROM attempts WHERE user_id = ? AND actual_outcome = 1", (uid,)).fetchone()
        solved_cnt = int(row[0]) if row else 0
    except Exception:
        pass
    finally:
        service._close_conn_if_needed(conn)

    k1, k2, k3, k4 = st.columns(4)
    for col_box, lbl, val, sub in [
        (k1, "Independent Streak", f"{total_streak} Solves", "Verified unaided solves"),
        (k2, "Avg. Competence", f"{avg_prob * 100:.1f}%", "Bayesian S1–S6 average"),
        (k3, "Highest Dial Level", f"Level {dom_lvl}", "Contingent L0–L4 fading"),
        (k4, "Tasks Verified", f"{solved_cnt} Solved", "Ground-truth verified"),
    ]:
        with col_box:
            st.markdown(
                f"<div class='dm-kpi'><div class='dm-kpi-lbl'>{lbl}</div>"
                f"<div class='dm-kpi-val'>{val}</div><div class='dm-kpi-sub'>{sub}</div></div>",
                unsafe_allow_html=True,
            )

    st.markdown("### Core Skills Autonomy & Competence Map (S1 – S6)")
    for row_start in (0, 3):
        cols = st.columns(3)
        for idx, c in enumerate(cols):
            d = skills_data[row_start + idx]
            sc = d["skill_code"]
            pct = int(round(d["probability"] * 100))
            with c:
                st.markdown(
                    f"""
                    <div class="dm-card">
                      <div style="font-size:14px; font-weight:800; color:var(--dm-text);">{sc}: {html.escape(d['skill_name'])}</div>
                      <div style="margin:6px 0; font-size:12px; font-weight:700; color:var(--dm-primary-text);">
                        Level {d['level']} • {html.escape(d.get('level_name', ''))}
                      </div>
                      <div style="font-size:12px; color:var(--dm-sec); margin-bottom:6px;">Bayesian P(Mastery): {pct}%</div>
                      <div style="background:var(--dm-subtle); border-radius:4px; height:8px; width:100%;">
                        <div style="background:var(--dm-primary); border-radius:4px; height:8px; width:{pct}%;"></div>
                      </div>
                      <div style="font-size:11px; color:var(--dm-muted); margin-top:8px;">Streak: {d['streak']} independent solves</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if st.button(f"Practice {sc}  →", key=f"dash_prac_{sc}", use_container_width=True):
                    st.session_state["web_skill_code"] = sc
                    st.session_state["web_nav"] = "copilot"
                    st.rerun()


def render_copilot_workspace(service: AppService) -> None:
    user = service.get_current_user() or {}
    role = service._get_effective_role(user)
    is_educator = role in ("instructor", "admin")

    skills_list = list(SKILL_MAP.keys())
    curr_sk = st.session_state.get("web_skill_code", "S1")
    if curr_sk not in skills_list:
        curr_sk = "S1"

    col_left, col_right = st.columns([46, 54], gap="large")

    with col_left:
        sk_label = "Topic Reference (All 6 Skills S1–S6):" if is_educator else "Target Skill:"
        chosen_sk = st.selectbox(
            sk_label,
            skills_list,
            index=skills_list.index(curr_sk),
            format_func=lambda s: f"{s}: {SKILL_MAP[s]['name']}",
            key="web_copilot_skill_sel",
        )
        st.session_state["web_skill_code"] = chosen_sk

        if not is_educator:
            dial = service.get_dial_state(chosen_sk)
            st.markdown(autonomy_dial_svg(dial["level"], dial["probability"]), unsafe_allow_html=True)
        else:
            st.info("Instructor / Faculty Mode: Learner Autonomy Dial & skill-improvement exercises are disabled. Isolated Faculty Chat active.")

        history = _chat_history(service)
        chat_box = st.container(height=360)
        with chat_box:
            if not history:
                st.caption("Ask a conceptual question, inspect active datasets, or build quizzes (Faculty mode).")
            for entry in history:
                role_lbl = "You" if entry["sender"] == "user" else f"DataMind Co-Pilot ({entry.get('badge', '')})"
                cls_name = "dm-chat-user" if entry["sender"] == "user" else "dm-chat-bot"
                st.markdown(
                    f"<div class='{cls_name}'><b>{html.escape(role_lbl)}:</b><br>{entry['body']}</div>",
                    unsafe_allow_html=True,
                )

        q_ph = (
            "Ask to generate a quiz/exam paper, inspect S1–S6 concepts, or review student datasets..."
            if is_educator
            else "Ask Co-Pilot a conceptual or coding question..."
        )
        query_val = st.text_area("Prompt", placeholder=q_ph, height=74, label_visibility="collapsed", key="web_tutor_q")
        if st.button("Ask Tutor", type="primary", use_container_width=True, key="web_ask_btn"):
            if query_val.strip():
                with st.spinner("Thinking..."):
                    res = service.ask_tutor(
                        query=query_val.strip(),
                        skill_code=chosen_sk,
                        modality=st.session_state.get("web_modality", "procedural"),
                        student_code=None if is_educator else st.session_state.get(f"web_code_{chosen_sk}"),
                    )
                history.append({"sender": "user", "body": html.escape(query_val.strip()).replace("\n", "<br>")})
                badge = f"{role.title()} Mode" if is_educator else f"Level {res.get('level', 0)} • {str(res.get('modality', 'procedural')).title()}"
                cites = res.get("rag_citations") or []
                cite_txt = f"<hr style='margin:8px 0;'/><small>RAG Sources: {' • '.join(html.escape(c) for c in cites[:3])}</small>" if cites else ""
                body_html = html.escape(res.get("response", "")).replace("\n", "<br>") + cite_txt
                history.append({"sender": "bot", "badge": badge, "body": body_html})
                st.rerun()

    with col_right:
        if is_educator:
            st.markdown(f"#### Faculty Assistant — {chosen_sk}: {SKILL_MAP[chosen_sk]['name']}")
            df_act, ds_meta = service.get_active_dataset()
            if service.has_active_uploaded_dataset() and ds_meta and df_act is not None:
                st.caption(f"Inspecting Student Dataset: **{ds_meta.get('name')}** ({df_act.shape[0]:,} rows × {df_act.shape[1]} cols)")
            else:
                st.caption("Curriculum & Teaching Reference Workspace (Zero Student Skill Exercises)")

            b1, b2 = st.columns(2)
            with b1:
                if st.button("Generate Quiz (Selected Topic)", type="primary", use_container_width=True):
                    q = f"Create a structured quiz paper with MCQs, coding tasks, and Answer Key on {chosen_sk}."
                    res = service.ask_tutor(query=q, skill_code=chosen_sk, modality="procedural")
                    history.append({"sender": "user", "body": html.escape(q)})
                    history.append({"sender": "bot", "badge": f"{role.title()} Mode", "body": html.escape(res.get("response", "")).replace("\n", "<br>")})
                    st.rerun()
            with b2:
                if st.button("Full 6-Skill Exam Paper", use_container_width=True):
                    q = "Create a comprehensive exam paper with Answer Key covering all 6 core skills (S1-S6)."
                    res = service.ask_tutor(query=q, skill_code=chosen_sk, modality="procedural")
                    history.append({"sender": "user", "body": html.escape(q)})
                    history.append({"sender": "bot", "badge": f"{role.title()} Mode", "body": html.escape(res.get("response", "")).replace("\n", "<br>")})
                    st.rerun()

            st.code(
                f"# Faculty Canonical Reference — {chosen_sk}\n"
                f"# Select any student dataset from Datasets Manager to inspect its schema.\n"
                f"print(df.head())",
                language="python",
            )
            return

        # Student Task & Execution Sandbox
        task = service.get_current_task(chosen_sk)
        probe_id = task.get("probe_id")
        diff_lbl = task.get("difficulty_label", f"Tier {task.get('difficulty', 1)}")

        st.markdown(
            f"""
            <div class="dm-card">
              <div style="display:flex; justify-content:space-between; align-items:center;">
                <span style="font-size:15px; font-weight:800; color:var(--dm-text);">{html.escape(task.get('title', 'Active Task'))}</span>
                <span style="background:var(--dm-primary-soft); color:var(--dm-primary-text); padding:3px 8px; border-radius:6px; font-size:11px; font-weight:700;">
                  {html.escape(diff_lbl)} • Target: {html.escape(str(task.get('target_column', 'Col')))}
                </span>
              </div>
              <p style="margin-top:8px; font-size:13px; color:var(--dm-sec); white-space:pre-line;">{html.escape(task.get('instruction', ''))}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        df_act, ds_meta = service.get_active_dataset()
        if service.has_active_uploaded_dataset() and ds_meta and df_act is not None:
            st.caption(f"Active Dataset (Uploaded): **{ds_meta.get('name')}** ({df_act.shape[0]:,} rows × {df_act.shape[1]} cols)")
        else:
            rows_c = len(df_act) if df_act is not None else 0
            cols_c = df_act.shape[1] if df_act is not None else 0
            st.caption(f"Active Dataset: Built-in Practice Mode ({rows_c} rows × {cols_c} cols)")

        # Initialize / rotate code editor cleanly whenever probe_id changes
        last_loaded_key = f"web_loaded_probe_{chosen_sk}"
        code_key = f"web_code_{chosen_sk}"
        dial_lvl = service.get_dial_state(chosen_sk)["level"]
        if st.session_state.get(last_loaded_key) != probe_id or not st.session_state.get(code_key):
            st.session_state[last_loaded_key] = probe_id
            if dial_lvl == 2 and task.get("skeleton"):
                st.session_state[code_key] = task["skeleton"]
            else:
                st.session_state[code_key] = (
                    f"# Active dataset available as 'df'\n"
                    f"# Task: {task.get('title', 'Task')} ({diff_lbl})\n"
                    f"# Target Column: {task.get('target_column', 'Col')}\n\n"
                )

        c_rst, _ = st.columns([1, 2])
        with c_rst:
            if st.button("Reset Template", key="web_reset_tpl"):
                st.session_state[code_key] = (
                    task["skeleton"] if (dial_lvl == 2 and task.get("skeleton"))
                    else f"# Active dataset available as 'df'\n# Task: {task.get('title', '')}\n\n"
                )
                st.rerun()

        code_input = st.text_area("Python Solution Workspace:", height=220, key=code_key)
        conf_val = st.slider("Metacognitive Confidence (1 = Pure Guess, 5 = Completely Certain):", 1, 5, 3, key="web_conf_slider")

        if st.button("▶  Run & Verify Solution", type="primary", use_container_width=True, key="web_run_btn"):
            if not code_input.strip():
                st.warning("Please write your Python solution before clicking Run & Verify.")
            else:
                res = service.submit_task_attempt(
                    skill_code=chosen_sk,
                    code_str=code_input,
                    confidence=conf_val,
                    modality_used=st.session_state.get("web_modality", "procedural"),
                )
                st.session_state["web_last_run_result"] = res
                st.rerun()

        last_res = st.session_state.get("web_last_run_result")
        if last_res:
            stdout_txt = (last_res.get("stdout") or "").strip()
            if last_res.get("is_correct"):
                nd = last_res.get("new_dial", {})
                st.success(
                    f"VERIFICATION PASSED • Level {nd.get('level')} | P(Success): {int(nd.get('probability', 0)*100)}% | Independent Streak: {nd.get('streak')}"
                )
                if not last_res.get("is_independent", True):
                    st.info("Note: Co-Pilot help / copied code was used on this question — Autonomy Level & P(Success) did NOT increase. Solve independently to advance!")
                if stdout_txt and stdout_txt != "Execution completed successfully.":
                    st.code(stdout_txt, language="text")
                nt = last_res.get("next_task") or {}
                if last_res.get("task_rotated"):
                    st.caption(f"Next Challenge Loaded: {nt.get('title', 'New Challenge')}")
            else:
                st.error(f"ATTEMPT INCORRECT: {last_res.get('error', 'Did not match mathematical ground truth.')}")
                if stdout_txt and stdout_txt != "Execution completed successfully.":
                    st.code(stdout_txt, language="text")


def render_explanation_deck(service: AppService) -> None:
    user = service.get_current_user() or {}
    role = service._get_effective_role(user)
    is_educator = role in ("instructor", "admin")

    st.markdown("## Adaptive Explanation Deck")
    st.caption("Multi-Modal Cognitive Representations (Thompson Sampling Multi-Armed Bandit)")

    skills_list = list(SKILL_MAP.keys())
    sk = st.selectbox("Target Skill:", skills_list, format_func=lambda s: f"{s}: {SKILL_MAP[s]['name']}", key="web_deck_sk")
    deck_data = service.get_explanation_deck(sk)
    prim = deck_data.get("primary_modality", "procedural")

    b1, b2 = st.columns([3, 1])
    with b1:
        st.info(f"**Bandit Recommendation:** Optimal cognitive modality is **{prim.title()}**")
    with b2:
        if not is_educator and st.button("Test Transfer in Co-Pilot  →", type="primary", use_container_width=True):
            st.session_state["web_skill_code"] = sk
            st.session_state["web_modality"] = prim
            st.session_state["web_nav"] = "copilot"
            st.rerun()

    tab_objs = st.tabs([m.title() for m in MODALITIES])
    for mod_key, tab_obj in zip(MODALITIES, tab_objs):
        with tab_obj:
            st.markdown(f"#### {sk}: {mod_key.title()} Explanation")
            st.markdown(deck_data["deck"].get(mod_key, ""))
            if not is_educator:
                c1, c2 = st.columns(2)
                uid = int(user.get("id") or 1)
                with c1:
                    if st.button("👍 Helpful (Reward +1)", key=f"bup_{sk}_{mod_key}", use_container_width=True):
                        conn = service.get_connection()
                        try:
                            ExplanationBandit.update_reward(uid, sk, mod_key, True, conn=conn)
                        finally:
                            service._close_conn_if_needed(conn)
                        st.success("Bandit updated (+1 reward)!")
                with c2:
                    if st.button("👎 Confusing (Penalize -1)", key=f"bdn_{sk}_{mod_key}", use_container_width=True):
                        conn = service.get_connection()
                        try:
                            ExplanationBandit.update_reward(uid, sk, mod_key, False, conn=conn)
                        finally:
                            service._close_conn_if_needed(conn)
                        st.warning("Bandit penalized (-1).")


def render_datasets_manager(service: AppService) -> None:
    user = service.get_current_user() or {}
    role = service._get_effective_role(user)
    is_educator = role in ("instructor", "admin")

    st.markdown("## Dataset Management & Data Profiler")
    st.caption(
        "Instructor Access: Inspect all students' uploaded datasets."
        if is_educator
        else "Upload and inspect your private CSV or Excel datasets for S1–S6 Co-Pilot practice."
    )

    up_file = st.file_uploader("Upload CSV / Excel Dataset", type=["csv", "xlsx", "xls"], key="web_ds_uploader")
    if up_file is not None and st.button("Save & Activate Uploaded Dataset", type="primary"):
        try:
            raw_bytes = up_file.getvalue()
            if up_file.name.lower().endswith(".csv"):
                df = pd.read_csv(io.BytesIO(raw_bytes))
            else:
                df = pd.read_excel(io.BytesIO(raw_bytes))
            ok, msg, ds_id = service.upload_dataset(up_file.name, df=df)
            if ok:
                if ds_id:
                    service.set_active_dataset_by_id(ds_id)
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)
        except Exception as ex:
            st.error(f"Could not read file: {ex}")

    datasets = service.list_user_datasets()
    c_left, c_right = st.columns([1, 2.2], gap="large")
    with c_left:
        st.markdown("**Registered Datasets:**" if not is_educator else "**All Student Datasets:**")
        if not datasets:
            st.caption("No uploaded datasets yet.")
        for ds in datasets:
            owner_tag = f" ({ds.get('owner_name', '')})" if is_educator and ds.get("owner_name") else ""
            lbl = f"{ds['name']}{owner_tag} • {ds.get('row_count', 0)}×{ds.get('column_count', 0)}"
            if st.button(lbl, key=f"sel_ds_{ds['id']}", use_container_width=True):
                service.set_active_dataset_by_id(ds["id"])
                st.rerun()

        if st.button("Apply S1-S6 Skills in Co-Pilot  →", type="primary", use_container_width=True):
            st.session_state["web_nav"] = "copilot"
            st.rerun()
        if not is_educator and st.button("Switch to Practice Sample", use_container_width=True):
            service.clear_active_uploaded_dataset()
            st.rerun()

    with c_right:
        df_act, meta = service.get_active_dataset()
        if df_act is not None:
            name_str = (meta or {}).get("name", "Active Dataset")
            st.info(f"**Active Dataset:** {name_str} | Shape: `{df_act.shape[0]:,}` rows × `{df_act.shape[1]}` cols | Total NaNs: `{int(df_act.isna().sum().sum()):,}`")
            st.dataframe(df_act.head(50), use_container_width=True)
        else:
            st.caption("Select or upload a dataset on the left to inspect its preview.")


def render_assessments(service: AppService) -> None:
    st.markdown("## Diagnostic Assessment Battery")
    st.caption("Evaluates competence retention and causal explainability (Forms A, B, C)")

    phase = st.selectbox(
        "Assessment Form:",
        [
            "Pre-Test (Baseline Diagnostic - Form A)",
            "Post-Test (Immediate Post-Intervention - Form B)",
            "Delayed Retention Test (2-Weeks Post-Intervention - Form C)",
        ],
        key="web_assess_phase",
    )
    questions = get_questions_for_phase(phase)
    responses = {}
    for idx, q in enumerate(questions):
        st.markdown(f"**{idx + 1}. ({q['skill_code']}) {q['question']}**")
        picked = st.radio(
            "Select answer:",
            q["options"],
            key=f"web_q_{phase}_{q['id']}",
            label_visibility="collapsed",
        )
        why_txt = st.text_input(f"Why does this hold? ({q['skill_code']})", key=f"web_why_{phase}_{q['id']}")
        responses[q["id"]] = (q, picked, why_txt)

    if st.button("Submit Assessment for Evaluation", type="primary", use_container_width=True):
        correct = 0
        causal_pts = 0
        for _, (q, picked, why_txt) in responses.items():
            if picked == q["options"][q["correct_index"]]:
                correct += 1
            score_why, _ = evaluate_causal_why_probe(why_txt, q)
            causal_pts += score_why
        st.success(f"MCQ Score: **{correct}/{len(questions)}** ({int(correct / max(len(questions), 1) * 100)}%) | Causal Explainability Points: **{causal_pts}/{len(questions)*2}**")


def render_learning_curves(service: AppService) -> None:
    st.markdown("## Learning Curves & Bayesian Mastery")
    st.caption("Empirical Scaffolding Fading & Brier Calibration Tracking")

    user = service.get_current_user() or {}
    uid = int(user.get("id") or 1)
    conn = service.get_connection()
    attempts = []
    try:
        rows = conn.execute(
            "SELECT autonomy_level, actual_outcome, predicted_prob FROM attempts WHERE user_id = ? ORDER BY id ASC",
            (uid,),
        ).fetchall()
        attempts = [dict(r) for r in rows]
    except Exception:
        pass
    finally:
        service._close_conn_if_needed(conn)

    c1, c2 = st.columns(2)
    with c1:
        fig1 = go.Figure()
        if attempts:
            fig1.add_trace(go.Scatter(y=[a.get("autonomy_level", 0) for a in attempts], mode="lines+markers", name="Autonomy Level", line=dict(color="#0284C7", width=3)))
        else:
            fig1.add_trace(go.Scatter(x=[1, 2, 3, 4], y=[0, 1, 2, 3], mode="lines+markers", name="Autonomy Trajectory (Sample)", line=dict(color="#0284C7", width=3)))
        fig1.update_layout(title="Scaffolding Autonomy Trajectory (L0–L4)", height=300, margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig1, use_container_width=True)

    with c2:
        fig2 = go.Figure()
        if attempts:
            brier = [(float(a.get("actual_outcome", 0)) - float(a.get("predicted_prob", 0.5))) ** 2 for a in attempts]
            fig2.add_trace(go.Scatter(y=brier, mode="lines+markers", name="Brier Error", line=dict(color="#059669", width=3)))
        else:
            fig2.add_trace(go.Scatter(x=[1, 2, 3, 4], y=[0.24, 0.16, 0.09, 0.05], mode="lines+markers", name="Brier Error (Sample)", line=dict(color="#059669", width=3)))
        fig2.update_layout(title="Learner Model Brier Calibration Loss", height=300, margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown("### Beta-Binomial Skill States (S1–S6)")
    cols = st.columns(3)
    for idx, d in enumerate(service.get_all_skills_dial()):
        with cols[idx % 3]:
            st.metric(f"{d['skill_code']}: {d['skill_name'][:24]}", f"{int(d['probability']*100)}%", f"Level {d['level']} • Streak {d['streak']}")
