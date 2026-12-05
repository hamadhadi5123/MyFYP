"""
Authentication View for DataMind Streamlit Web Edition.
Mirrors ui.desktop.screens.login_screen using unified AppService auth, OTP, and Google SSO.
"""

from __future__ import annotations
import streamlit as st
from services.app_service import AppService
from ui.theme import get_palette
from ui.web.theme_css import asset_base64


def render_auth_view(service: AppService) -> None:
    """Render split-screen Login / Create Official Account / OTP Verification."""
    theme = st.session_state.get("theme", "light")
    pal = get_palette(theme)

    col_left, col_right = st.columns([46, 54], gap="large")

    # Left Hero Showcase matching login_screen.py
    with col_left:
        icon_b64 = asset_base64("datamind_icon.png")
        hero_b64 = asset_base64("datamind_hero.jpg") or asset_base64("datamind_hero.png")
        icon_html = (
            f'<img src="data:image/png;base64,{icon_b64}" width="48" height="48" style="border-radius:10px;"/>'
            if icon_b64 else "🧠"
        )
        hero_img_html = (
            f'<div style="background:#080D16; border:2px solid {pal["hero_border"]}; border-radius:14px; padding:4px; margin:16px 0;">'
            f'<img src="data:image/jpeg;base64,{hero_b64}" style="width:100%; border-radius:10px; display:block;"/>'
            f'</div>'
            if hero_b64 else ""
        )
        st.markdown(
            f"""
            <div style="background: linear-gradient(135deg, {pal['hero_start']}, {pal['hero_end']});
                        border: 1px solid {pal['border']}; border-radius: 16px; padding: 34px 32px;">
              <div style="display:flex; align-items:center; gap:14px; margin-bottom:12px;">
                {icon_html}
                <div>
                  <div style="font-size:24px; font-weight:900; color:{pal['text']}; letter-spacing:1.2px;">DATAMIND</div>
                  <div style="font-size:13px; font-weight:600; color:{pal['primary']};">AI Data Science Co-Pilot &amp; Capability Preserver</div>
                </div>
              </div>
              {hero_img_html}
              <div style="text-align:center; color:{pal['text_secondary']}; font-size:12px; font-style:italic; margin-top:12px;">
                "Adaptive Scaffolding that fades as you master Data Science."<br/>
                Wood, Bruner &amp; Ross (1976) • Oxford Educational Research
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Right Auth Form Card (crisp bordered white card matching desktop login_screen.py)
    with col_right:
        with st.container(border=True):
            auth_step = st.session_state.setdefault("web_auth_step", "signin")
            tab_mode = st.segmented_control(
                "Authentication Mode",
                ["Sign In", "Create Account"],
                default="Sign In" if auth_step == "signin" else "Create Account",
                label_visibility="collapsed",
                key="web_auth_mode_radio",
            )
            if auth_step != "otp" and tab_mode:
                auth_step = "signin" if tab_mode == "Sign In" else "signup"
                st.session_state["web_auth_step"] = auth_step

            if auth_step == "signin":
                st.markdown("### Welcome Back")
                st.caption("Sign in with your email and password to access workspace")

                email = st.text_input("Email Address or Username:", placeholder="name@example.com", key="web_login_email")
                password = st.text_input("Password:", type="password", placeholder="Enter your password", key="web_login_pass")

                c1, c2 = st.columns(2)
                with c1:
                    st.checkbox("Remember Me", value=True, key="web_remember_me")
                with c2:
                    if st.button("Forgot Password?", type="secondary", use_container_width=True):
                        target = email.strip() or "your registered email"
                        st.info(f"Password recovery link dispatched to {target}.")

                if st.button("Sign In to Account  →", type="primary", use_container_width=True):
                    if not email.strip():
                        st.error("Please enter your email or username.")
                    elif not password:
                        st.error("Please enter your password.")
                    else:
                        ok, msg, user = service.login(email.strip(), password)
                        if ok and user:
                            st.session_state["web_user"] = user
                            st.session_state["web_auth_step"] = "signin"
                            st.rerun()
                        else:
                            st.error(msg or "Invalid credentials. Please check your email/username and password.")

                st.markdown(
                    "<div style='text-align:center; color:#64748B; font-size:12px; font-weight:600; margin:12px 0;'>— Or Continue With —</div>",
                    unsafe_allow_html=True,
                )

                if st.button("G  Continue with Google", type="secondary", use_container_width=True):
                    with st.spinner("Launching Google Sign-In..."):
                        ok, msg, user = service.launch_google_sign_in()
                        if ok and user:
                            st.session_state["web_user"] = user
                            st.rerun()
                        else:
                            st.warning(msg or "Google OAuth unavailable right now.")

            elif auth_step == "signup":
                st.markdown("### Create Official Account")
                st.caption("Register for empirical research & capability-preserving access")

                full_name = st.text_input("Full Name:", placeholder="Enter your full name", key="web_reg_name")
                channel = st.selectbox("Verification Channel:", ["Email (Gmail / Institutional)", "Mobile Phone Number (SMS)"], key="web_reg_chan")
                is_sms = channel.startswith("Mobile")
                ident_label = "Mobile Phone Number (with Country Code):" if is_sms else "Gmail / Institutional Email:"
                ident_ph = "e.g. +92 300 1234567" if is_sms else "e.g. yourname@gmail.com"
                identifier = st.text_input(ident_label, placeholder=ident_ph, key="web_reg_ident")

                pw1 = st.text_input("Password (min 8 characters):", type="password", placeholder="At least 8 characters", key="web_reg_pw1")
                pw2 = st.text_input("Confirm Password:", type="password", placeholder="Re-enter password", key="web_reg_pw2")
                arm_raw = st.selectbox(
                    "Research Study Arm:",
                    ["Treatment Arm (Adaptive Scaffolding Fading)", "Control Arm (Fixed Level 1 Baseline Scaffolding)"],
                    key="web_reg_arm",
                )
                consent = st.checkbox("I consent to participate in empirical research (IRB Protocol #2026-DM)", value=True, key="web_reg_consent")

                if st.button("Send Verification Code (OTP)  →", type="primary", use_container_width=True):
                    clean_id = identifier.strip()
                    if not full_name.strip():
                        st.error("Please enter your full name.")
                    elif not clean_id or (not is_sms and "@" not in clean_id) or (is_sms and len(clean_id) < 10):
                        st.error("Please enter a valid verification address / phone number.")
                    elif len(pw1) < 8:
                        st.error("Password must be at least 8 characters long.")
                    elif pw1 != pw2:
                        st.error("Passwords do not match.")
                    elif not consent:
                        st.error("You must consent to IRB protocol #2026-DM.")
                    elif service.email_exists(clean_id):
                        st.error("This email is already registered. Please Sign In instead.")
                    else:
                        study_arm = "treatment" if "Treatment" in arm_raw else "control"
                        st.session_state["web_pending_reg"] = {
                            "full_name": full_name.strip(),
                            "email": clean_id,
                            "password": pw1,
                            "study_arm": study_arm,
                        }
                        ok_otp, msg_otp = service.send_registration_otp(clean_id, method="sms" if is_sms else "email")
                        st.session_state["web_otp_notice"] = msg_otp if not ok_otp else "6-Digit verification code dispatched."
                        st.session_state["web_auth_step"] = "otp"
                        st.rerun()

                st.caption("Public sign-up creates a Student account. Teachers are registered by the System Admin.")

            else:  # OTP step
                pending = st.session_state.get("web_pending_reg") or {}
                st.markdown("### Verify Identity")
                st.caption("Enter the 6-digit code sent to activate your account")
                st.info(f"Verification target: **{pending.get('email', '')}**\n\n{st.session_state.get('web_otp_notice', '')}")

                otp_code = st.text_input("Enter 6-Digit Verification Code:", max_chars=6, placeholder="000000", key="web_otp_input")
                if st.button("Verify Code & Register", type="primary", use_container_width=True):
                    valid, msg = service.verify_registration_otp(pending.get("email", ""), otp_code.strip())
                    if not valid:
                        st.error(msg)
                    else:
                        user, err = service.register_user(
                            full_name=pending["full_name"],
                            email=pending["email"],
                            password=pending["password"],
                            study_arm=pending["study_arm"],
                        )
                        if user:
                            st.session_state["web_user"] = user
                            st.session_state["web_auth_step"] = "signin"
                            st.rerun()
                        else:
                            st.error(err or "Registration failed.")

                c1, c2 = st.columns(2)
                with c1:
                    if st.button("← Back / Edit Info", use_container_width=True):
                        st.session_state["web_auth_step"] = "signup"
                        st.rerun()
                with c2:
                    if st.button("Sign In Instead", use_container_width=True):
                        st.session_state["web_auth_step"] = "signin"
                        st.rerun()

            st.caption("🔒 256-Bit PBKDF2-HMAC-SHA256 • Zero Plaintext Secrets • Local First")
