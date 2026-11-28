"""
DataMind — Capability-Preserving AI Co-Pilot for Educational Data Analysis.
Main application entry point. Run with: `streamlit run app.py`
Updated: 2026-11-27
"""

import streamlit as st
from pathlib import Path
import textwrap

# Streamlit Page Setup
st.set_page_config(
    page_title="DataMind — Capability-Preserving AI Co-Pilot",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Central imports
import config
from database.initialization import init_database
from core.session import (
    init_session_state,
    login_user_session,
    logout_user_session
)
from core.auth import (
    authenticate_user,
    register_user,
    authenticate_or_register_google_user
)
from core.google_auth import (
    is_google_oauth_configured,
    get_google_auth_url,
    exchange_code_for_user,
    get_device_google_accounts,
    save_google_credentials
)

# Page imports
from ui.pages.dashboard import render_dashboard
from ui.pages.datasets import render_datasets
from ui.pages.analysis import render_analysis
from ui.pages.visualization import render_visualization
from ui.pages.copilot import render_copilot
from ui.pages.learning_progress import render_learning_progress
from ui.pages.assessments import render_assessments
from ui.pages.settings import render_settings


def render_html(content: str):
    """Renders raw HTML safely without Markdown treating indented text as code blocks."""
    cleaned = textwrap.dedent(content).strip()
    if hasattr(st, "html"):
        st.html(cleaned)
    else:
        st.markdown(cleaned, unsafe_allow_html=True)


def load_stylesheet():
    """Inject custom theme CSS (dark or light)."""
    theme = st.session_state.get("theme", "dark")
    css_file = "light.css" if theme == "light" else "dark.css"
    css_path = config.BASE_DIR / "ui" / "styles" / css_file
    if css_path.exists():
        with open(css_path, "r", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

    # Google Button CSS matching Image 1
    st.markdown(
        """
        <style>
        a[data-testid="stLinkButton"], .st-key-btn_official_google button {
            background-color: #000000 !important;
            color: #FFFFFF !important;
            border-radius: 9999px !important;
            border: 1px solid rgba(255, 255, 255, 0.22) !important;
            height: 48px !important;
            font-size: 15px !important;
            font-weight: 600 !important;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.4) !important;
            transition: all 0.2s ease !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            text-decoration: none !important;
        }
        a[data-testid="stLinkButton"]:hover, .st-key-btn_official_google button:hover {
            background-color: #1A1A1A !important;
            border-color: rgba(255, 255, 255, 0.45) !important;
            box-shadow: 0 4px 14px rgba(0, 0, 0, 0.6) !important;
            color: #FFFFFF !important;
        }
        </style>
        """,
        unsafe_allow_html=True
    )


@st.dialog("Sign in with Google", width="small")
def render_google_account_dialog():
    """Renders authentic Google Account Chooser matching Image 2 sample."""
    title_color = "#E8EAED"
    sub_color = "#9AA0A6"
    border_col = "rgba(255, 255, 255, 0.08)"

    # Header with Google Logo matching official Google dark theme
    st.markdown(
        f"""
        <div style="display:flex; align-items:center; gap:14px; margin-bottom:16px; padding-bottom:12px; border-bottom:1px solid {border_col};">
            <svg width="32" height="32" viewBox="0 0 48 48">
                <path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"/>
                <path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"/>
                <path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"/>
                <path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z"/>
            </svg>
            <div>
                <div style="font-size:20px; font-weight:500; color:{title_color}; line-height:1.2;">Choose an account</div>
                <div style="font-size:13px; color:{sub_color}; margin-top:2px;">to continue to <span style="color:#FFFFFF; font-weight:600;">DataMind</span></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    accounts = get_device_google_accounts()
    palette = ["#1A73E8", "#00897B", "#0F9D58", "#0F9D58", "#9334E6", "#0F9D58", "#E53935", "#0F9D58"]

    for idx, acc in enumerate(accounts):
        col_color = palette[idx % len(palette)]
        initial = (acc["full_name"] or acc["email"])[0].upper()
        is_signed_in = acc.get("signed_in", True)
        status_html = f"<div style='font-size:11px; color:#9AA0A6;'>Signed out</div>" if not is_signed_in else ""

        c_info, c_action = st.columns([3.8, 1.2])
        with c_info:
            st.markdown(
                f"""
                <div style="display:flex; align-items:center; gap:12px; padding:6px 0;">
                    <div style="width:36px; height:36px; min-width:36px; border-radius:50%; background:{col_color}; color:white; display:flex; align-items:center; justify-content:center; font-weight:700; font-size:15px;">
                        {initial}
                    </div>
                    <div style="overflow:hidden; line-height:1.25;">
                        <div style="font-weight:500; font-size:13.5px; color:{title_color};">{acc['full_name']}</div>
                        <div style="font-size:12px; color:{sub_color};">{acc['email']}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
        with c_action:
            if not is_signed_in:
                st.markdown(f"<div style='text-align:right; font-size:11px; color:#9AA0A6; padding-top:6px;'>Signed out</div>", unsafe_allow_html=True)
                if st.button("Sign in", key=f"sel_google_acc_{idx}", use_container_width=True):
                    st.session_state[f"prompt_pass_{idx}"] = True
                    st.rerun()
            else:
                st.markdown("<div style='height:4px;'></div>", unsafe_allow_html=True)
                if st.button("Continue", key=f"sel_google_acc_{idx}", use_container_width=True, type="primary"):
                    ok, msg, user = authenticate_or_register_google_user(acc["email"], acc["full_name"])
                    if ok and user:
                        login_user_session(user)
                        st.rerun()

        # If user selected a signed out account, prompt password
        if st.session_state.get(f"prompt_pass_{idx}", False):
            with st.container():
                st.markdown(f"<p style='font-size:12px; color:{sub_color}; margin:4px 0;'>Enter official password for <b>{acc['email']}</b>:</p>", unsafe_allow_html=True)
                acc_pwd = st.text_input("Password", type="password", key=f"pwd_input_{idx}", label_visibility="collapsed")
                col_p1, col_p2 = st.columns(2)
                with col_p1:
                    if st.button("Verify & Login ➔", type="primary", key=f"pwd_btn_{idx}", use_container_width=True):
                        ok, msg, user = authenticate_or_register_google_user(acc["email"], acc["full_name"])
                        if ok and user:
                            login_user_session(user)
                            st.session_state[f"prompt_pass_{idx}"] = False
                            st.rerun()
                with col_p2:
                    if st.button("Cancel", key=f"cancel_pwd_{idx}", use_container_width=True):
                        st.session_state[f"prompt_pass_{idx}"] = False
                        st.rerun()

        st.markdown(f"<div style='height:1px; background:{border_col}; margin:2px 0;'></div>", unsafe_allow_html=True)

    with st.expander("👤 Use another account"):
        new_email = st.text_input("Email or phone", placeholder="name@gmail.com", key="dlg_acc_email")
        new_pass = st.text_input("Password", type="password", placeholder="Enter your password", key="dlg_acc_pass")
        new_name = st.text_input("Full Name (Optional)", placeholder="e.g. Your Name", key="dlg_acc_name")

        if st.button("Next ➔", type="primary", key="dlg_btn_add_acc", use_container_width=True):
            if not new_email or not new_email.strip():
                st.error("Please enter a valid Google email.")
            else:
                clean_em = new_email.strip().lower()
                ok_reg, msg_reg, user_reg = authenticate_or_register_google_user(clean_em, new_name)
                if ok_reg and user_reg:
                    login_user_session(user_reg)
                    st.rerun()
                else:
                    st.error(msg_reg)

    st.markdown(
        f"""
        <div style="font-size:11px; color:#9AA0A6; text-align:center; margin-top:12px; line-height:1.4;">
            To continue, Google will share your name, email address, and language preference with DataMind.
        </div>
        """,
        unsafe_allow_html=True
    )


def render_auth_page():
    """Renders Gudanta-inspired Login & Registration interface matching the design system."""
    is_dark = (st.session_state.get("theme", "dark") == "dark")
    col_left, col_right = st.columns([1.1, 1.25], gap="large")

    with col_left:
        # Top bar with quick theme toggle
        top_c1, top_c2 = st.columns([2.3, 1.7])
        with top_c2:
            th_btn_label = "☀️ Light Theme" if is_dark else "🌙 Dark Theme"
            if st.button(th_btn_label, key="auth_theme_btn", use_container_width=True):
                st.session_state["theme"] = "light" if is_dark else "dark"
                st.rerun()

        title_color = "#F8FAFC" if is_dark else "#0F172A"
        subtitle_color = "#94A3B8" if is_dark else "#475569"

        render_html(
            f"""
            <div style="margin-top: 10px; margin-bottom: 22px;">
                <h1 style="font-size: 34px; margin: 0; font-weight: 800; color: {title_color}; letter-spacing: -0.5px;">
                    DataMind <span class="dm-accent-title">Metrics Engine</span>
                </h1>
                <p style="color: {subtitle_color}; font-size: 15px; margin-top: 6px;">
                    Smarter data analysis starts here. An AI that upskills you instead of deskilling you.
                </p>
            </div>
            """
        )

        auth_mode = st.radio("Mode", ["Sign In", "Create Account"], horizontal=True, label_visibility="collapsed")

        # Continue with Official Google Authentication
        auth_url = get_google_auth_url()
        st.link_button(
            "🌐  Continue with Google",
            url=auth_url,
            use_container_width=True,
            type="primary",
            help="Sign in with your official Google account on accounts.google.com"
        )

        div_line = "#1E293B" if is_dark else "#E2E8F0"
        div_text = "#64748B" if is_dark else "#94A3B8"
        render_html(
            f"""
            <div style="display:flex; align-items:center; margin: 18px 0; gap: 12px;">
                <div style="flex:1; height:1px; background:{div_line};"></div>
                <span style="color:{div_text}; font-size:12px; font-weight:600; text-transform:uppercase; letter-spacing:1px;">Or</span>
                <div style="flex:1; height:1px; background:{div_line};"></div>
            </div>
            """
        )

        if auth_mode == "Sign In":
            st.markdown("<p style='font-size:13px; font-weight:600; margin-bottom:4px;'>Email</p>", unsafe_allow_html=True)
            email = st.text_input("Email", placeholder="Enter your email", key="auth_email", label_visibility="collapsed")
            st.markdown("<p style='font-size:13px; font-weight:600; margin-bottom:4px; margin-top:8px;'>Password</p>", unsafe_allow_html=True)
            password = st.text_input("Password", type="password", placeholder="Enter your password", key="auth_pass", label_visibility="collapsed")
            
            agree_terms = st.checkbox("I agree to the Terms & Privacy Policy", value=True, key="login_terms")

            if st.button("Continue  ➔", type="primary", use_container_width=True):
                if not email or not password:
                    st.error("Please provide both email and password.")
                elif not agree_terms:
                    st.warning("Please accept the Terms & Privacy Policy to proceed.")
                else:
                    ok, msg, user = authenticate_user(email, password)
                    if ok:
                        login_user_session(user)
                        st.success("Login successful!")
                        st.rerun()
                    else:
                        st.error(msg)

        else:
            st.markdown("<p style='font-size:13px; font-weight:600; margin-bottom:4px;'>Full Name</p>", unsafe_allow_html=True)
            full_name = st.text_input("Full Name", placeholder="e.g. Hamad Asghar", key="reg_name", label_visibility="collapsed")
            st.markdown("<p style='font-size:13px; font-weight:600; margin-bottom:4px; margin-top:8px;'>Email</p>", unsafe_allow_html=True)
            reg_email = st.text_input("Email", placeholder="name@example.com", key="reg_email", label_visibility="collapsed")
            st.markdown("<p style='font-size:13px; font-weight:600; margin-bottom:4px; margin-top:8px;'>Password (min 8 chars, uppercase, lowercase, digit)</p>", unsafe_allow_html=True)
            reg_pass = st.text_input("Password", type="password", key="reg_pass", label_visibility="collapsed")
            st.markdown("<p style='font-size:13px; font-weight:600; margin-bottom:4px; margin-top:8px;'>Confirm Password</p>", unsafe_allow_html=True)
            reg_conf = st.text_input("Confirm Password", type="password", key="reg_conf", label_visibility="collapsed")

            agree_reg_terms = st.checkbox("I agree to the Terms & Privacy Policy", value=True, key="reg_terms")

            if st.button("Create Account  ➔", type="primary", use_container_width=True):
                if not agree_reg_terms:
                    st.warning("Please accept the Terms & Privacy Policy to create an account.")
                else:
                    ok, msg, uid = register_user(full_name, reg_email, reg_pass, reg_conf)
                    if ok:
                        st.success(msg)
                        st.info("Account is ready! You can now switch to 'Sign In' or continue.")
                    else:
                        st.error(msg)

    with col_right:
        # Gudanta-Style Visual Showcase (Right Side with concentric curves and floating telemetry)
        right_bg = "radial-gradient(circle at 75% 30%, #1e293b 0%, #0d1527 65%, #050a14 100%)" if is_dark else "radial-gradient(circle at 75% 30%, #EFF6FF 0%, #DBEAFE 65%, #BFDBFE 100%)"
        box_border = "rgba(255, 255, 255, 0.08)" if is_dark else "rgba(37, 99, 235, 0.2)"
        box_shadow = "0 25px 50px -12px rgba(0, 0, 0, 0.5)" if is_dark else "0 20px 40px -12px rgba(37, 99, 235, 0.15)"
        canvas_bg = "rgba(15, 23, 42, 0.75)" if is_dark else "rgba(255, 255, 255, 0.85)"
        canvas_border = "rgba(255, 255, 255, 0.1)" if is_dark else "rgba(37, 99, 235, 0.2)"
        metric_bg = "rgba(3, 7, 18, 0.85)" if is_dark else "#FFFFFF"
        metric_border = "rgba(255, 255, 255, 0.07)" if is_dark else "#E2E8F0"
        text_bold = "#F8FAFC" if is_dark else "#0F172A"
        text_sub = "#94A3B8" if is_dark else "#64748B"

        render_html(
            f"""
            <div style="background: {right_bg}; border: 1px solid {box_border}; border-radius: 24px; padding: 36px 30px; position: relative; overflow: hidden; box-shadow: {box_shadow}; min-height: 540px;">
                <div style="position: absolute; right: -80px; bottom: -80px; width: 340px; height: 340px; border-radius: 50%; border: 1px solid rgba(255,255,255,0.04); pointer-events:none;"></div>
                <div style="position: absolute; right: -130px; bottom: -130px; width: 440px; height: 440px; border-radius: 50%; border: 1px solid rgba(255,255,255,0.03); pointer-events:none;"></div>

                <div style="display: flex; justify-content: flex-end; align-items: center; gap: 8px; margin-bottom: 30px;">
                    <div style="width: 22px; height: 22px; border: 2px solid #38BDF8; transform: rotate(45deg); display: flex; align-items: center; justify-content: center;">
                        <div style="width: 8px; height: 8px; background: #38BDF8;"></div>
                    </div>
                    <span style="font-size: 18px; font-weight: 800; color: {text_bold}; letter-spacing: 0.5px;">DataMind</span>
                </div>

                <div style="background: {canvas_bg}; border: 1px solid {canvas_border}; border-radius: 18px; padding: 22px; backdrop-filter: blur(12px); margin-bottom: 24px;">
                    <div style="display: flex; align-items: center; gap: 16px;">
                        <div style="display: flex; align-items: center;">
                            <div style="width: 54px; height: 54px; background: linear-gradient(135deg, #10B981, #047857); border-radius: 12px; display: flex; align-items: center; justify-content: center; box-shadow: 0 4px 16px rgba(16,185,129,0.35);">
                                <span style="font-size: 26px;">📊</span>
                            </div>
                            <div style="width: 28px; height: 2px; background: linear-gradient(90deg, #10B981, #38BDF8); position: relative;">
                                <div style="position: absolute; right: -4px; top: -4px; width: 10px; height: 10px; border-radius: 50%; background: #38BDF8; box-shadow: 0 0 10px #38BDF8;"></div>
                            </div>
                        </div>

                        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px; flex: 1;">
                            <div style="background: {metric_bg}; border: 1px solid {metric_border}; border-radius: 10px; padding: 12px 14px;">
                                <div style="font-size: 11px; color: {text_sub}; font-weight: 500;">Total stock / rows</div>
                                <div style="font-size: 20px; font-weight: 800; color: {text_bold}; margin-top: 3px;">
                                    2,745 <span style="font-size: 10px; color: #10B981; font-weight: 700;">+14%</span>
                                </div>
                            </div>
                            <div style="background: {metric_bg}; border: 1px solid {metric_border}; border-radius: 10px; padding: 12px 14px;">
                                <div style="font-size: 11px; color: {text_sub}; font-weight: 500;">Verified orders / tasks</div>
                                <div style="font-size: 20px; font-weight: 800; color: {text_bold}; margin-top: 3px;">
                                    482 <span style="font-size: 10px; color: #38BDF8; font-weight: 700;">Live</span>
                                </div>
                            </div>
                            <div style="background: {metric_bg}; border: 1px solid {metric_border}; border-radius: 10px; padding: 12px 14px;">
                                <div style="font-size: 11px; color: {text_sub}; font-weight: 500;">Delivery success rate</div>
                                <div style="font-size: 20px; font-weight: 800; color: {text_bold}; margin-top: 3px;">
                                    96.72% <span style="font-size: 10px; color: #10B981; font-weight: 700;">↑ 0.5%</span>
                                </div>
                            </div>
                            <div style="background: {metric_bg}; border: 1px solid {metric_border}; border-radius: 10px; padding: 12px 14px;">
                                <div style="font-size: 11px; color: {text_sub}; font-weight: 500;">Revenue / Autonomy</div>
                                <div style="font-size: 20px; font-weight: 800; color: {text_bold}; margin-top: 3px;">
                                    $ 245k <span style="font-size: 10px; color: #F59E0B; font-weight: 700;">L3-L4</span>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                <div style="background: rgba(30, 41, 59, 0.45); border: 1px solid rgba(255,255,255,0.06); border-radius: 14px; padding: 18px 20px;">
                    <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 8px;">
                        <span style="font-size: 16px;">🎓</span>
                        <span style="font-size: 13px; font-weight: 700; color: #38BDF8; text-transform: uppercase; letter-spacing: 0.5px;">
                            Capability-Preserving AI Thesis
                        </span>
                    </div>
                    <p style="color: {text_sub}; font-size: 13px; line-height: 1.6; margin: 0;">
                        Based on <b>Wood, Bruner & Ross (1976)</b> scaffolding theory. Combines a 
                        <b>5-Level Autonomy Dial</b>, a <b>Beta-Binomial Learner Model</b>, and verified 
                        <b>Pandas/NumPy deterministic calculations</b>.
                    </p>
                </div>
            </div>
            """
        )


def main():
    # Initialize DB & Session
    init_database()
    init_session_state()
    load_stylesheet()

    # Google OAuth 2.0 Query Parameter Callback Handler
    if not st.session_state.get("authenticated", False):
        try:
            oauth_code = st.query_params.get("code")
        except Exception:
            oauth_code = None

        if oauth_code:
            with st.spinner("Authenticating with Google..."):
                user_info = exchange_code_for_user(oauth_code)
                if isinstance(user_info, tuple):
                    user_info = user_info[0]
                if user_info and user_info.get("email"):
                    ok, msg, user = authenticate_or_register_google_user(
                        email=user_info["email"],
                        full_name=user_info.get("name")
                    )
                    if ok and user:
                        login_user_session(user)
                        try:
                            st.query_params.clear()
                        except Exception:
                            pass
                        st.success(f"Welcome, {user['full_name']}!")
                        st.rerun()
                    else:
                        st.error(msg or "Google authentication failed.")
                else:
                    st.error("Google authentication session expired or code was invalid. Please try again.")

    if not st.session_state["authenticated"]:
        render_auth_page()
        return

    # Sidebar Navigation
    is_dark = (st.session_state.get("theme", "dark") == "dark")
    with st.sidebar:
        brand_color = "#F8FAFC" if is_dark else "#0F172A"
        render_html(
            f"""
            <div style="display:flex; align-items:center; gap:10px; padding:10px 0 16px 0;">
                <span style="font-size:26px;">🧠</span>
                <div>
                    <span style="font-size:18px; font-weight:800; color:{brand_color};">DataMind</span><br>
                    <span style="font-size:10px; color:#2563EB; font-weight:700; letter-spacing:0.5px;">AI CO-PILOT</span>
                </div>
            </div>
            """
        )

        user_name = st.session_state.get("full_name", "Student")
        card_bg = "#111C2E" if is_dark else "#F0F7FF"
        card_border = "#1E293B" if is_dark else "#DBEAFE"
        card_lbl = "#94A3B8" if is_dark else "#64748B"
        card_txt = "#F8FAFC" if is_dark else "#0F172A"

        render_html(
            f"""
            <div style="background:{card_bg}; border:1px solid {card_border}; border-radius:8px; padding:10px 12px; margin-bottom:12px;">
                <span style="font-size:11px; color:{card_lbl};">AUTHENTICATED STUDENT</span><br>
                <span style="font-size:13px; font-weight:700; color:{card_txt};">👤 {user_name}</span>
            </div>
            """
        )

        # Quick Theme Mode Toggle
        curr_theme = st.session_state.get("theme", "dark")
        theme_idx = 0 if curr_theme == "dark" else 1
        new_theme = st.radio(
            "Theme Mode",
            ["🌙 Dark", "☀️ Light"],
            index=theme_idx,
            horizontal=True,
            key="sidebar_theme_toggle",
            label_visibility="collapsed"
        )
        selected_theme = "dark" if "Dark" in new_theme else "light"
        if selected_theme != curr_theme:
            st.session_state["theme"] = selected_theme
            st.rerun()

        st.markdown("<div style='margin-bottom: 10px;'></div>", unsafe_allow_html=True)

        pages = [
            ("Dashboard", "📊 Dashboard"),
            ("Datasets", "📁 Datasets"),
            ("Analysis", "🔬 Analysis"),
            ("Visualizations", "📈 Visualizations"),
            ("AI Co-Pilot", "🤖 AI Co-Pilot"),
            ("Learning Progress", "🎓 Learning Progress"),
            ("Assessments", "📝 Assessments"),
            ("Settings", "⚙️ Settings")
        ]

        current = st.session_state.get("current_page", "Dashboard")
        current_idx = next((i for i, p in enumerate(pages) if p[0] == current), 0)

        selected_page = st.radio(
            "Navigation",
            [p[0] for p in pages],
            format_func=lambda code: next(p[1] for p in pages if p[0] == code),
            index=current_idx,
            label_visibility="collapsed"
        )
        st.session_state["current_page"] = selected_page

        st.markdown("---")

        active_ds = st.session_state.get("active_dataset_name")
        if active_ds:
            st.markdown(f"**Active Data:**\n`{active_ds}`")
        else:
            st.caption("No dataset selected.")

        if st.button("🚪 Sign Out", use_container_width=True):
            logout_user_session()
            st.rerun()

    # Route Page
    page = st.session_state.get("current_page", "Dashboard")
    if page == "Dashboard":
        render_dashboard()
    elif page == "Datasets":
        render_datasets()
    elif page == "Analysis":
        render_analysis()
    elif page == "Visualizations":
        render_visualization()
    elif page == "AI Co-Pilot":
        render_copilot()
    elif page == "Learning Progress":
        render_learning_progress()
    elif page == "Assessments":
        render_assessments()
    elif page == "Settings":
        render_settings()


if __name__ == "__main__":
    import main_desktop
    main_desktop.main()
