"""
Master MainWindow for Outgrow Desktop Application (Phase 6).
Features:
- Native collapsible navigation sidebar with responsive styling
- QStackedWidget hosting all 9 core desktop screens
- Dynamic Dark / Light theme hot-reloading
- Real-time user profile state & logout handling
"""

import sys
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QLabel, QPushButton, QStackedWidget, QFrame,
    QApplication, QButtonGroup
)
from PySide6.QtCore import Qt, QSize
from services.app_service import AppService
from ui.theme import get_stylesheet
from ui.desktop.screens.login_screen import LoginScreen
from ui.desktop.screens.dashboard_screen import DashboardScreen
from ui.desktop.screens.copilot_screen import CopilotScreen
from ui.desktop.screens.explanation_deck_screen import ExplanationDeckScreen
from ui.desktop.screens.datasets_screen import DatasetsScreen
from ui.desktop.screens.assessments_screen import AssessmentsScreen
from ui.desktop.screens.progress_screen import ProgressScreen
from ui.desktop.screens.admin_study_screen import AdminStudyScreen
from ui.desktop.screens.instructor_screen import InstructorScreen
from ui.desktop.screens.settings_screen import SettingsScreen


def apply_windows_dark_titlebar(window, dark: bool = True):
    """Apply native immersive dark title bar on Windows 10/11."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        hwnd = int(window.winId())
        dwm = ctypes.windll.dwmapi
        # 20 = DWMWA_USE_IMMERSIVE_DARK_MODE (Windows 10 19041+ and Windows 11)
        val = ctypes.c_int(1 if dark else 0)
        res = dwm.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(val), ctypes.sizeof(val))
        if res != 0:
            # 19 = Older Windows 10 fallback
            dwm.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(val), ctypes.sizeof(val))
    except Exception:
        pass


class MainWindow(QMainWindow):
    """Primary Desktop Application Window."""

    def __init__(self, service: AppService):
        super().__init__()
        self.service = service
        self.current_theme = "dark"
        self.setWindowTitle("DataMind — Capability-Preserving AI Data Science Co-Pilot")
        self.setMinimumSize(1200, 780)
        self.init_ui()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        root_layout = QHBoxLayout(central_widget)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # -------------------------------------------------------------
        # Sidebar Navigation
        # -------------------------------------------------------------
        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebarFrame")
        self.sidebar.setFixedWidth(250)
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(14, 20, 14, 20)
        sidebar_layout.setSpacing(8)

        # Brand Header
        brand_row = QHBoxLayout()
        brand_title = QLabel("DATAMIND")
        brand_title.setStyleSheet("font-size: 18px; font-weight: 800; color: #6366F1; letter-spacing: 1px;")
        v_badge = QLabel(" v1.0 ")
        v_badge.setStyleSheet("background-color: #334155; color: #94A3B8; font-size: 10px; font-weight: 700; border-radius: 4px; padding: 2px 4px;")
        brand_row.addWidget(brand_title)
        brand_row.addWidget(v_badge)
        brand_row.addStretch()
        sidebar_layout.addLayout(brand_row)

        brand_subtitle = QLabel("AI Capability Preserver")
        brand_subtitle.setProperty("class", "muted")
        sidebar_layout.addWidget(brand_subtitle)
        sidebar_layout.addSpacing(16)

        # Navigation Buttons Group
        self.nav_group = QButtonGroup(self)
        self.nav_buttons = {}

        nav_items = [
            ("dashboard", "📊  Dashboard"),
            ("copilot", "🚀  Co-Pilot Workspace"),
            ("deck", "💡  Explanation Deck"),
            ("datasets", "📁  Datasets Manager"),
            ("assessments", "📝  Assessments"),
            ("progress", "📈  Learning Curves"),
            ("instructor", "👨‍🏫  Faculty Portal"),
            ("admin", "🔬  Research & Study"),
            ("settings", "⚙️  Settings"),
        ]

        for screen_key, label in nav_items:
            btn = QPushButton(label)
            btn.setProperty("class", "navBtn")
            btn.setCheckable(True)
            self.nav_group.addButton(btn)
            btn.clicked.connect(lambda _, k=screen_key: self.navigate_to(k))
            sidebar_layout.addWidget(btn)
            self.nav_buttons[screen_key] = btn

        # Admin and Instructor buttons are role-restricted and hidden by default
        if "admin" in self.nav_buttons:
            self.nav_buttons["admin"].hide()
        if "instructor" in self.nav_buttons:
            self.nav_buttons["instructor"].hide()

        sidebar_layout.addStretch()

        # Bottom Profile Bar
        self.profile_card = QFrame()
        self.profile_card.setObjectName("profileBox")
        p_layout = QVBoxLayout(self.profile_card)
        p_layout.setSpacing(6)
        p_layout.setContentsMargins(12, 12, 12, 12)

        self.user_lbl = QLabel("Learner")
        self.user_lbl.setWordWrap(True)
        self.user_lbl.setStyleSheet("font-weight: 800; font-size: 13px;")
        self.role_lbl = QLabel("Student | Treatment")
        self.role_lbl.setProperty("class", "muted")

        logout_btn = QPushButton("🚪  Sign Out")
        logout_btn.setObjectName("logoutBtn")
        logout_btn.setCursor(Qt.PointingHandCursor)
        logout_btn.setFixedHeight(34)
        logout_btn.clicked.connect(self.handle_logout)

        p_layout.addWidget(self.user_lbl)
        p_layout.addWidget(self.role_lbl)
        p_layout.addSpacing(4)
        p_layout.addWidget(logout_btn)
        sidebar_layout.addWidget(self.profile_card)

        root_layout.addWidget(self.sidebar)

        # -------------------------------------------------------------
        # Main Screen Stack
        # -------------------------------------------------------------
        self.stack = QStackedWidget()

        self.screen_login = LoginScreen(self.service)
        self.screen_dashboard = DashboardScreen(self.service)
        self.screen_copilot = CopilotScreen(self.service)
        self.screen_deck = ExplanationDeckScreen(self.service)
        self.screen_datasets = DatasetsScreen(self.service)
        self.screen_assessments = AssessmentsScreen(self.service)
        self.screen_progress = ProgressScreen(self.service)
        self.screen_admin = AdminStudyScreen(self.service)
        self.screen_instructor = InstructorScreen(self.service)
        self.screen_settings = SettingsScreen(self.service)

        self.stack.addWidget(self.screen_login)        # Index 0
        self.stack.addWidget(self.screen_dashboard)    # Index 1
        self.stack.addWidget(self.screen_copilot)      # Index 2
        self.stack.addWidget(self.screen_deck)         # Index 3
        self.stack.addWidget(self.screen_datasets)     # Index 4
        self.stack.addWidget(self.screen_assessments)  # Index 5
        self.stack.addWidget(self.screen_progress)     # Index 6
        self.stack.addWidget(self.screen_admin)        # Index 7
        self.stack.addWidget(self.screen_instructor)   # Index 8
        self.stack.addWidget(self.screen_settings)     # Index 9

        root_layout.addWidget(self.stack, stretch=1)

        # Wire inter-screen signals
        self.screen_login.loginSuccessful.connect(self.on_login_successful)
        self.screen_dashboard.navigateRequested.connect(self.navigate_to)
        self.screen_deck.launchProbeRequested.connect(self.on_deck_launch_probe)
        self.screen_settings.themeChanged.connect(self.on_theme_changed)
        self.screen_settings.profileNameUpdated.connect(self.on_profile_updated)

        # Initial view
        self.sidebar.hide()
        self.stack.setCurrentIndex(0)

    def on_login_successful(self, user_dict: dict):
        self.sidebar.show()
        name = user_dict.get("full_name", "Learner")
        email = (user_dict.get("email", "") or "").strip().lower()

        # Enforce single superadmin
        if email == "muhammadhamadasghar@gmail.com":
            role = "admin"
        else:
            role = str(user_dict.get("role", "student")).lower()
            if role == "admin":
                role = "student"

        self.current_user = dict(user_dict)
        self.current_user["role"] = role

        arm = user_dict.get("study_arm", "treatment").title()
        self.user_lbl.setText(name)

        # -------------------------------------------------------------
        # Dynamic Role-Based Navigation & Screen Layout
        # Strictly enforces the Summary Table matrix:
        # - Student:    Personal Dashboard, Copilot (Dial Active), Deck, Datasets, Assessments, Personal Curves, Settings
        # - Instructor: Faculty Portal (Cohort & Question Bank), Datasets Preview, Deck Preview, Copilot Preview, Settings
        # - Admin:      Research & Study Panel, Faculty Portal (Cohort & Question Bank), Datasets Manager, Settings
        # -------------------------------------------------------------
        if role == "admin":
            self.role_lbl.setText("Admin | System Superuser")
            self.role_lbl.setStyleSheet("color: #F59E0B; font-weight: 700; font-size: 11px;")
            admin_keys = {"admin", "instructor", "datasets", "settings"}
            for k, btn in self.nav_buttons.items():
                if k in admin_keys:
                    btn.show()
                else:
                    btn.hide()
            self.navigate_to("admin")

        elif role == "instructor":
            self.role_lbl.setText("Instructor | Faculty")
            self.role_lbl.setStyleSheet("color: #38BDF8; font-weight: 700; font-size: 11px;")
            # Instructor sees: Faculty Portal, Datasets Preview, Copilot Preview, Explanation Deck, Settings
            instructor_keys = {"instructor", "datasets", "copilot", "deck", "settings"}
            for k, btn in self.nav_buttons.items():
                if k in instructor_keys:
                    btn.show()
                else:
                    btn.hide()
            self.navigate_to("instructor")

        else:
            self.role_lbl.setText(f"Student | {arm}")
            self.role_lbl.setStyleSheet("color: #94A3B8; font-size: 11px;")
            # Student sees: Dashboard, Copilot Workspace, Explanation Deck, Datasets, Assessments, Learning Curves, Settings
            student_keys = {"dashboard", "copilot", "deck", "datasets", "assessments", "progress", "settings"}
            for k, btn in self.nav_buttons.items():
                if k in student_keys:
                    btn.show()
                else:
                    btn.hide()
            self.navigate_to("dashboard")

    def on_profile_updated(self, new_name: str):
        self.user_lbl.setText(new_name)
        if hasattr(self.screen_dashboard, "welcome_lbl"):
            self.screen_dashboard.welcome_lbl.setText(f"Welcome back, {new_name}")

    def handle_logout(self):
        self.service.logout()
        self.current_user = None
        self.user_lbl.setText("Learner")
        self.role_lbl.setText("Student | Treatment")
        self.role_lbl.setStyleSheet("color: #94A3B8; font-size: 11px;")
        for btn in self.nav_buttons.values():
            btn.hide()
        self.screen_login.reset_form()
        self.sidebar.hide()
        self.stack.setCurrentIndex(0)

    def navigate_to(self, screen_key: str):
        sub_arg = None
        if ":" in screen_key:
            screen_key, sub_arg = screen_key.split(":", 1)

        # RBAC Navigation Guard
        curr_user = getattr(self, "current_user", None) or self.service.get_current_user() or {}
        curr_email = (curr_user.get("email", "") or "").strip().lower()
        curr_role = str(curr_user.get("role", "student") or "student").lower()
        if curr_email == "muhammadhamadasghar@gmail.com":
            curr_role = "admin"
        is_admin = (curr_role == "admin")
        is_instructor = (is_admin or curr_role == "instructor")

        # 1. Admin screen is strictly for Admin
        if screen_key == "admin" and not is_admin:
            screen_key = "instructor" if is_instructor else "dashboard"

        # 2. Instructor screen is for Admin and Instructor
        elif screen_key == "instructor" and not is_instructor:
            screen_key = "dashboard"

        # 3. Personal learner screens (Dashboard, Assessments, Progress) are for Students
        elif screen_key in ("dashboard", "assessments", "progress"):
            if is_admin:
                screen_key = "admin"
            elif curr_role == "instructor":
                screen_key = "instructor"

        # 4. Copilot is for Student and Instructor (Admin focuses on Research & Faculty Portals)
        elif screen_key == "copilot" and is_admin:
            screen_key = "admin"

        mapping = {
            "dashboard": (1, self.screen_dashboard),
            "copilot": (2, self.screen_copilot),
            "deck": (3, self.screen_deck),
            "datasets": (4, self.screen_datasets),
            "assessments": (5, self.screen_assessments),
            "progress": (6, self.screen_progress),
            "admin": (7, self.screen_admin),
            "instructor": (8, self.screen_instructor),
            "settings": (9, self.screen_settings),
        }
        if screen_key in mapping:
            idx, screen = mapping[screen_key]
            self.stack.setCurrentIndex(idx)
            if screen_key == "copilot" and sub_arg:
                self.screen_copilot.set_active_skill(sub_arg)
            elif hasattr(screen, "refresh_screen"):
                screen.refresh_screen()
            elif hasattr(screen, "refresh_data"):
                screen.refresh_data()

            if screen_key in self.nav_buttons:
                self.nav_buttons[screen_key].setChecked(True)

    def on_deck_launch_probe(self, skill_code: str, modality: str):
        self.screen_copilot.active_modality = modality
        self.screen_copilot.set_active_skill(skill_code)
        self.navigate_to("copilot")

    def showEvent(self, event):
        super().showEvent(event)
        apply_windows_dark_titlebar(self, dark=(self.current_theme == "dark"))

    def on_theme_changed(self, theme_name: str):
        self.current_theme = theme_name
        app = QApplication.instance()
        if app:
            app.setStyleSheet(get_stylesheet(theme_name))
        apply_windows_dark_titlebar(self, dark=(theme_name == "dark"))
