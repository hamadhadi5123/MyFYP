"""
Teacher / Faculty Portal, Admin Research Study Panel & Role-Scoped Settings
for DataMind Streamlit Web Edition.
"""

from __future__ import annotations
import tempfile
from pathlib import Path
import pandas as pd
import streamlit as st

from services.app_service import AppService, SKILL_MAP
from services.trace import TraceLogger
from ai.llm_client import KeyringVault


def render_faculty_portal(service: AppService) -> None:
    st.markdown("## Faculty & Instructor Portal")
    st.caption("Cohort Analytics, At-Risk Student Detection, Question Bank Rubrics & Class Knowledge Base (RAG)")

    cohort = service.get_instructor_cohort_analytics()
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Enrolled Students", str(cohort.get("total_students", 0)))
    k2.metric("At-Risk Students", str(cohort.get("at_risk_count", 0)))
    k3.metric("Class Avg. Competence", f"{cohort.get('class_avg_competence', 0.0)}%")
    k4.metric("Avg. Autonomy Level", f"Level {cohort.get('class_avg_level', 0)}")

    t_cohort, t_mastery, t_questions, t_mat = st.tabs(["Cohort", "Mastery", "Questions", "Course Material"])

    with t_cohort:
        roster = cohort.get("student_roster") or []
        if roster:
            df_r = pd.DataFrame(roster)
            df_r["status"] = df_r["is_at_risk"].map(lambda x: "At-Risk" if x else "On Track")
            st.dataframe(df_r[["id", "name", "email", "study_arm", "total_attempts", "success_rate", "avg_level", "status"]], use_container_width=True)
        else:
            st.info("No students enrolled yet.")

    with t_mastery:
        for sk in cohort.get("skills_breakdown") or []:
            st.write(f"**{sk['code']}: {sk['name']}** — {sk['success_rate']}% ({sk['total_attempts']} attempts, Avg Level {sk['avg_level']})")
            st.progress(min(100, int(sk["success_rate"])) / 100.0)

    with t_questions:
        from ui.pages.assessments import QUESTION_BANK
        rows = []
        for sk_code, items in QUESTION_BANK.items():
            for q in items:
                rows.append({"Skill": sk_code, "Question ID": q["id"], "Prompt": q["question"], "Rubric Rationale": q["rationale"]})
        st.dataframe(pd.DataFrame(rows), use_container_width=True)

    with t_mat:
        stats = service.get_rag_stats()
        st.info(f"**Active Class Knowledge Base:** {stats.get('total_documents', 0)} Document(s) • {stats.get('total_chunks', 0)} Indexed Sections")

        c1, c2 = st.columns([1.2, 2.2])
        with c1:
            mat_title = st.text_input("Material / Rule Title", placeholder="e.g. Week 4 Grading Policy", key="fac_mat_title")
            mat_skill = st.selectbox("Skill Filter", ["GENERAL", "S1", "S2", "S3", "S4", "S5", "S6"], key="fac_mat_sk")
        with c2:
            mat_note = st.text_area("Lecture Rule, Hint, or Policy Note", height=96, key="fac_mat_note")

        if st.button("+ Add Note to Knowledge Base", type="primary"):
            if mat_title.strip() and mat_note.strip():
                res = service.ingest_rag_text(title=mat_title.strip(), text=mat_note.strip(), skill_code=mat_skill)
                if res.get("success", True) and res.get("chunks_added", 1) >= 0:
                    st.success(f"Indexed '{mat_title.strip()}' ({res.get('chunks_added', 0)} chunks).")
                    st.rerun()
                else:
                    st.error(res.get("error", "Could not index material."))
            else:
                st.warning("Provide both title and note content.")

        up_doc = st.file_uploader("Upload Course Material (.md, .txt, .pdf)", type=["md", "txt", "pdf"], key="fac_mat_file")
        if up_doc is not None and st.button("Upload Course File"):
            suffix = Path(up_doc.name).suffix
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(up_doc.getvalue())
                tmp_path = tmp.name
            res = service.ingest_rag_file(file_path=tmp_path, skill_code=mat_skill, title=up_doc.name)
            if res.get("success", True) and res.get("chunks_added", 1) >= 0:
                st.success(f"Indexed '{up_doc.name}' ({res.get('chunks_added', 0)} chunks).")
                st.rerun()
            else:
                st.error(res.get("error", "Could not index file."))

        docs = stats.get("documents") or []
        if docs:
            st.dataframe(pd.DataFrame(docs), use_container_width=True)


def render_admin_portal(service: AppService) -> None:
    st.markdown("## Admin & Research Study Panel")
    st.caption("User Role Management, Randomized Controlled Trial (RCT) & Telemetry Inspector")

    stats = service.get_study_analytics()
    a1, a2 = st.columns(2)
    a1.metric("Treatment Arm (Adaptive Fading)", f"{stats.get('treatment_users', 0)} Participants", "Autonomy Dial L0–L4 active")
    a2.metric("Control Arm (Fixed Level 1)", f"{stats.get('control_users', 0)} Participants", "Baseline L1 assistance")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp_csv:
        tmp_csv_path = tmp_csv.name
    if service.export_anonymized_study_csv(tmp_csv_path):
        st.download_button(
            "Export Anonymized Research CSV",
            data=Path(tmp_csv_path).read_bytes(),
            file_name="datamind_rct_study_export.csv",
            mime="text/csv",
            type="primary",
        )

    t_users, t_traces, t_rag = st.tabs(["Users & Teachers", "LLM Traces", "RAG Diagnostics"])

    with t_users:
        with st.expander("+ Register New Teacher / Instructor"):
            t_name = st.text_input("Full Name", key="adm_t_name")
            t_email = st.text_input("Email Address", key="adm_t_email")
            t_pw = st.text_input("Initial Password", type="password", key="adm_t_pw")
            if st.button("Register Instructor", type="primary"):
                ok, msg, _ = service.register_instructor_by_admin(t_name, t_email, t_pw)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

        users = service.get_all_users()
        if users:
            st.dataframe(pd.DataFrame(users)[["id", "full_name", "email", "role", "study_arm"]], use_container_width=True)
            target_uid = st.number_input("User ID for Role Update", min_value=1, step=1, key="adm_role_uid")
            new_role = st.selectbox("Assign Role", ["student", "instructor"], key="adm_new_role")
            if st.button("Update User Role"):
                ok, msg = service.update_user_role(int(target_uid), new_role)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    with t_traces:
        conn = service.get_connection()
        try:
            traces = TraceLogger.get_recent_traces(limit=25, conn=conn)
        finally:
            service._close_conn_if_needed(conn)
        if traces:
            st.dataframe(pd.DataFrame(traces), use_container_width=True)
        else:
            st.info("No LLM telemetry traces recorded yet.")

    with t_rag:
        if st.button("Run Hybrid RAG Benchmark (Hit@3 / MRR)", type="primary"):
            report = service.evaluate_rag_benchmark(top_k=3)
            st.json(report)
        q_rag = st.text_input("Test Hybrid BM25 + Vector Query:", placeholder="e.g. median vs mean skewed imputation", key="adm_rag_q")
        if st.button("Search RAG") and q_rag.strip():
            hits = service.retrieve_rag_context(q_rag.strip(), top_k=3)
            st.json(hits)


def render_settings(service: AppService) -> None:
    user = service.get_current_user() or {}
    role = service._get_effective_role(user)

    st.markdown("## Settings")
    st.caption("Configure your profile, display theme, and system preferences")

    new_name = st.text_input("User Profile & Display Name:", value=user.get("full_name", ""), key="web_set_name")
    if st.button("Update Display Name", type="primary"):
        ok, msg = service.update_current_user_name(new_name)
        if ok:
            st.session_state["web_user"] = service.get_current_user()
            st.success(msg)
            st.rerun()
        else:
            st.error(msg)

    curr_theme = st.session_state.get("theme", "light")
    theme_choice = st.selectbox(
        "Appearance Theme:",
        ["Light (Sky & Cobalt)", "Dark (Obsidian & Sky)"],
        index=0 if curr_theme == "light" else 1,
        key="web_set_theme",
    )
    desired = "light" if theme_choice.startswith("Light") else "dark"
    if desired != curr_theme:
        st.session_state["theme"] = desired
        st.rerun()

    # Admin-Only Keyring API Vault
    if role == "admin":
        st.markdown("### Admin-Only Multi-Provider LLM Key Vault")
        prov_map = {
            "Google Gemini (Gemini 1.5 Flash)": "gemini",
            "Groq Cloud (Llama 3.3 / GPT-OSS)": "groq",
            "Ollama (Local http://localhost:11434)": "ollama",
            "Offline (Deterministic Rule-Based Engine)": "offline",
        }
        prov_lbl = st.selectbox("AI Reasoning Provider:", list(prov_map.keys()), key="web_set_prov")
        prov_id = prov_map[prov_lbl]
        if prov_id in ("gemini", "groq"):
            api_key = st.text_input(f"{prov_lbl} API Key (Stored in OS Keyring Vault):", type="password", key="web_set_key")
            c1, c2 = st.columns(2)
            with c1:
                if st.button("Save to Keyring", type="primary", use_container_width=True):
                    if api_key.strip() and KeyringVault.set_api_key(api_key.strip(), provider=prov_id):
                        service.set_active_provider(prov_id)
                        st.success("API key saved securely to OS Keyring.")
                    else:
                        st.error("Please enter a valid API key.")
            with c2:
                if st.button("Clear Key", use_container_width=True):
                    KeyringVault.delete_api_key(prov_id)
                    st.info("Cleared key from Keyring.")
            st.caption(f"Keyring Status: {'Configured' if KeyringVault.get_api_key(prov_id) else 'Not configured'}")
        else:
            service.set_active_provider(prov_id)
            st.success(f"Active reasoning provider set to {prov_lbl}.")
    else:
        st.info("LLM API Key Vault management is restricted to the Admin Portal.")
