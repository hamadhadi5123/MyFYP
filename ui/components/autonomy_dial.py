"""
Autonomy Dial Component for Streamlit (Levels 0 to 4).
Implements Wood, Bruner & Ross (1976) scaffolding controls with Adaptive Auto-Selection.
"""

import streamlit as st
import config


def render_autonomy_dial(
    skill_name: str,
    recommended_level: int,
    current_selected_level: int,
    prob_percent: float,
    key_prefix: str = "dial"
) -> int:
    """
    Renders an interactive 5-level Autonomy Dial in Streamlit.
    Automatically highlights AI recommendation and supports explainable manual override.
    """
    is_auto = (current_selected_level == recommended_level)
    rec_badge_class = f"dm-badge-level-{recommended_level}"

    st.markdown(
        f"""
        <div style="background:#111C2E; border:1px solid #1E293B; border-radius:12px; padding:16px; margin-bottom:12px;">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <span style="font-weight:700; font-size:15px; color:#F8FAFC;">🎯 Autonomy Dial — {skill_name}</span>
                <div>
                    <span class="dm-badge {rec_badge_class}">AI Recommended: Level {recommended_level} ({prob_percent:.0f}% mastery)</span>
                    <span style="font-size:11px; margin-left:8px; padding:4px 8px; border-radius:12px; background:{'rgba(16, 185, 129, 0.15)' if is_auto else 'rgba(245, 158, 11, 0.15)'}; color:{'#10B981' if is_auto else '#F59E0B'}; font-weight:600;">
                        {'🤖 Mode: Adaptive (Model Decided: Level ' + str(recommended_level) + ')' if is_auto else '✏️ Mode: Manual Override'}
                    </span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # 5 Level selector buttons
    cols = st.columns(5)
    selected_level = current_selected_level

    for lvl in range(5):
        info = config.AUTONOMY_LEVELS[lvl]
        with cols[lvl]:
            is_active = (lvl == current_selected_level)
            is_rec = (lvl == recommended_level)

            if is_active and is_rec:
                btn_label = f"⭐ L{lvl}: {info['short_name']}"
            elif is_active:
                btn_label = f"👉 L{lvl}: {info['short_name']}"
            elif is_rec:
                btn_label = f"💡 L{lvl}: {info['short_name']}"
            else:
                btn_label = f"L{lvl}: {info['short_name']}"

            button_type = "primary" if is_active else "secondary"
            if st.button(btn_label, key=f"{key_prefix}_lvl_{lvl}", type=button_type, use_container_width=True):
                selected_level = lvl
                st.session_state[f"manual_override_{key_prefix}"] = lvl

    # Active Level Card Details
    active_info = config.AUTONOMY_LEVELS[selected_level]
    color = active_info["badge_color"]

    st.markdown(
        f"""
        <div style="background:#172438; border-left: 4px solid {color}; border-radius:8px; padding:14px; margin-top:6px; margin-bottom:12px;">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <span style="font-size:14px; font-weight:700; color:{color};">{active_info['name']}</span>
                <span style="font-size:12px; color:#94A3B8;">Scaffolding: <b>{active_info['assistance']}</b></span>
            </div>
            <p style="font-size:13px; color:#CBD5E1; margin:8px 0 6px 0;">{active_info['description']}</p>
            <div style="font-size:12px; color:#94A3B8; margin-top:6px;">
                <span>🤖 <b>AI Role:</b> {active_info['ai_role']}</span><br>
                <span>👤 <b>Student Role:</b> {active_info['student_role']}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    if not is_auto:
        if st.button(f"⚡ Revert to Model Level (Level {recommended_level})", key=f"{key_prefix}_reset_auto"):
            selected_level = recommended_level
            if f"manual_override_{key_prefix}" in st.session_state:
                del st.session_state[f"manual_override_{key_prefix}"]
            st.rerun()

    return selected_level
