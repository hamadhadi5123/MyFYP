"""
Theme and Styling System for DataMind Desktop PySide6 UI.

Unified Light-First Design System:
- Default Theme ("light"): Clean Cloud Slate (#F8FAFC) + Pure White (#FFFFFF) + Cobalt-Sky (#0284C7 / #0EA5E9)
- Companion Theme ("dark"): Obsidian Navy (#080D16) + Slate (#0F172A) + Luminous Sky (#0EA5E9 / #38BDF8)
- Shared Semantic Colors: Emerald (#059669 / #10B981), Amber (#D97706 / #F59E0B), Red (#DC2626 / #EF4444)
- Zero duplicate QSS blocks: both stylesheets are generated cleanly from a single tokenized palette table.
"""

from __future__ import annotations

PALETTES: dict[str, dict[str, str]] = {
    "light": {
        "name": "light",
        "bg": "#F8FAFC",
        "sidebar": "#FFFFFF",
        "surface": "#FFFFFF",
        "surface_subtle": "#F1F5F9",
        "surface_hover": "#F1F5F9",
        "surface_alt": "#F8FAFC",
        "hero_start": "#F0F9FF",
        "hero_end": "#E0F2FE",
        "hero_border": "#BAE6FD",
        "border": "#E2E8F0",
        "border_strong": "#CBD5E1",
        "text": "#0F172A",
        "text_secondary": "#334155",
        "muted": "#64748B",
        "primary": "#0284C7",
        "primary_hover": "#0369A1",
        "primary_pressed": "#075985",
        "primary_border": "#0284C7",
        "primary_soft": "#E0F2FE",
        "primary_soft_border": "#BAE6FD",
        "primary_soft_text": "#0369A1",
        "accent_text": "#0284C7",
        "success": "#059669",
        "success_hover": "#047857",
        "success_pressed": "#065F46",
        "success_border": "#059669",
        "success_soft": "#ECFDF5",
        "success_text": "#047857",
        "warning": "#D97706",
        "warning_soft": "#FFFBEB",
        "warning_border": "#FDE68A",
        "warning_text": "#B45309",
        "danger": "#DC2626",
        "danger_hover": "#B91C1C",
        "danger_pressed": "#991B1B",
        "danger_soft": "#FEF2F2",
        "danger_border": "#FCA5A5",
        "danger_text": "#DC2626",
        "code_bg": "#F8FAFC",
        "code_fg": "#0369A1",
        "table_alt": "#F8FAFC",
        "table_sel_bg": "#E0F2FE",
        "table_sel_fg": "#0C4A6E",
        "header_bg": "#F1F5F9",
        "chevron": "assets/chevron_down_dark.png",
        "dial_track": "#E2E8F0",
        "dial_hub_bg": "#FFFFFF",
        "dial_hub_border": "#CBD5E1",
        "dial_needle_border": "#0F172A",
    },
    "dark": {
        "name": "dark",
        "bg": "#080D16",
        "sidebar": "#0B1220",
        "surface": "#0F172A",
        "surface_subtle": "#131E30",
        "surface_hover": "#17253B",
        "surface_alt": "#0E1626",
        "hero_start": "#0F172A",
        "hero_end": "#13233B",
        "hero_border": "#1E3A5F",
        "border": "#1E293B",
        "border_strong": "#334155",
        "text": "#F8FAFC",
        "text_secondary": "#CBD5E1",
        "muted": "#94A3B8",
        "primary": "#0EA5E9",
        "primary_hover": "#0284C7",
        "primary_pressed": "#0369A1",
        "primary_border": "#38BDF8",
        "primary_soft": "#0C2540",
        "primary_soft_border": "#0369A1",
        "primary_soft_text": "#7DD3FC",
        "accent_text": "#38BDF8",
        "success": "#10B981",
        "success_hover": "#059669",
        "success_pressed": "#047857",
        "success_border": "#34D399",
        "success_soft": "#064E3B",
        "success_text": "#34D399",
        "warning": "#F59E0B",
        "warning_soft": "#291D09",
        "warning_border": "#78350F",
        "warning_text": "#FBBF24",
        "danger": "#EF4444",
        "danger_hover": "#DC2626",
        "danger_pressed": "#991B1B",
        "danger_soft": "#3F1D1D",
        "danger_border": "#EF4444",
        "danger_text": "#FCA5A5",
        "code_bg": "#060A13",
        "code_fg": "#38BDF8",
        "table_alt": "#0E1626",
        "table_sel_bg": "#0C2D4D",
        "table_sel_fg": "#E0F2FE",
        "header_bg": "#131E30",
        "chevron": "assets/chevron_down.png",
        "dial_track": "#1E293B",
        "dial_hub_bg": "#0F172A",
        "dial_hub_border": "#334155",
        "dial_needle_border": "#FFFFFF",
    },
}


def _build_stylesheet(p: dict[str, str]) -> str:
    """Generate a complete, cohesive Qt stylesheet from a single palette dictionary."""
    return f"""
/* Global Window & Typography */
QMainWindow, QDialog {{
    background-color: {p['bg']};
    color: {p['text']};
    font-family: "Segoe UI", "Inter", -apple-system, sans-serif;
    font-size: 13px;
}}

QWidget {{
    color: {p['text']};
    font-family: "Segoe UI", "Inter", -apple-system, sans-serif;
    font-size: 13px;
    outline: none;
}}

/* Sidebar Navigation Frame */
QFrame#sidebarFrame {{
    background-color: {p['sidebar']};
    border-right: 1px solid {p['border']};
}}

QPushButton.navBtn {{
    background-color: transparent;
    color: {p['text_secondary']};
    text-align: left;
    padding: 10px 14px;
    border-radius: 8px;
    font-weight: 600;
    font-size: 13px;
    border: 1px solid transparent;
    min-height: 22px;
}}

QPushButton.navBtn:hover {{
    background-color: {p['surface_hover']};
    color: {p['text']};
}}

QPushButton.navBtn:checked {{
    background-color: {p['primary_soft']};
    color: {p['primary_soft_text']};
    border: 1px solid {p['primary_soft_border']};
    border-left: 3px solid {p['primary']};
    font-weight: 700;
}}

/* Card Surfaces & Frames */
QFrame.card {{
    background-color: {p['surface']};
    border: 1px solid {p['border']};
    border-radius: 12px;
    padding: 14px;
}}

QFrame.card:hover {{
    border-color: {p['border_strong']};
}}

QFrame.heroCard {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {p['hero_start']}, stop:1 {p['hero_end']});
    border: 1px solid {p['hero_border']};
    border-radius: 12px;
    padding: 0px;
}}

QLabel.heroTitle {{
    font-size: 22px;
    font-weight: 800;
    color: {p['text']};
    letter-spacing: -0.3px;
    border: none;
    background: transparent;
}}

QLabel.badgePrimary {{
    background-color: {p['primary_soft']};
    color: {p['primary_soft_text']};
    font-weight: 700;
    border: 1px solid {p['primary_soft_border']};
    border-radius: 6px;
    padding: 5px 12px;
    font-size: 12px;
}}

QFrame.statCard {{
    background-color: {p['surface']};
    border: 1px solid {p['border']};
    border-radius: 12px;
    padding: 0px;
}}

QFrame.skillCard {{
    background-color: {p['surface']};
    border: 1px solid {p['border']};
    border-radius: 12px;
    padding: 0px;
}}

QFrame.skillCard:hover {{
    border-color: {p['primary_soft_border']};
}}

/* Faculty & Analytics Portal Components */
QFrame.kpiCard {{
    background-color: {p['surface']};
    border: 1px solid {p['border']};
    border-radius: 10px;
    padding: 12px 16px;
}}

QLabel.kpiTitle {{
    color: {p['muted']};
    font-size: 11px;
    font-weight: 700;
    border: none;
    background: transparent;
}}

QLabel.kpiVal {{
    color: {p['text']};
    font-size: 22px;
    font-weight: 800;
    border: none;
    background: transparent;
}}

QLabel.kpiSub {{
    color: {p['muted']};
    font-size: 11px;
    border: none;
    background: transparent;
}}

QFrame.skillCardBox {{
    background-color: {p['surface_subtle']};
    border: 1px solid {p['border']};
    border-radius: 10px;
}}

QLabel.skillCode {{
    color: {p['text']};
    font-size: 13px;
    font-weight: 700;
    border: none;
    background: transparent;
    padding: 0px;
}}

QLabel.skillScore {{
    color: {p['accent_text']};
    font-size: 14px;
    font-weight: 800;
    border: none;
    background: transparent;
    padding: 0px;
}}

QLabel.skillMeta {{
    color: {p['muted']};
    font-size: 11px;
    border: none;
    background: transparent;
    padding: 0px;
}}

QProgressBar.skillProgress {{
    background-color: {p['border']};
    border-radius: 4px;
    border: none;
}}

QProgressBar.skillProgress::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {p['primary']}, stop:1 {p['accent_text']});
    border-radius: 4px;
}}

QFrame.qbCard {{
    background-color: {p['surface']};
    border: 1px solid {p['border']};
    border-radius: 10px;
    padding: 16px;
    margin-bottom: 8px;
}}

QLabel.qbTitle {{
    color: {p['accent_text']};
    font-size: 13px;
    font-weight: 700;
    border: none;
    background: transparent;
}}

QLabel.qbPrompt {{
    color: {p['text']};
    font-size: 13px;
    font-weight: 600;
    border: none;
    background: transparent;
}}

QLabel.qbOption {{
    color: {p['text_secondary']};
    font-size: 12px;
    margin-left: 12px;
    border: none;
    background: transparent;
}}

QLabel.qbOptionCorrect {{
    color: {p['success_text']};
    font-size: 12px;
    font-weight: 700;
    margin-left: 12px;
    border: none;
    background: transparent;
}}

QFrame.rubricBox {{
    background-color: {p['warning_soft']};
    border: 1px solid {p['warning_border']};
    border-left: 3px solid {p['warning']};
    border-radius: 6px;
    padding: 10px;
    margin-top: 6px;
}}

QLabel.rubricTitle {{
    color: {p['warning_text']};
    font-size: 11px;
    font-weight: 700;
    border: none;
    background: transparent;
}}

QLabel.rubricBody {{
    color: {p['text_secondary']};
    font-size: 12px;
    border: none;
    background: transparent;
}}

QLabel.noticeBadge {{
    background-color: {p['primary_soft']};
    color: {p['primary_soft_text']};
    font-size: 11px;
    padding: 5px 10px;
    border-radius: 6px;
    font-weight: 600;
    border: 1px solid {p['primary_soft_border']};
}}

QLabel.versionBadge {{
    background-color: {p['primary_soft']};
    color: {p['primary_soft_text']};
    font-size: 10px;
    font-weight: 700;
    border-radius: 4px;
    padding: 2px 6px;
    border: 1px solid {p['primary_soft_border']};
}}

QFrame#profileBox {{
    background-color: {p['surface_subtle']};
    border: 1px solid {p['border']};
    border-radius: 10px;
    padding: 12px;
}}

QPushButton#logoutBtn {{
    background-color: {p['danger_soft']};
    color: {p['danger_text']};
    border: 1px solid {p['danger_border']};
    border-radius: 8px;
    padding: 7px 14px;
    font-weight: 700;
}}

QPushButton#logoutBtn:hover {{
    background-color: {p['danger']};
    color: #FFFFFF;
    border-color: {p['danger_hover']};
}}

QFrame.subCard, QFrame.whyBox, QFrame.banner {{
    background-color: {p['surface_subtle']};
    border: 1px solid {p['border']};
    border-radius: 10px;
    padding: 12px;
}}

/* Labels */
QLabel {{
    color: {p['text']};
}}

QLabel.muted {{
    color: {p['muted']};
    font-size: 12px;
    border: none;
    background: transparent;
}}

QLabel.title {{
    font-size: 22px;
    font-weight: 800;
    color: {p['text']};
    letter-spacing: -0.3px;
    border: none;
    background: transparent;
}}

QLabel.subtitle {{
    font-size: 13px;
    font-weight: 600;
    color: {p['text_secondary']};
    border: none;
    background: transparent;
}}

QLabel.sectionHeader {{
    font-size: 15px;
    font-weight: 700;
    color: {p['text']};
    border: none;
    background: transparent;
}}

/* Standardized Buttons */
QPushButton {{
    background-color: {p['surface']};
    color: {p['text']};
    border: 1px solid {p['border_strong']};
    border-radius: 8px;
    padding: 7px 16px;
    font-weight: 600;
    font-size: 13px;
    min-height: 22px;
}}

QPushButton:hover {{
    background-color: {p['surface_hover']};
    border-color: {p['primary']};
    color: {p['text']};
}}

QPushButton:pressed {{
    background-color: {p['surface_subtle']};
}}

QPushButton:focus {{
    border-color: {p['primary']};
}}

QPushButton:disabled {{
    background-color: {p['surface_subtle']};
    color: {p['muted']};
    border-color: {p['border']};
}}

QPushButton.primaryBtn {{
    background-color: {p['primary']};
    color: #FFFFFF;
    font-weight: 700;
    font-size: 13px;
    padding: 8px 18px;
    border-radius: 8px;
    border: 1px solid {p['primary_border']};
}}

QPushButton.primaryBtn:hover {{
    background-color: {p['primary_hover']};
    border-color: {p['primary_hover']};
    color: #FFFFFF;
}}

QPushButton.primaryBtn:pressed {{
    background-color: {p['primary_pressed']};
}}

QPushButton.primaryBtn:disabled {{
    background-color: {p['border']};
    color: {p['muted']};
    border-color: {p['border_strong']};
}}

QPushButton.secondaryBtn {{
    background-color: {p['surface']};
    color: {p['text']};
    font-weight: 600;
    font-size: 13px;
    padding: 8px 16px;
    border-radius: 8px;
    border: 1px solid {p['border_strong']};
}}

QPushButton.secondaryBtn:hover {{
    background-color: {p['surface_hover']};
    border-color: {p['primary']};
    color: {p['primary_soft_text']};
}}

QPushButton.secondaryBtn:pressed {{
    background-color: {p['primary_soft']};
}}

QPushButton.successBtn {{
    background-color: {p['success']};
    color: #FFFFFF;
    font-weight: 700;
    font-size: 13px;
    padding: 8px 18px;
    border-radius: 8px;
    border: 1px solid {p['success_border']};
}}

QPushButton.successBtn:hover {{
    background-color: {p['success_hover']};
    color: #FFFFFF;
}}

QPushButton.successBtn:pressed {{
    background-color: {p['success_pressed']};
}}

QPushButton.dangerBtn {{
    background-color: {p['danger']};
    color: #FFFFFF;
    font-weight: 700;
    font-size: 12px;
    padding: 7px 14px;
    border-radius: 8px;
    border: 1px solid {p['danger_hover']};
}}

QPushButton.dangerBtn:hover {{
    background-color: {p['danger_hover']};
}}

QPushButton.subtleDangerBtn {{
    background-color: {p['danger_soft']};
    color: {p['danger_text']};
    font-weight: 600;
    font-size: 12px;
    padding: 5px 12px;
    border-radius: 6px;
    border: 1px solid {p['danger_border']};
}}

QPushButton.subtleDangerBtn:hover {{
    background-color: {p['danger']};
    color: #FFFFFF;
}}

QPushButton.subtleInfoBtn {{
    background-color: {p['primary_soft']};
    color: {p['primary_soft_text']};
    font-weight: 600;
    font-size: 12px;
    padding: 5px 12px;
    border-radius: 6px;
    border: 1px solid {p['primary_soft_border']};
}}

QPushButton.subtleInfoBtn:hover {{
    background-color: {p['primary']};
    color: #FFFFFF;
}}

QPushButton.iconBtn {{
    background-color: {p['surface']};
    color: {p['text_secondary']};
    border: 1px solid {p['border_strong']};
    border-radius: 8px;
    padding: 0px;
    min-width: 0px;
    min-height: 0px;
}}

QPushButton.iconBtn:hover {{
    background-color: {p['surface_hover']};
    border-color: {p['primary']};
}}

QPushButton.linkBtn {{
    background-color: transparent;
    color: {p['accent_text']};
    border: none;
    padding: 2px 4px;
    font-weight: 600;
    font-size: 12px;
}}

QPushButton.linkBtn:hover {{
    color: {p['primary_hover']};
    text-decoration: underline;
}}

/* QMessageBox & Dialog Specific Styling */
QMessageBox {{
    background-color: {p['surface']};
    color: {p['text']};
}}

QMessageBox QLabel {{
    color: {p['text']};
    font-size: 13px;
    background-color: transparent;
}}

QMessageBox QPushButton {{
    background-color: {p['surface_subtle']};
    color: {p['text']};
    border: 1px solid {p['border_strong']};
    border-radius: 6px;
    padding: 6px 20px;
    font-weight: 600;
    font-size: 13px;
    min-width: 80px;
    min-height: 28px;
}}

QMessageBox QPushButton:hover {{
    background-color: {p['primary']};
    border-color: {p['primary']};
    color: #FFFFFF;
}}

QMessageBox QPushButton:pressed {{
    background-color: {p['primary_pressed']};
}}

/* Line Edits & Text Inputs */
QLineEdit, QTextEdit, QPlainTextEdit {{
    background-color: {p['surface']};
    color: {p['text']};
    border: 1px solid {p['border_strong']};
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 13px;
    selection-background-color: {p['primary']};
    selection-color: #FFFFFF;
}}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
    border: 1.5px solid {p['primary']};
    background-color: {p['surface']};
}}

QLineEdit:disabled, QTextEdit:disabled {{
    background-color: {p['surface_subtle']};
    color: {p['muted']};
}}

/* Context Menus & Dropdown Popups */
QMenu {{
    background-color: {p['surface']};
    color: {p['text']};
    border: 1px solid {p['border_strong']};
    border-radius: 8px;
    padding: 6px 4px;
}}

QMenu::item {{
    background-color: transparent;
    color: {p['text']};
    padding: 7px 26px 7px 20px;
    border-radius: 5px;
    font-size: 13px;
    font-weight: 500;
}}

QMenu::item:selected {{
    background-color: {p['primary_soft']};
    color: {p['primary_soft_text']};
    font-weight: 700;
}}

QMenu::item:disabled {{
    color: {p['muted']};
    background-color: transparent;
}}

QMenu::separator {{
    height: 1px;
    background-color: {p['border']};
    margin: 4px 6px;
}}

QMenu::icon {{
    padding-left: 6px;
}}

QMenuBar {{
    background-color: {p['surface']};
    color: {p['text']};
}}

QMenuBar::item:selected {{
    background-color: {p['surface_hover']};
    color: {p['text']};
}}

/* Code Editor Specific */
QPlainTextEdit.codeEditor {{
    font-family: "Cascadia Code", "Consolas", "Courier New", monospace;
    font-size: 13px;
    background-color: {p['code_bg']};
    color: {p['code_fg']};
    border: 1px solid {p['border_strong']};
    border-radius: 8px;
    line-height: 1.45;
    padding: 10px;
}}

QPlainTextEdit.codeEditor:focus {{
    border: 1.5px solid {p['primary']};
}}

/* Tabs & Tab Bars */
QTabWidget::pane {{
    border: 1px solid {p['border']};
    background-color: {p['surface']};
    border-radius: 10px;
    padding: 10px;
}}

QTabBar::tab {{
    background-color: {p['surface_subtle']};
    color: {p['muted']};
    border: 1px solid {p['border']};
    border-bottom: none;
    padding: 9px 18px;
    margin-right: 4px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    font-weight: 600;
    font-size: 13px;
}}

QTabBar::tab:selected {{
    background-color: {p['surface']};
    color: {p['primary_soft_text']};
    border-color: {p['border_strong']};
    border-bottom: 2px solid {p['primary']};
}}

QTabBar::tab:hover:!selected {{
    background-color: {p['surface_hover']};
    color: {p['text']};
}}

QTabWidget#facultyTabs QTabBar::tab,
QTabWidget#adminTabs QTabBar::tab {{
    padding: 8px 14px;
    font-size: 12px;
}}

/* Tables & Table Views */
QTableView, QTableWidget {{
    background-color: {p['surface']};
    alternate-background-color: {p['table_alt']};
    color: {p['text']};
    gridline-color: {p['border']};
    border: 1px solid {p['border_strong']};
    border-radius: 8px;
    selection-background-color: {p['table_sel_bg']};
    selection-color: {p['table_sel_fg']};
}}

QTableView::item {{
    padding: 6px 8px;
    color: {p['text']};
}}

QTableView::item:alternate {{
    background-color: {p['table_alt']};
    color: {p['text']};
}}

QTableView::item:selected {{
    background-color: {p['table_sel_bg']};
    color: {p['table_sel_fg']};
}}

QHeaderView {{
    background-color: {p['header_bg']};
    border: none;
}}

QHeaderView::section {{
    background-color: {p['header_bg']};
    color: {p['text_secondary']};
    border: none;
}}

QHeaderView::section:horizontal {{
    background-color: {p['header_bg']};
    color: {p['text_secondary']};
    padding: 8px 10px;
    font-weight: 700;
    font-size: 12px;
    border-right: 1px solid {p['border']};
    border-bottom: 1.5px solid {p['border_strong']};
}}

QHeaderView::section:vertical {{
    background-color: {p['table_alt']};
    color: {p['muted']};
    padding: 0px 8px;
    font-weight: 600;
    font-size: 11px;
    border-right: 1px solid {p['border']};
    border-bottom: 1px solid {p['border']};
}}

QHeaderView::section:vertical:checked {{
    background-color: {p['primary_soft']};
    color: {p['primary_soft_text']};
    font-weight: 700;
}}

QTableCornerButton::section {{
    background-color: {p['header_bg']};
    border: none;
    border-right: 1px solid {p['border']};
    border-bottom: 1.5px solid {p['border_strong']};
}}

/* ComboBox Dropdowns */
QComboBox {{
    background-color: {p['surface']};
    color: {p['text']};
    border: 1px solid {p['border_strong']};
    border-radius: 8px;
    padding: 7px 12px;
    font-size: 13px;
    min-height: 20px;
}}

QComboBox:hover {{
    border-color: {p['primary']};
}}

QComboBox:focus {{
    border-color: {p['primary']};
}}

QComboBox::drop-down {{
    border: none;
    width: 24px;
}}

QComboBox::down-arrow {{
    image: url({p['chevron']});
    width: 12px;
    height: 12px;
    margin-right: 8px;
}}

QComboBox QAbstractItemView {{
    background-color: {p['surface']};
    color: {p['text']};
    border: 1px solid {p['border_strong']};
    border-radius: 6px;
    selection-background-color: {p['primary']};
    selection-color: #FFFFFF;
    padding: 4px;
}}

/* Progress Bars */
QProgressBar {{
    background-color: {p['border']};
    border: none;
    border-radius: 6px;
    text-align: center;
    color: {p['text']};
    font-weight: 600;
    font-size: 11px;
    height: 18px;
}}

QProgressBar::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {p['primary']}, stop:1 {p['accent_text']});
    border-radius: 6px;
}}

/* Checkboxes and Radio Buttons */
QCheckBox, QRadioButton {{
    color: {p['text']};
    spacing: 10px;
    font-size: 13px;
    background: transparent;
}}

QCheckBox:hover, QRadioButton:hover {{
    color: {p['primary']};
}}

QCheckBox::indicator, QRadioButton::indicator {{
    width: 18px;
    height: 18px;
    border: 1.5px solid {p['border_strong']};
    background-color: {p['surface']};
    border-radius: 5px;
}}

QRadioButton::indicator {{
    border-radius: 9px;
}}

QCheckBox::indicator:hover, QRadioButton::indicator:hover {{
    border-color: {p['primary']};
}}

QCheckBox::indicator:checked {{
    background-color: {p['primary']};
    border: 1.5px solid {p['primary_hover']};
    image: url(assets/check_white.png);
}}

QRadioButton::indicator:checked {{
    background-color: {p['primary']};
    border: 1.5px solid {p['primary_hover']};
}}

/* Sliders */
QSlider::groove:horizontal {{
    height: 6px;
    background: {p['border']};
    border-radius: 3px;
}}

QSlider::sub-page:horizontal {{
    background: {p['primary']};
    border-radius: 3px;
}}

QSlider::handle:horizontal {{
    background: {p['surface']};
    border: 2px solid {p['primary']};
    width: 16px;
    height: 16px;
    margin-top: -5px;
    margin-bottom: -5px;
    border-radius: 8px;
}}

QSlider::handle:horizontal:hover {{
    background: {p['primary_soft']};
}}

/* List Widgets */
QListWidget {{
    background-color: {p['surface']};
    border: 1px solid {p['border_strong']};
    border-radius: 8px;
    color: {p['text']};
    padding: 6px;
}}

QListWidget::item {{
    padding: 9px 12px;
    border-radius: 6px;
    margin-bottom: 4px;
    border: 1px solid transparent;
}}

QListWidget::item:hover {{
    background-color: {p['surface_hover']};
    color: {p['text']};
}}

QListWidget::item:selected {{
    background-color: {p['primary_soft']};
    border-color: {p['primary_soft_border']};
    color: {p['primary_soft_text']};
    font-weight: 600;
}}

/* Splitters */
QSplitter::handle {{
    background-color: {p['border']};
    width: 2px;
    height: 2px;
}}

QSplitter::handle:hover {{
    background-color: {p['primary']};
}}

/* Scroll Areas & Viewports */
QScrollArea {{
    background-color: transparent;
    border: none;
}}

QScrollArea > QWidget > QWidget {{
    background-color: transparent;
}}

/* Scrollbars */
QScrollBar:vertical {{
    border: none;
    background: transparent;
    width: 8px;
    margin: 0px;
}}

QScrollBar::handle:vertical {{
    background: {p['border_strong']};
    min-height: 24px;
    border-radius: 4px;
}}

QScrollBar::handle:vertical:hover {{
    background: {p['muted']};
}}

QScrollBar:horizontal {{
    border: none;
    background: transparent;
    height: 8px;
    margin: 0px;
}}

QScrollBar::handle:horizontal {{
    background: {p['border_strong']};
    min-width: 24px;
    border-radius: 4px;
}}

QScrollBar::add-line, QScrollBar::sub-line {{
    width: 0px;
    height: 0px;
}}
"""


LIGHT_THEME_QSS = _build_stylesheet(PALETTES["light"])
DARK_THEME_QSS = _build_stylesheet(PALETTES["dark"])

CURRENT_THEME = "light"


def set_current_theme(theme_name: str):
    """Set the active application theme name ('light' or 'dark')."""
    global CURRENT_THEME
    CURRENT_THEME = "dark" if (theme_name or "").strip().lower() == "dark" else "light"


def get_current_theme() -> str:
    """Return the active theme name ('light' or 'dark')."""
    return CURRENT_THEME


def is_dark_theme() -> bool:
    """Return True if active theme is dark, False otherwise."""
    return CURRENT_THEME == "dark"


def get_palette(theme_name: str | None = None) -> dict[str, str]:
    """Return the color token dictionary for the active or requested theme."""
    key = (theme_name or CURRENT_THEME).strip().lower()
    return PALETTES["dark"] if key == "dark" else PALETTES["light"]


def get_stylesheet(theme_name: str = "light") -> str:
    """Return application stylesheet for the given theme."""
    set_current_theme(theme_name)
    if (theme_name or "").strip().lower() == "dark":
        return DARK_THEME_QSS
    return LIGHT_THEME_QSS


def clear_layout(layout) -> None:
    """Safely detach and schedule deletion of all widgets/sub-layouts in a Qt layout."""
    while layout.count():
        item = layout.takeAt(0)
        if item is None:
            continue
        widget = item.widget()
        if widget is not None:
            widget.hide()
            widget.deleteLater()
        else:
            child_layout = item.layout()
            if child_layout is not None:
                clear_layout(child_layout)
