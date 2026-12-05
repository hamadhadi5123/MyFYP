"""
DataMind — Independent Streamlit Browser Web Application.

Run in browser:
    .\\.venv\\Scripts\\python.exe -m streamlit run app.py
Or double-click:
    run_streamlit.bat

For the independent offline native desktop application, run:
    .\\.venv\\Scripts\\python.exe main.py
Or double-click:
    run_desktop.bat
"""

from __future__ import annotations
import html
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import streamlit as st

import config
from core.session import AppSession
from database.migrate import run_migrations
from services.app_service import AppService
from ui.web.theme_css import asset_base64, inject_web_styles
from ui.web.auth_view import render_auth_view
from ui.web.student_views import (
    render_student_dashboard,
    render_copilot_workspace,
    render_explanation_deck,
    render_datasets_manager,
    render_assessments,
    render_learning_curves,
)
from ui.web.staff_views import (
    render_faculty_portal,
    render_admin_portal,
    render_settings,
)

st.set_page_config(
    page_title="DataMind — Capability-Preserving AI Co-Pilot",
    page_icon="assets/datamind_icon.png" if (config.ASSETS_DIR / "datamind_icon.png").exists() else "🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _get_web_service() -> AppService:
    """Create and persist an isolated AppService + AppSession per browser tab."""
    if "dm_migrations_done" not in st.session_state:
        try:
            run_migrations()
        except Exception:
            pass
        st.session_state["dm_migrations_done"] = True

    if "dm_service" not in st.session_state:
        svc = AppService()
        svc.session = AppSession()
        st.session_state["dm_service"] = svc

    svc: AppService = st.session_state["dm_service"]
    saved_user = st.session_state.get("web_user")
    if saved_user and not svc.is_authenticated():
        svc.session.login(saved_user)
    return svc


def _nav_items_for_role(role: str) -> list[tuple[str, str]]:
    if role == "admin":
        return [
            ("admin", "Admin Portal"),
            ("settings", "Settings"),
        ]
    if role == "instructor":
        return [
            ("instructor", "Faculty Portal"),
            ("copilot", "Co-Pilot Workspace"),
            ("deck", "Explanation Deck"),
            ("datasets", "Datasets Manager"),
            ("settings", "Settings"),
        ]
    return [
        ("dashboard", "Dashboard"),
        ("copilot", "Co-Pilot Workspace"),
        ("deck", "Explanation Deck"),
        ("datasets", "Datasets Manager"),
        ("assessments", "Assessments"),
        ("progress", "Learning Curves"),
        ("settings", "Settings"),
    ]


def main() -> None:
    st.session_state.setdefault("theme", config.DEFAULT_THEME)
    inject_web_styles(st.session_state["theme"])

    service = _get_web_service()
    user = service.get_current_user()

    if not user or not service.is_authenticated():
        render_auth_view(service)
        return

    role = service._get_effective_role(user)
    nav_items = _nav_items_for_role(role)
    valid_keys = [k for k, _ in nav_items]

    curr_nav = st.session_state.get("web_nav")
    if curr_nav not in valid_keys:
        curr_nav = valid_keys[0]
        st.session_state["web_nav"] = curr_nav

    with st.sidebar:
        icon_b64 = asset_base64("datamind_icon.png")
        icon_img = (
            f'<img src="data:image/png;base64,{icon_b64}" width="28" height="28" style="border-radius:6px;"/>'
            if icon_b64 else "🧠"
        )
        st.markdown(
            f"""
            <div style="display:flex; align-items:center; gap:8px; margin-bottom:2px;">
              {icon_img}
              <span style="font-size:17px; font-weight:900; color:var(--dm-text);">DATAMIND</span>
              <span style="background:var(--dm-primary-soft); color:var(--dm-primary-text); border:1px solid var(--dm-hero-border);
                           border-radius:6px; padding:1px 7px; font-size:11px; font-weight:700;">v2.0</span>
            </div>
            <div style="font-size:11px; color:var(--dm-muted); margin-bottom:14px;">AI Capability Preserver (Web)</div>
            """,
            unsafe_allow_html=True,
        )

        selected_nav = st.radio(
            "Navigation",
            valid_keys,
            index=valid_keys.index(curr_nav),
            format_func=lambda k: dict(nav_items)[k],
            label_visibility="collapsed",
            key="web_sidebar_radio",
        )
        if selected_nav != st.session_state.get("web_nav"):
            st.session_state["web_nav"] = selected_nav
            st.rerun()

        st.divider()
        role_badge = (
            "Admin | System Superuser" if role == "admin"
            else "Instructor | Faculty" if role == "instructor"
            else f"Student | {(user.get('study_arm') or 'treatment').title()}"
        )
        st.markdown(
            f"""
            <div class="dm-card" style="padding:12px;">
              <div style="font-size:13px; font-weight:800; color:var(--dm-text);">{html.escape(user.get('full_name') or 'User')}</div>
              <div style="font-size:11px; font-weight:700; color:var(--dm-primary); margin-top:2px;">{html.escape(role_badge)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Sign Out", type="secondary", use_container_width=True, key="web_signout_btn"):
            service.logout()
            for k in ("web_user", "web_nav", "web_last_run_result"):
                st.session_state.pop(k, None)
            st.rerun()

    # Route cleanly with strict RBAC guard matching desktop MainWindow
    target = st.session_state.get("web_nav", valid_keys[0])
    if target not in valid_keys:
        target = valid_keys[0]

    if target == "dashboard":
        render_student_dashboard(service)
    elif target == "copilot":
        render_copilot_workspace(service)
    elif target == "deck":
        render_explanation_deck(service)
    elif target == "datasets":
        render_datasets_manager(service)
    elif target == "assessments":
        render_assessments(service)
    elif target == "progress":
        render_learning_curves(service)
    elif target == "instructor":
        render_faculty_portal(service)
    elif target == "admin":
        render_admin_portal(service)
    elif target == "settings":
        render_settings(service)


main()
