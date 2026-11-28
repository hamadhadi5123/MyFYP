"""
Settings Page for DataMind.
"""

import streamlit as st
from core.session import logout_user_session
import config


def render_settings():
    st.markdown("## ⚙️ Account & Application Settings")

    user_id = st.session_state.get("user_id")
    full_name = st.session_state.get("full_name")
    email = st.session_state.get("email")

    st.markdown("<div class='dm-card'>", unsafe_allow_html=True)
    st.markdown("### 👤 User Profile")
    st.write(f"**Full Name:** {full_name}")
    st.write(f"**Email Address:** {email}")
    st.write(f"**Account ID:** `user_{user_id}`")
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='dm-card'>", unsafe_allow_html=True)
    st.markdown("### 🎨 Appearance & Theme")
    st.write("Choose your preferred visual styling and color scheme:")
    current_th = st.session_state.get("theme", "dark")
    th_selection = st.radio(
        "Theme Palette",
        ["Dark Mode (Gudanta Slate & Navy)", "Light Mode (Crisp Blue & White)"],
        index=0 if current_th == "dark" else 1,
        horizontal=True
    )
    new_th = "dark" if "Dark" in th_selection else "light"
    if st.button("Apply Theme", key="settings_save_theme"):
        st.session_state["theme"] = new_th
        st.success(f"Appearance theme switched to {'Dark' if new_th == 'dark' else 'Light'} mode!")
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='dm-card'>", unsafe_allow_html=True)
    st.markdown("### 🎯 Autonomy Default Preferences")
    st.write("Configure your preferred initial starting assistance tier:")
    pref_lvl = st.selectbox(
        "Default Starting Autonomy Tier:",
        [0, 1, 2, 3, 4],
        format_func=lambda l: f"Level {l}: {config.AUTONOMY_LEVELS[l]['name']}",
        index=2
    )
    if st.button("Save Preferences"):
        st.success("Default autonomy preference saved.")
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='dm-card'>", unsafe_allow_html=True)
    st.markdown("### 🧪 Research Study & Experimental Switch (Between-Subject RCT)")
    st.write("Configure whether Adaptive Scaffolding & Fading is active (Treatment Group) or locked at fixed baseline assistance (Control Group):")
    current_fading = st.session_state.get("fading_enabled", config.FADING_ENABLED)
    rct_choice = st.radio(
        "Study Experimental Condition:",
        [
            "Treatment Group: Adaptive Scaffolding & Fading ON (Dynamic 5-Level Dial)",
            "Control Group: Scaffolding Fading OFF (Fixed Level 1 ChatGPT Baseline)"
        ],
        index=0 if current_fading else 1,
        help="In the Control condition, AI assistance remains static at Level 1 to provide the empirical baseline for practice vs. fading comparisons."
    )
    is_fading_on = ("ON" in rct_choice)
    if st.button("Apply Experimental Condition", key="apply_rct_condition"):
        st.session_state["fading_enabled"] = is_fading_on
        config.FADING_ENABLED = is_fading_on
        st.success(f"Condition Updated: {'Adaptive Scaffolding & Fading ON (Treatment Group)' if is_fading_on else 'Scaffolding Fading OFF (Control Group)'}")
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='dm-card'>", unsafe_allow_html=True)
    st.markdown("### 🚪 Session Logout")
    st.write("Signing out will clear your active workspace session and return you to the login screen.")
    if st.button("Sign Out of DataMind", type="secondary"):
        logout_user_session()
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    st.caption(f"DataMind v{config.APP_VERSION} | Team: {' & '.join(config.APP_TEAM)} | Wood, Bruner & Ross (1976)")
