"""
Unified Theme CSS and Brand Asset Helpers for DataMind Streamlit Web Edition.
Uses the exact tokenized Light/Dark palettes defined in ui.theme.PALETTES.
"""

import base64
from pathlib import Path
import streamlit as st
from ui.theme import get_palette
import config


def asset_base64(filename: str) -> str:
    """Return base64 encoded string for an image asset in assets/."""
    path = config.ASSETS_DIR / filename
    if not path.exists():
        return ""
    return base64.b64encode(path.read_bytes()).decode("ascii")


def autonomy_dial_svg(level: int, prob: float) -> str:
    """Render an inline SVG gauge matching the desktop AutonomyDialWidget."""
    lvl = max(0, min(4, int(level or 0)))
    colors = {0: "#DC2626", 1: "#D97706", 2: "#D97706", 3: "#0284C7", 4: "#059669"}
    labels = {
        0: "Level 0 • Direct Guide",
        1: "Level 1 • Subgoal Plan",
        2: "Level 2 • Faded Example",
        3: "Level 3 • Check My Work",
        4: "Level 4 • Full Autonomy",
    }
    arc_ends = {
        0: (18, 60),
        1: (32, 30),
        2: (65, 16),
        3: (98, 30),
        4: (112, 60),
    }
    nx, ny = arc_ends[lvl]
    col = colors[lvl]
    large_arc = 0
    return f"""
    <div style="display:flex; align-items:center; gap:16px; padding:12px 14px; border-radius:12px;
                background:var(--dm-surface); border:1px solid var(--dm-border);">
      <svg width="110" height="68" viewBox="0 0 130 76" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M18 60 A 47 47 0 0 1 112 60" stroke="#E2E8F0" stroke-width="10" stroke-linecap="round"/>
        <path d="M18 60 A 47 47 0 {large_arc} 1 {nx} {ny}" stroke="{col}" stroke-width="10" stroke-linecap="round"/>
        <line x1="65" y1="60" x2="{nx}" y2="{ny}" stroke="var(--dm-text)" stroke-width="3" stroke-linecap="round"/>
        <circle cx="65" cy="60" r="6" fill="var(--dm-surface)" stroke="var(--dm-text)" stroke-width="2.5"/>
      </svg>
      <div>
        <div style="font-size:16px; font-weight:800; color:var(--dm-text);">Autonomy Dial: Level {lvl}</div>
        <div style="display:inline-block; margin-top:4px; padding:3px 9px; border-radius:6px;
                    background:var(--dm-primary-soft); color:var(--dm-primary-text); font-size:12px; font-weight:700;">
          {labels[lvl]} • P(Success) = {int(round(prob * 100))}%
        </div>
      </div>
    </div>
    """


def inject_web_styles(theme_name: str = "light") -> None:
    """Inject consistent Light-first DataMind desktop styling into Streamlit."""
    pal = get_palette("dark" if (theme_name or "").lower() == "dark" else "light")
    st.markdown(
        f"""
        <style>
        :root {{
            color-scheme: {pal['name']};
            --dm-bg: {pal['bg']};
            --dm-surface: {pal['surface']};
            --dm-subtle: {pal['surface_subtle']};
            --dm-hero-start: {pal['hero_start']};
            --dm-hero-end: {pal['hero_end']};
            --dm-hero-border: {pal['hero_border']};
            --dm-border: {pal['border']};
            --dm-border-strong: {pal['border_strong']};
            --dm-text: {pal['text']};
            --dm-sec: {pal['text_secondary']};
            --dm-muted: {pal['muted']};
            --dm-primary: {pal['primary']};
            --dm-primary-soft: {pal['primary_soft']};
            --dm-primary-text: {pal['primary_soft_text']};
            --dm-success: {pal['success']};
            --dm-success-soft: {pal['success_soft']};
            --dm-success-text: {pal['success_text']};
            --dm-warning: {pal['warning']};
            --dm-danger: {pal['danger']};
            --dm-code-bg: {pal['code_bg']};
            --dm-code-fg: {pal['code_fg']};
        }}

        /* Top Header & App Root (prevent OS dark mode from painting black bar) */
        html, body, .stApp, [data-testid="stAppViewContainer"] {{
            background-color: {pal['bg']} !important;
            color: {pal['text']} !important;
            font-family: 'Inter', 'Segoe UI', system-ui, sans-serif !important;
        }}
        [data-testid="stHeader"] {{
            background-color: {pal['bg']} !important;
            border-bottom: 1px solid {pal['border']} !important;
        }}
        [data-testid="stHeader"] button, [data-testid="stHeader"] svg {{
            color: {pal['text_secondary']} !important;
            fill: {pal['text_secondary']} !important;
        }}

        /* Sidebar */
        section[data-testid="stSidebar"] {{
            background-color: {pal['sidebar']} !important;
            border-right: 1px solid {pal['border']} !important;
        }}
        section[data-testid="stSidebar"] * {{
            color: {pal['text']} !important;
        }}

        /* Typography & Widget Labels (force crisp contrast on Light & Dark) */
        .stApp p, .stApp span, .stApp li, .stApp h1, .stApp h2, .stApp h3, .stApp h4 {{
            color: {pal['text']};
        }}
        [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{
            color: {pal['muted']} !important;
        }}
        [data-testid="stWidgetLabel"] p,
        [data-testid="stWidgetLabel"] label {{
            color: {pal['text_secondary']} !important;
            font-weight: 600 !important;
            font-size: 13px !important;
        }}

        /* Auth & Bordered Containers */
        [data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: {pal['surface']} !important;
            border: 1px solid {pal['border']} !important;
            border-radius: 16px !important;
            box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04) !important;
        }}

        /* Text Inputs, Password Inputs, Textareas */
        [data-baseweb="input"],
        [data-baseweb="base-input"],
        [data-baseweb="textarea"] {{
            background-color: {pal['surface']} !important;
            border: 1.5px solid {pal['border_strong']} !important;
            border-radius: 9px !important;
            color: {pal['text']} !important;
        }}
        [data-baseweb="input"]:focus-within,
        [data-baseweb="base-input"]:focus-within,
        [data-baseweb="textarea"]:focus-within {{
            border-color: {pal['primary']} !important;
            box-shadow: 0 0 0 2px {pal['primary_soft']} !important;
        }}
        [data-baseweb="input"] input,
        [data-baseweb="base-input"] input,
        [data-baseweb="textarea"] textarea {{
            background-color: transparent !important;
            color: {pal['text']} !important;
            -webkit-text-fill-color: {pal['text']} !important;
            caret-color: {pal['primary']} !important;
        }}
        [data-baseweb="input"] input::placeholder,
        [data-baseweb="base-input"] input::placeholder,
        [data-baseweb="textarea"] textarea::placeholder {{
            color: {pal['muted']} !important;
            -webkit-text-fill-color: {pal['muted']} !important;
            opacity: 1 !important;
        }}
        [data-testid="stTextInput"] button {{
            background: transparent !important;
            border: none !important;
        }}
        [data-testid="stTextInput"] button svg {{
            fill: {pal['muted']} !important;
            color: {pal['muted']} !important;
        }}

        /* Selectbox & Popover Dropdowns */
        [data-baseweb="select"] > div {{
            background-color: {pal['surface']} !important;
            border: 1.5px solid {pal['border_strong']} !important;
            border-radius: 9px !important;
            color: {pal['text']} !important;
        }}
        [data-baseweb="select"] span,
        [data-baseweb="select"] svg {{
            color: {pal['text']} !important;
            fill: {pal['text_secondary']} !important;
        }}
        [data-baseweb="popover"],
        [data-baseweb="popover"] ul,
        ul[role="listbox"],
        ul[role="listbox"] li {{
            background-color: {pal['surface']} !important;
            color: {pal['text']} !important;
        }}
        ul[role="listbox"] li:hover {{
            background-color: {pal['surface_subtle']} !important;
        }}

        /* Radio & Checkbox */
        [data-baseweb="radio"] label,
        [data-baseweb="radio"] p,
        [data-baseweb="checkbox"] label,
        [data-baseweb="checkbox"] p {{
            color: {pal['text']} !important;
            font-weight: 500 !important;
        }}

        /* Segmented Control (Auth Sign In / Create Account pills) */
        [data-baseweb="button-group"] {{
            background-color: {pal['surface_subtle']} !important;
            border-radius: 10px !important;
            padding: 3px !important;
            border: 1px solid {pal['border']} !important;
        }}
        [data-baseweb="button-group"] button {{
            border-radius: 8px !important;
            color: {pal['text_secondary']} !important;
            font-weight: 600 !important;
        }}
        [data-baseweb="button-group"] button[aria-pressed="true"],
        [data-baseweb="button-group"] button[aria-selected="true"] {{
            background-color: {pal['surface']} !important;
            color: {pal['primary']} !important;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.08) !important;
        }}

        /* Tabs */
        [data-baseweb="tab-list"] {{
            background: transparent !important;
            border-bottom: 1.5px solid {pal['border']} !important;
            gap: 6px !important;
        }}
        [data-baseweb="tab"] {{
            background-color: {pal['surface_subtle']} !important;
            color: {pal['text_secondary']} !important;
            border-radius: 8px 8px 0 0 !important;
            padding: 8px 16px !important;
            font-weight: 600 !important;
        }}
        [data-baseweb="tab"][aria-selected="true"] {{
            background-color: {pal['primary_soft']} !important;
            color: {pal['primary_soft_text']} !important;
        }}

        /* File Uploader & Expander */
        [data-testid="stFileUploaderDropzone"] {{
            background-color: {pal['surface']} !important;
            border: 1.5px dashed {pal['border_strong']} !important;
            border-radius: 12px !important;
            color: {pal['text']} !important;
        }}
        [data-testid="stExpander"] {{
            background-color: {pal['surface']} !important;
            border: 1px solid {pal['border']} !important;
            border-radius: 10px !important;
        }}

        /* Buttons: Primary, Secondary, Download (Streamlit >=1.40 uses stBaseButton-*) */
        button[kind="primary"],
        [data-testid="stBaseButton-primary"] {{
            background-color: {pal['primary']} !important;
            border: 1px solid {pal['primary']} !important;
            color: #FFFFFF !important;
            font-weight: 700 !important;
            border-radius: 9px !important;
            min-height: 42px !important;
        }}
        button[kind="primary"] *,
        [data-testid="stBaseButton-primary"] * {{
            color: #FFFFFF !important;
        }}
        button[kind="primary"]:hover,
        [data-testid="stBaseButton-primary"]:hover {{
            background-color: {pal['primary_hover']} !important;
            border-color: {pal['primary_hover']} !important;
        }}

        button[kind="secondary"],
        [data-testid="stBaseButton-secondary"],
        [data-testid="stDownloadButton"] button {{
            background-color: {pal['surface']} !important;
            border: 1.5px solid {pal['border_strong']} !important;
            color: {pal['text']} !important;
            font-weight: 600 !important;
            border-radius: 9px !important;
            min-height: 40px !important;
        }}
        button[kind="secondary"] *,
        [data-testid="stBaseButton-secondary"] *,
        [data-testid="stDownloadButton"] button * {{
            color: {pal['text']} !important;
        }}
        button[kind="secondary"]:hover,
        [data-testid="stBaseButton-secondary"]:hover,
        [data-testid="stDownloadButton"] button:hover {{
            background-color: {pal['surface_subtle']} !important;
            border-color: {pal['primary']} !important;
        }}

        /* Custom Cards matching Desktop UI */
        .dm-card {{
            background: {pal['surface']};
            border: 1px solid {pal['border']};
            border-radius: 12px;
            padding: 18px 20px;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
            margin-bottom: 12px;
        }}
        .dm-hero-banner {{
            background: linear-gradient(135deg, {pal['hero_start']}, {pal['hero_end']});
            border: 1px solid {pal['hero_border']};
            border-radius: 14px;
            padding: 20px 24px;
            margin-bottom: 14px;
        }}
        .dm-kpi {{
            background: {pal['surface']};
            border: 1px solid {pal['border']};
            border-radius: 12px;
            padding: 14px 16px;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }}
        .dm-kpi-lbl {{ font-size: 12px; font-weight: 600; color: {pal['muted']}; }}
        .dm-kpi-val {{ font-size: 22px; font-weight: 800; color: {pal['text']}; margin-top: 2px; }}
        .dm-kpi-sub {{ font-size: 11px; color: {pal['muted']}; margin-top: 2px; }}
        .dm-chat-user {{
            background: {pal['primary_soft']};
            border: 1px solid {pal['primary_soft_border']};
            border-radius: 10px;
            padding: 10px 14px;
            margin-bottom: 10px;
            color: {pal['text']};
        }}
        .dm-chat-bot {{
            background: {pal['surface']};
            border: 1px solid {pal['border_strong']};
            border-left: 4px solid {pal['primary']};
            border-radius: 10px;
            padding: 12px 16px;
            margin-bottom: 12px;
            color: {pal['text']};
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
