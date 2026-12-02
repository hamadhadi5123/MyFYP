"""
Theme and Styling System for Outgrow Desktop PySide6 UI.
Provides an ultra-modern, professional developer-tool design system (Linear / Cursor / Raycast style):
- Dark Theme: Deep space slate (#0B0F19 -> #111827 -> #1F2937 -> #374151)
- Light Theme: Crisp, high-contrast clean slate (#F8FAFC -> #FFFFFF -> #E2E8F0 -> #CBD5E1)
- High-contrast vibrant accents: Indigo (#6366F1 / #4F46E5), Emerald (#10B981), Sky (#38BDF8), Rose (#F43F5E), Amber (#F59E0B)
- Full support for all Qt controls (QTableView, QTableWidget, QComboBox, QRadioButton, QCheckBox, QProgressBar, QScrollBar, QSplitter)
- Zero white-on-white clipping, zero unstyled controls.
"""

DARK_THEME_QSS = """
/* Global Window & Typography - High-Contrast Deep Slate Navy */
QMainWindow, QDialog {
    background-color: #0A0F1D; /* #0B0F19 legacy fallback */
    color: #F8FAFC;
    font-family: "Segoe UI", "Inter", -apple-system, sans-serif;
    font-size: 13px;
}

QWidget {
    color: #F8FAFC;
    font-family: "Segoe UI", "Inter", -apple-system, sans-serif;
    font-size: 13px;
    outline: none;
}

/* Sidebar Navigation Frame */
QFrame#sidebarFrame {
    background-color: #070D18;
    border-right: 1.5px solid #1E293B;
}

QPushButton.navBtn {
    background-color: transparent;
    color: #CBD5E1;
    text-align: left;
    padding: 12px 18px;
    border-radius: 8px;
    font-weight: 600;
    font-size: 13px;
    border: 1px solid transparent;
}

QPushButton.navBtn:hover {
    background-color: #15223C;
    color: #FFFFFF;
}

QPushButton.navBtn:checked {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1E1B4B, stop:1 #272274);
    color: #FFFFFF;
    border: 1.5px solid #6366F1;
    border-left: 4px solid #818CF8;
    font-weight: 700;
}

/* Card Surfaces & Frames */
QFrame.card {
    background-color: #111C35;
    border: 1.5px solid #22355A;
    border-radius: 12px;
    padding: 16px;
}

QFrame.card:hover {
    border-color: #3B82F6;
}

QFrame.heroCard {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #111C35, stop:1 #1A2849);
    border: 1.5px solid #233860;
    border-radius: 14px;
    padding: 16px;
}

QLabel.heroTitle {
    font-size: 24px;
    font-weight: 800;
    color: #FFFFFF;
    letter-spacing: -0.3px;
}

QLabel.badgePrimary {
    background-color: #1E1B4B;
    color: #C7D2FE;
    font-weight: 800;
    border: 1.5px solid #6366F1;
    border-radius: 8px;
    padding: 6px 14px;
    font-size: 13px;
}

QFrame.statCard {
    background-color: #12203E;
    border: 1.5px solid #22355A;
    border-radius: 12px;
    padding: 14px;
}

QFrame.skillCard {
    background-color: #111C35;
    border: 1.5px solid #22355A;
    border-radius: 12px;
    padding: 16px;
}

QFrame.skillCard:hover {
    border-color: #3B82F6;
}

/* Faculty & Analytics Portal Components (Dark Theme) */
QFrame.kpiCard {
    background-color: #0F172A;
    border: 1.5px solid #1E293B;
    border-radius: 8px;
    padding: 12px 16px;
}

QLabel.kpiTitle {
    color: #94A3B8;
    font-size: 11px;
    font-weight: 700;
    border: none;
    background: transparent;
}

QLabel.kpiVal {
    color: #FFFFFF;
    font-size: 20px;
    font-weight: 800;
    border: none;
    background: transparent;
}

QLabel.kpiSub {
    color: #64748B;
    font-size: 10px;
    border: none;
    background: transparent;
}

QFrame.skillCardBox {
    background-color: #111C35;
    border: 1.5px solid #22355A;
    border-radius: 8px;
}

QLabel.skillCode {
    color: #FFFFFF;
    font-size: 13px;
    font-weight: 700;
    border: none;
    background: transparent;
    padding: 0px;
}

QLabel.skillScore {
    color: #38BDF8;
    font-size: 14px;
    font-weight: 800;
    border: none;
    background: transparent;
    padding: 0px;
}

QLabel.skillMeta {
    color: #94A3B8;
    font-size: 11px;
    border: none;
    background: transparent;
    padding: 0px;
}

QProgressBar.skillProgress {
    background-color: #0A0F1D;
    border-radius: 4px;
    border: none;
}

QProgressBar.skillProgress::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4F46E5, stop:1 #38BDF8);
    border-radius: 4px;
}

QFrame.qbCard {
    background-color: #111C35;
    border: 1.5px solid #1E2E4E;
    border-radius: 8px;
    padding: 16px;
    margin-bottom: 8px;
}

QLabel.qbTitle {
    color: #818CF8;
    font-size: 13px;
    font-weight: 700;
    border: none;
    background: transparent;
}

QLabel.qbPrompt {
    color: #FFFFFF;
    font-size: 12px;
    font-weight: 600;
    border: none;
    background: transparent;
}

QLabel.qbOption {
    color: #94A3B8;
    font-size: 11px;
    margin-left: 12px;
    border: none;
    background: transparent;
}

QLabel.qbOptionCorrect {
    color: #34D399;
    font-size: 11px;
    font-weight: 700;
    margin-left: 12px;
    border: none;
    background: transparent;
}

QFrame.rubricBox {
    background-color: #0A0F1D;
    border: 1px solid #1E293B;
    border-left: 3px solid #F59E0B;
    border-radius: 4px;
    padding: 10px;
    margin-top: 6px;
}

QLabel.rubricTitle {
    color: #F59E0B;
    font-size: 11px;
    font-weight: 700;
    border: none;
    background: transparent;
}

QLabel.rubricBody {
    color: #CBD5E1;
    font-size: 11px;
    border: none;
    background: transparent;
}

QLabel.noticeBadge {
    background-color: #1E293B;
    color: #94A3B8;
    font-size: 11px;
    padding: 5px 10px;
    border-radius: 6px;
    font-weight: 600;
    border: 1px solid #334155;
}

QLabel.versionBadge {
    background-color: #1E293B;
    color: #818CF8;
    font-size: 10px;
    font-weight: 800;
    border-radius: 4px;
    padding: 2px 6px;
    border: 1px solid #334155;
}

QFrame#profileBox {
    background-color: #0E1626;
    border: 1.5px solid #1E293B;
    border-radius: 10px;
    padding: 12px;
}

QPushButton#logoutBtn {
    background-color: #3F1D1D;
    color: #F87171;
    border: 1.5px solid #EF4444;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 800;
}

QPushButton#logoutBtn:hover {
    background-color: #DC2626;
    color: #FFFFFF;
    border-color: #EF4444;
}

QFrame.subCard, QFrame.whyBox, QFrame.banner {
    background-color: #0E1729;
    border: 1.5px solid #1E293B;
    border-radius: 10px;
    padding: 14px;
}

/* Labels */
QLabel {
    color: #F8FAFC;
}

QLabel.muted {
    color: #94A3B8;
    font-size: 12px;
}

QLabel.title {
    font-size: 24px;
    font-weight: 800;
    color: #FFFFFF;
    letter-spacing: -0.3px;
}

QLabel.subtitle {
    font-size: 14px;
    font-weight: 600;
    color: #E2E8F0;
}

QLabel.sectionHeader {
    font-size: 16px;
    font-weight: 800;
    color: #FFFFFF;
}

/* Buttons (Dark Theme) */
QPushButton {
    background-color: #1E293B;
    color: #F8FAFC;
    border: 1.5px solid #334155;
    border-radius: 7px;
    padding: 8px 20px;
    font-weight: 700;
    font-size: 13px;
    min-width: 75px;
    min-height: 26px;
}

QPushButton:hover {
    background-color: #2D3E5B;
    border-color: #4F46E5;
    color: #FFFFFF;
}

QPushButton:pressed {
    background-color: #0F172A;
    border-color: #38BDF8;
}

QPushButton:focus {
    border-color: #6366F1;
}

/* QMessageBox & Dialog Specific Styling (Dark Theme) */
QMessageBox {
    background-color: #0A0F1D;
    color: #F8FAFC;
}

QMessageBox QLabel {
    color: #F8FAFC;
    font-size: 13px;
    background-color: transparent;
}

QMessageBox QPushButton {
    background-color: #1E293B;
    color: #FFFFFF;
    border: 1.5px solid #4F46E5;
    border-radius: 6px;
    padding: 6px 22px;
    font-weight: 700;
    font-size: 13px;
    min-width: 80px;
    min-height: 28px;
}

QMessageBox QPushButton:hover {
    background-color: #4F46E5;
    border-color: #818CF8;
    color: #FFFFFF;
}

QMessageBox QPushButton:pressed {
    background-color: #3730A3;
}

QPushButton.primaryBtn {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4F46E5, stop:1 #6366F1);
    color: #FFFFFF;
    font-weight: 700;
    font-size: 13px;
    padding: 10px 22px;
    border-radius: 8px;
    border: 1.5px solid #818CF8;
}

QPushButton.primaryBtn:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4338CA, stop:1 #4F46E5);
    border-color: #A5B4FC;
}

QPushButton.primaryBtn:pressed {
    background-color: #3730A3;
}

QPushButton.primaryBtn:disabled {
    background-color: #1A2642;
    color: #64748B;
    border-color: #2E4068;
}

QPushButton.secondaryBtn {
    background-color: #1A2642;
    color: #F1F5F9;
    font-weight: 600;
    font-size: 13px;
    padding: 9px 18px;
    border-radius: 8px;
    border: 1.5px solid #2E4068;
}

QPushButton.secondaryBtn:hover {
    background-color: #24355C;
    color: #FFFFFF;
    border-color: #3B82F6;
}

QPushButton.secondaryBtn:pressed {
    background-color: #0F172A;
}

QPushButton.successBtn {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #059669, stop:1 #10B981);
    color: #FFFFFF;
    font-weight: 700;
    font-size: 13px;
    padding: 10px 22px;
    border-radius: 8px;
    border: 1.5px solid #34D399;
}

QPushButton.successBtn:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #047857, stop:1 #059669);
    border-color: #6EE7B7;
}

QPushButton.successBtn:pressed {
    background-color: #065F46;
}

QPushButton.dangerBtn {
    background-color: #DC2626;
    color: #FFFFFF;
    font-weight: 700;
    font-size: 12px;
    padding: 8px 16px;
    border-radius: 6px;
    border: 1.5px solid #EF4444;
}

QPushButton.dangerBtn:hover {
    background-color: #B91C1C;
}

/* Line Edits & Text Inputs */
QLineEdit, QTextEdit, QPlainTextEdit {
    background-color: #0A101D;
    color: #FFFFFF;
    border: 1.5px solid #25334E;
    border-radius: 8px;
    padding: 9px 12px;
    font-size: 13px;
    selection-background-color: #4F46E5;
    selection-color: #FFFFFF;
}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
    border: 1.5px solid #6366F1;
    background-color: #0F172A;
}

QLineEdit:disabled, QTextEdit:disabled {
    background-color: #111827;
    color: #64748B;
}

/* Context Menus & Dropdown Popups (Right-click menu: Cut, Copy, Paste, Select All) */
QMenu {
    background-color: #0F172A;
    color: #F8FAFC;
    border: 1.5px solid #334155;
    border-radius: 8px;
    padding: 6px 4px;
}

QMenu::item {
    background-color: transparent;
    color: #F8FAFC;
    padding: 7px 28px 7px 22px;
    border-radius: 5px;
    font-size: 13px;
    font-weight: 500;
}

QMenu::item:selected {
    background-color: #4F46E5;
    color: #FFFFFF;
    font-weight: 700;
}

QMenu::item:disabled {
    color: #64748B;
    background-color: transparent;
}

QMenu::separator {
    height: 1px;
    background-color: #1E293B;
    margin: 4px 6px;
}

QMenu::icon {
    padding-left: 6px;
}

QMenuBar {
    background-color: #0A0F1D;
    color: #F8FAFC;
}

QMenuBar::item:selected {
    background-color: #1E293B;
    color: #FFFFFF;
}

/* Code Editor Specific */
QPlainTextEdit.codeEditor {
    font-family: "Cascadia Code", "Consolas", "Courier New", monospace;
    font-size: 13px;
    background-color: #060A13;
    color: #38BDF8;
    border: 1.5px solid #1E293B;
    border-radius: 8px;
    line-height: 1.4;
    padding: 12px;
}

QPlainTextEdit.codeEditor:focus {
    border: 1.5px solid #6366F1;
}

/* Tabs & Tab Bars */
QTabWidget::pane {
    border: 1.5px solid #22355A;
    background-color: #111C35;
    border-radius: 8px;
    padding: 8px;
}

QTabBar::tab {
    background-color: #0A101D;
    color: #94A3B8;
    border: 1.5px solid #22355A;
    border-bottom: none;
    padding: 9px 20px;
    margin-right: 4px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    font-weight: 600;
    font-size: 13px;
}

QTabBar::tab:selected {
    background-color: #111C35;
    color: #818CF8;
    border-color: #3B82F6;
    border-bottom: 2px solid #6366F1;
}

QTabBar::tab:hover:!selected {
    background-color: #15223C;
    color: #E2E8F0;
}

QTabWidget#facultyTabs QTabBar::tab,
QTabWidget#adminTabs QTabBar::tab {
    padding: 8px 14px;
    font-size: 12px;
}

/* Tables & Table Views */
QTableView, QTableWidget {
    background-color: #0A101D;
    alternate-background-color: #0E1626;
    color: #F8FAFC;
    gridline-color: #1E293B;
    border: 1.5px solid #1E293B;
    border-radius: 8px;
    selection-background-color: #312E81;
    selection-color: #FFFFFF;
}

QTableView::item {
    padding: 8px;
    color: #F8FAFC;
}

QTableView::item:alternate {
    background-color: #0E1626;
    color: #F8FAFC;
}

QTableView::item:selected {
    background-color: #312E81;
    color: #E0E7FF;
}

QHeaderView {
    background-color: #0E1729;
    border: none;
}

QHeaderView::section {
    background-color: #0E1729;
    color: #CBD5E1;
    border: none;
}

QHeaderView::section:horizontal {
    background-color: #0E1729;
    color: #CBD5E1;
    padding: 8px 12px;
    font-weight: 700;
    font-size: 12px;
    border-right: 1px solid #1E293B;
    border-bottom: 2px solid #25334E;
}

QHeaderView::section:vertical {
    background-color: #0A111F;
    color: #64748B;
    padding: 0px 8px;
    font-weight: 600;
    font-size: 11px;
    border-right: 1px solid #1E293B;
    border-bottom: 1px solid #1E293B;
}

QHeaderView::section:vertical:checked {
    background-color: #1E1B4B;
    color: #A5B4FC;
    font-weight: 700;
}

QTableCornerButton::section {
    background-color: #0E1729;
    border: none;
    border-right: 1px solid #1E293B;
    border-bottom: 2px solid #25334E;
}

/* ComboBox Dropdowns */
QComboBox {
    background-color: #0E1729;
    color: #F8FAFC;
    border: 1.5px solid #223254;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 13px;
    min-height: 22px;
}

QComboBox:hover {
    border-color: #3B82F6;
}

QComboBox:focus {
    border-color: #6366F1;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox::down-arrow {
    image: url(assets/chevron_down.png);
    width: 12px;
    height: 12px;
    margin-right: 8px;
}

QComboBox QAbstractItemView {
    background-color: #0E1729;
    color: #F8FAFC;
    border: 1.5px solid #223254;
    border-radius: 8px;
    selection-background-color: #4F46E5;
    selection-color: #FFFFFF;
    padding: 6px;
}

/* Progress Bars */
QProgressBar {
    background-color: #0A101D;
    border: 1.5px solid #1E2D4A;
    border-radius: 6px;
    text-align: center;
    color: #FFFFFF;
    font-weight: 800;
    font-size: 11px;
    height: 22px;
}

QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4F46E5, stop:1 #06B6D4);
    border-radius: 5px;
}

/* Checkboxes and Radio Buttons */
QCheckBox, QRadioButton {
    color: #F1F5F9;
    spacing: 10px;
    font-size: 13px;
    background: transparent;
}

QCheckBox:hover, QRadioButton:hover {
    color: #FFFFFF;
}

QCheckBox::indicator, QRadioButton::indicator {
    width: 20px;
    height: 20px;
    border: 1.5px solid #374151;
    background-color: #070A12;
    border-radius: 5px;
}

QRadioButton::indicator {
    border-radius: 10px;
}

QCheckBox::indicator:hover, QRadioButton::indicator:hover {
    border-color: #6366F1;
}

QCheckBox::indicator:checked {
    background-color: #4F46E5;
    border: 1.5px solid #818CF8;
    image: url(assets/check_white.png);
}

QRadioButton::indicator:checked {
    background-color: #4F46E5;
    border: 1.5px solid #818CF8;
}

/* Sliders */
QSlider::groove:horizontal {
    height: 6px;
    background: #1F2937;
    border-radius: 3px;
}

QSlider::sub-page:horizontal {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4F46E5, stop:1 #818CF8);
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #6366F1;
    border: 2px solid #818CF8;
    width: 18px;
    height: 18px;
    margin-top: -6px;
    margin-bottom: -6px;
    border-radius: 9px;
}

QSlider::handle:horizontal:hover {
    background: #818CF8;
}

/* List Widgets */
QListWidget {
    background-color: #070A12;
    border: 1px solid #1F2937;
    border-radius: 8px;
    color: #F8FAFC;
    padding: 6px;
}

QListWidget::item {
    padding: 10px 12px;
    border-radius: 6px;
    margin-bottom: 4px;
    border: 1px solid transparent;
}

QListWidget::item:hover {
    background-color: #111827;
    color: #F8FAFC;
}

QListWidget::item:selected {
    background-color: #1E1B4B;
    border-color: #4F46E5;
    color: #FFFFFF;
    font-weight: 600;
}

/* Splitters */
QSplitter::handle {
    background-color: #1F2937;
    width: 2px;
    height: 2px;
}

QSplitter::handle:hover {
    background-color: #6366F1;
}

/* Scroll Areas & Viewports */
QScrollArea {
    background-color: transparent;
    border: none;
}

QScrollArea > QWidget > QWidget {
    background-color: transparent;
}

/* Scrollbars */
QScrollBar:vertical {
    border: none;
    background: #0B0F19;
    width: 8px;
    margin: 0px;
}

QScrollBar::handle:vertical {
    background: #1F2937;
    min-height: 24px;
    border-radius: 4px;
}

QScrollBar::handle:vertical:hover {
    background: #374151;
}

QScrollBar:horizontal {
    border: none;
    background: #0B0F19;
    height: 8px;
    margin: 0px;
}

QScrollBar::handle:horizontal {
    background: #1F2937;
    min-width: 24px;
    border-radius: 4px;
}

QScrollBar::add-line, QScrollBar::sub-line {
    width: 0px;
    height: 0px;
}
"""

LIGHT_THEME_QSS = """
/* Global Window & Typography */
QMainWindow, QDialog {
    background-color: #F8FAFC;
    color: #0F172A;
    font-family: "Segoe UI", "Inter", -apple-system, sans-serif;
    font-size: 13px;
}

QWidget {
    color: #0F172A;
    font-family: "Segoe UI", "Inter", -apple-system, sans-serif;
    font-size: 13px;
    outline: none;
}

/* Sidebar Navigation Frame */
QFrame#sidebarFrame {
    background-color: #FFFFFF;
    border-right: 1px solid #E2E8F0;
}

QPushButton.navBtn {
    background-color: transparent;
    color: #64748B;
    text-align: left;
    padding: 11px 16px;
    border-radius: 8px;
    font-weight: 500;
    font-size: 13px;
    border: 1px solid transparent;
}

QPushButton.navBtn:hover {
    background-color: #F1F5F9;
    color: #0F172A;
}

QPushButton.navBtn:checked {
    background-color: #EEF2FF;
    color: #4F46E5;
    border: 1px solid #C7D2FE;
    font-weight: 600;
}

/* Card Surfaces & Frames */
QFrame.card {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 16px;
}

QFrame.card:hover {
    border-color: #CBD5E1;
}

QFrame.heroCard {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #EEF2FF, stop:1 #E0E7FF);
    border: 1.5px solid #C7D2FE;
    border-radius: 14px;
    padding: 16px;
}

QLabel.heroTitle {
    font-size: 24px;
    font-weight: 800;
    color: #1E1B4B;
    letter-spacing: -0.3px;
}

QLabel.badgePrimary {
    background-color: #EEF2FF;
    color: #4338CA;
    font-weight: 700;
    border: 1.5px solid #A5B4FC;
    border-radius: 8px;
    padding: 6px 14px;
    font-size: 13px;
}

QFrame.statCard {
    background-color: #FFFFFF;
    border: 1.5px solid #E2E8F0;
    border-radius: 12px;
    padding: 14px;
}

QFrame.skillCard {
    background-color: #FFFFFF;
    border: 1.5px solid #E2E8F0;
    border-radius: 12px;
    padding: 16px;
}

QFrame.skillCard:hover {
    border-color: #6366F1;
}

/* Faculty & Analytics Portal Components (Light Theme) */
QFrame.kpiCard {
    background-color: #FFFFFF;
    border: 1.5px solid #E2E8F0;
    border-radius: 8px;
    padding: 12px 16px;
}

QLabel.kpiTitle {
    color: #475569;
    font-size: 11px;
    font-weight: 700;
    border: none;
    background: transparent;
}

QLabel.kpiVal {
    color: #0F172A;
    font-size: 20px;
    font-weight: 800;
    border: none;
    background: transparent;
}

QLabel.kpiSub {
    color: #64748B;
    font-size: 10px;
    border: none;
    background: transparent;
}

QFrame.skillCardBox {
    background-color: #F8FAFC;
    border: 1.5px solid #CBD5E1;
    border-radius: 8px;
}

QLabel.skillCode {
    color: #0F172A;
    font-size: 13px;
    font-weight: 700;
    border: none;
    background: transparent;
    padding: 0px;
}

QLabel.skillScore {
    color: #0284C7;
    font-size: 14px;
    font-weight: 800;
    border: none;
    background: transparent;
    padding: 0px;
}

QLabel.skillMeta {
    color: #475569;
    font-size: 11px;
    border: none;
    background: transparent;
    padding: 0px;
}

QProgressBar.skillProgress {
    background-color: #E2E8F0;
    border-radius: 4px;
    border: 1px solid #CBD5E1;
}

QProgressBar.skillProgress::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4F46E5, stop:1 #0284C7);
    border-radius: 4px;
}

QFrame.qbCard {
    background-color: #F8FAFC;
    border: 1.5px solid #E2E8F0;
    border-radius: 8px;
    padding: 16px;
    margin-bottom: 8px;
}

QLabel.qbTitle {
    color: #4F46E5;
    font-size: 13px;
    font-weight: 700;
    border: none;
    background: transparent;
}

QLabel.qbPrompt {
    color: #0F172A;
    font-size: 12px;
    font-weight: 600;
    border: none;
    background: transparent;
}

QLabel.qbOption {
    color: #475569;
    font-size: 11px;
    margin-left: 12px;
    border: none;
    background: transparent;
}

QLabel.qbOptionCorrect {
    color: #059669;
    font-size: 11px;
    font-weight: 700;
    margin-left: 12px;
    border: none;
    background: transparent;
}

QFrame.rubricBox {
    background-color: #FFFBEB;
    border: 1px solid #FEF3C7;
    border-left: 3px solid #D97706;
    border-radius: 4px;
    padding: 10px;
    margin-top: 6px;
}

QLabel.rubricTitle {
    color: #B45309;
    font-size: 11px;
    font-weight: 700;
    border: none;
    background: transparent;
}

QLabel.rubricBody {
    color: #78350F;
    font-size: 11px;
    border: none;
    background: transparent;
}

QLabel.noticeBadge {
    background-color: #EEF2FF;
    color: #4F46E5;
    font-size: 11px;
    padding: 5px 10px;
    border-radius: 6px;
    font-weight: 600;
    border: 1px solid #C7D2FE;
}

QLabel.versionBadge {
    background-color: #EEF2FF;
    color: #4F46E5;
    font-size: 10px;
    font-weight: 800;
    border-radius: 4px;
    padding: 2px 6px;
    border: 1px solid #C7D2FE;
}

QFrame#profileBox {
    background-color: #F8FAFC;
    border: 1.5px solid #E2E8F0;
    border-radius: 10px;
    padding: 12px;
}

QPushButton#logoutBtn {
    background-color: #FEF2F2;
    color: #DC2626;
    border: 1.5px solid #FCA5A5;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 800;
}

QPushButton#logoutBtn:hover {
    background-color: #DC2626;
    color: #FFFFFF;
    border-color: #B91C1C;
}

QFrame.subCard, QFrame.whyBox, QFrame.banner {
    background-color: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 12px;
}

/* Labels */
QLabel {
    color: #0F172A;
}

QLabel.muted {
    color: #64748B;
    font-size: 12px;
}

QLabel.title {
    font-size: 22px;
    font-weight: 700;
    color: #0F172A;
    letter-spacing: -0.3px;
}

QLabel.subtitle {
    font-size: 14px;
    font-weight: 600;
    color: #1E293B;
}

QLabel.sectionHeader {
    font-size: 15px;
    font-weight: 700;
    color: #0F172A;
}

/* Buttons */
QPushButton {
    background-color: #F1F5F9;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 7px;
    padding: 8px 20px;
    font-weight: 700;
    font-size: 13px;
    min-width: 75px;
    min-height: 26px;
}

QPushButton:hover {
    background-color: #E2E8F0;
    border-color: #94A3B8;
    color: #0F172A;
}

QPushButton:pressed {
    background-color: #CBD5E1;
}

QPushButton:focus {
    border-color: #4F46E5;
}

/* QMessageBox & Dialog Specific Styling (Light Theme) */
QMessageBox {
    background-color: #FFFFFF;
    color: #0F172A;
}

QMessageBox QLabel {
    color: #0F172A;
    font-size: 13px;
    background-color: transparent;
}

QMessageBox QPushButton {
    background-color: #F8FAFC;
    color: #0F172A;
    border: 1.5px solid #CBD5E1;
    border-radius: 6px;
    padding: 6px 22px;
    font-weight: 700;
    font-size: 13px;
    min-width: 80px;
    min-height: 28px;
}

QMessageBox QPushButton:hover {
    background-color: #4F46E5;
    border-color: #4338CA;
    color: #FFFFFF;
}

QMessageBox QPushButton:pressed {
    background-color: #3730A3;
}

QPushButton.primaryBtn {
    background-color: #4F46E5;
    color: #FFFFFF;
    font-weight: 600;
    font-size: 13px;
    padding: 9px 20px;
    border-radius: 8px;
    border: 1px solid #4338CA;
}

QPushButton.primaryBtn:hover {
    background-color: #4338CA;
}

QPushButton.primaryBtn:pressed {
    background-color: #3730A3;
}

QPushButton.primaryBtn:disabled {
    background-color: #E2E8F0;
    color: #94A3B8;
    border-color: #CBD5E1;
}

QPushButton.secondaryBtn {
    background-color: #FFFFFF;
    color: #0F172A;
    font-weight: 500;
    font-size: 13px;
    padding: 8px 16px;
    border-radius: 8px;
    border: 1px solid #CBD5E1;
}

QPushButton.secondaryBtn:hover {
    background-color: #F1F5F9;
    border-color: #94A3B8;
}

QPushButton.secondaryBtn:pressed {
    background-color: #E2E8F0;
}

QPushButton.successBtn {
    background-color: #059669;
    color: #FFFFFF;
    font-weight: 600;
    font-size: 13px;
    padding: 10px 20px;
    border-radius: 8px;
    border: 1px solid #047857;
}

QPushButton.successBtn:hover {
    background-color: #047857;
}

QPushButton.dangerBtn {
    background-color: #DC2626;
    color: #FFFFFF;
    font-weight: 600;
    font-size: 12px;
    padding: 7px 14px;
    border-radius: 6px;
    border: 1px solid #B91C1C;
}

QPushButton.dangerBtn:hover {
    background-color: #B91C1C;
}

/* Line Edits & Text Inputs */
QLineEdit, QTextEdit, QPlainTextEdit {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 9px 12px;
    font-size: 13px;
    selection-background-color: #4F46E5;
    selection-color: #FFFFFF;
}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
    border: 1px solid #4F46E5;
    background-color: #FFFFFF;
}

QLineEdit:disabled, QTextEdit:disabled {
    background-color: #F1F5F9;
    color: #94A3B8;
}

/* Context Menus & Dropdown Popups (Light Theme) */
QMenu {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1.5px solid #CBD5E1;
    border-radius: 8px;
    padding: 6px 4px;
}

QMenu::item {
    background-color: transparent;
    color: #0F172A;
    padding: 7px 28px 7px 22px;
    border-radius: 5px;
    font-size: 13px;
    font-weight: 500;
}

QMenu::item:selected {
    background-color: #EEF2FF;
    color: #4F46E5;
    font-weight: 700;
}

QMenu::item:disabled {
    color: #94A3B8;
    background-color: transparent;
}

QMenu::separator {
    height: 1px;
    background-color: #E2E8F0;
    margin: 4px 6px;
}

QMenu::icon {
    padding-left: 6px;
}

QMenuBar {
    background-color: #FFFFFF;
    color: #0F172A;
}

QMenuBar::item:selected {
    background-color: #F1F5F9;
    color: #0F172A;
}

/* Code Editor Specific */
QPlainTextEdit.codeEditor {
    font-family: "Cascadia Code", "Consolas", "Courier New", monospace;
    font-size: 13px;
    background-color: #F8FAFC;
    color: #0369A1;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    line-height: 1.4;
    padding: 10px;
}

QPlainTextEdit.codeEditor:focus {
    border: 1px solid #4F46E5;
}

/* Tabs & Tab Bars */
QTabWidget::pane {
    border: 1px solid #E2E8F0;
    background-color: #FFFFFF;
    border-radius: 8px;
    padding: 12px;
}

QTabBar::tab {
    background-color: #F1F5F9;
    color: #64748B;
    border: 1px solid #E2E8F0;
    border-bottom: none;
    padding: 9px 20px;
    margin-right: 4px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    font-weight: 600;
    font-size: 13px;
}

QTabBar::tab:selected {
    background-color: #FFFFFF;
    color: #4F46E5;
    border-color: #CBD5E1;
    border-bottom: 2px solid #4F46E5;
}

QTabWidget#facultyTabs QTabBar::tab,
QTabWidget#adminTabs QTabBar::tab {
    padding: 8px 14px;
    font-size: 12px;
}

QTabBar::tab:hover:!selected {
    background-color: #E2E8F0;
    color: #0F172A;
}

/* Tables & Table Views */
QTableView, QTableWidget {
    background-color: #FFFFFF;
    alternate-background-color: #F8FAFC;
    color: #0F172A;
    gridline-color: #E2E8F0;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    selection-background-color: #EEF2FF;
    selection-color: #312E81;
}

QTableView::item {
    padding: 6px;
    color: #0F172A;
}

QTableView::item:alternate {
    background-color: #F8FAFC;
    color: #0F172A;
}

QTableView::item:selected {
    background-color: #EEF2FF;
    color: #312E81;
}

QHeaderView {
    background-color: #F1F5F9;
    border: none;
}

QHeaderView::section {
    background-color: #F1F5F9;
    color: #475569;
    border: none;
}

QHeaderView::section:horizontal {
    background-color: #F1F5F9;
    color: #334155;
    padding: 8px 10px;
    font-weight: 600;
    font-size: 12px;
    border-right: 1px solid #CBD5E1;
    border-bottom: 2px solid #CBD5E1;
}

QHeaderView::section:vertical {
    background-color: #F8FAFC;
    color: #64748B;
    padding: 0px 8px;
    font-weight: 600;
    font-size: 11px;
    border-right: 1px solid #E2E8F0;
    border-bottom: 1px solid #E2E8F0;
}

QHeaderView::section:vertical:checked {
    background-color: #EEF2FF;
    color: #4F46E5;
    font-weight: 700;
}

QTableCornerButton::section {
    background-color: #F1F5F9;
    border: none;
    border-right: 1px solid #CBD5E1;
    border-bottom: 2px solid #CBD5E1;
}

/* ComboBox Dropdowns */
QComboBox {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 7px 12px;
    font-size: 13px;
    min-height: 20px;
}

QComboBox:hover {
    border-color: #94A3B8;
}

QComboBox:focus {
    border-color: #4F46E5;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox::down-arrow {
    image: url(assets/chevron_down_dark.png);
    width: 12px;
    height: 12px;
    margin-right: 8px;
}

QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    selection-background-color: #4F46E5;
    selection-color: #FFFFFF;
    padding: 4px;
}

/* Progress Bars */
QProgressBar {
    background-color: #E2E8F0;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    text-align: center;
    color: #0F172A;
    font-weight: 600;
    font-size: 11px;
    height: 18px;
}

QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4F46E5, stop:1 #6366F1);
    border-radius: 5px;
}

/* Checkboxes and Radio Buttons */
QCheckBox, QRadioButton {
    color: #0F172A;
    spacing: 10px;
    font-size: 13px;
    background: transparent;
}

QCheckBox:hover, QRadioButton:hover {
    color: #4F46E5;
}

QCheckBox::indicator, QRadioButton::indicator {
    width: 20px;
    height: 20px;
    border: 1.5px solid #94A3B8;
    background-color: #FFFFFF;
    border-radius: 5px;
}

QRadioButton::indicator {
    border-radius: 10px;
}

QCheckBox::indicator:hover, QRadioButton::indicator:hover {
    border-color: #4F46E5;
}

QCheckBox::indicator:checked {
    background-color: #4F46E5;
    border: 1.5px solid #4338CA;
    image: url(assets/check_white.png);
}

QRadioButton::indicator:checked {
    background-color: #4F46E5;
    border: 1.5px solid #4338CA;
}

/* Sliders */
QSlider::groove:horizontal {
    height: 6px;
    background: #E2E8F0;
    border-radius: 3px;
}

QSlider::sub-page:horizontal {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4F46E5, stop:1 #6366F1);
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #FFFFFF;
    border: 2px solid #4F46E5;
    width: 18px;
    height: 18px;
    margin-top: -6px;
    margin-bottom: -6px;
    border-radius: 9px;
}

QSlider::handle:horizontal:hover {
    background: #C7D2FE;
}

/* List Widgets */
QListWidget {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    color: #0F172A;
    padding: 6px;
}

QListWidget::item {
    padding: 10px 12px;
    border-radius: 6px;
    margin-bottom: 4px;
    border: 1px solid transparent;
}

QListWidget::item:hover {
    background-color: #F1F5F9;
    color: #0F172A;
}

QListWidget::item:selected {
    background-color: #EEF2FF;
    border-color: #C7D2FE;
    color: #4F46E5;
    font-weight: 600;
}

/* Splitters */
QSplitter::handle {
    background-color: #E2E8F0;
    width: 2px;
    height: 2px;
}

QSplitter::handle:hover {
    background-color: #4F46E5;
}

/* Scroll Areas & Viewports */
QScrollArea {
    background-color: transparent;
    border: none;
}

QScrollArea > QWidget > QWidget {
    background-color: transparent;
}

/* Scrollbars */
QScrollBar:vertical {
    border: none;
    background: #F8FAFC;
    width: 8px;
    margin: 0px;
}

QScrollBar::handle:vertical {
    background: #CBD5E1;
    min-height: 24px;
    border-radius: 4px;
}

QScrollBar::handle:vertical:hover {
    background: #94A3B8;
}

QScrollBar:horizontal {
    border: none;
    background: #F8FAFC;
    height: 8px;
    margin: 0px;
}

QScrollBar::handle:horizontal {
    background: #CBD5E1;
    min-width: 24px;
    border-radius: 4px;
}

QScrollBar::add-line, QScrollBar::sub-line {
    width: 0px;
    height: 0px;
}
"""


CURRENT_THEME = "dark"


def set_current_theme(theme_name: str):
    """Set the active application theme name."""
    global CURRENT_THEME
    CURRENT_THEME = theme_name.lower()


def get_current_theme() -> str:
    """Return the active theme name ('dark' or 'light')."""
    return CURRENT_THEME


def is_dark_theme() -> bool:
    """Return True if active theme is dark, False otherwise."""
    return CURRENT_THEME == "dark"


def get_stylesheet(theme_name: str = "dark") -> str:
    """Return application stylesheet for the given theme."""
    set_current_theme(theme_name)
    if theme_name.lower() == "light":
        return LIGHT_THEME_QSS
    return DARK_THEME_QSS
