"""
Master MainWindow for DataMind Desktop Application.
Features:
- Native navigation sidebar with solid vector SVG icons & app branding
- QStackedWidget hosting all 9 core desktop screens
- Light-first Dynamic Light / Dark theme hot-reloading across all screens
- Real-time user profile state & strict role-based portal separation
"""

import sys
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QLabel, QPushButton, QStackedWidget, QFrame,
    QApplication, QButtonGroup
)
from PySide6.QtCore import Qt, QSize
import config
from services.app_service import AppService
from ui.theme import get_stylesheet, get_palette
from ui.icons import get_app_icon, get_icon, get_nav_icon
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


def apply_windows_dark_titlebar(window, dark: bool = False):
    """Apply native immersive light/dark title bar on Windows 10/11."""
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

    NAV_ITEMS = [
        ("dashboard", "dashboard", "Dashboard"),
        ("copilot", "copilot", "Co-Pilot Workspace"),
        ("deck", "deck", "Explanation Deck"),
        ("datasets", "datasets", "Datasets Manager"),
        ("assessments", "assessments", "Assessments"),
        ("progress", "progress", "Learning Curves"),
        ("instructor", "instructor", "Faculty Portal"),
        ("admin", "admin", "Admin Portal"),
        ("settings", "settings", "Settings"),
    ]

    def __init__(self, service: AppService):
        super().__init__()
        self.service = service
        self.current_theme = config.DEFAULT_THEME
        self._active_role = "student"
        self.setWindowTitle("DataMind — Capability-Preserving AI Data Science Co-Pilot")
        app_icon = get_app_icon()
        if not app_icon.isNull():
            self.setWindowIcon(app_icon)
        self.setMinimumSize(1200, 780)
        self.init_ui()
        self._apply_theme_styles()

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
        self.sidebar.setFixedWidth(258)
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(14, 18, 14, 18)
        sidebar_layout.setSpacing(6)

        # Brand Header with App Icon
        brand_row = QHBoxLayout()
        brand_row.setSpacing(8)

        self.brand_icon_lbl = QLabel()
        self.brand_icon_lbl.setFixedSize(28, 28)
        app_icon = get_app_icon()
        if not app_icon.isNull():
            self.brand_icon_lbl.setPixmap(app_icon.pixmap(28, 28))
        self.brand_icon_lbl.setStyleSheet("border: none; background: transparent;")

        self.brand_title = QLabel("DATAMIND")
        v_badge = QLabel(" v2.0 ")
        v_badge.setProperty("class", "versionBadge")
        brand_row.addWidget(self.brand_icon_lbl)
        brand_row.addWidget(self.brand_title)
        brand_row.addWidget(v_badge)
        brand_row.addStretch()
        sidebar_layout.addLayout(brand_row)

        brand_subtitle = QLabel("AI Capability Preserver")
        brand_subtitle.setProperty("class", "muted")
        sidebar_layout.addWidget(brand_subtitle)
        sidebar_layout.addSpacing(14)

        # Navigation Buttons Group (Solid Vector Icons)
        self.nav_group = QButtonGroup(self)
        self.nav_buttons: dict[str, QPushButton] = {}
        self._nav_icon_map: dict[str, str] = {}

        for screen_key, icon_name, label in self.NAV_ITEMS:
            btn = QPushButton(label)
            btn.setProperty("class", "navBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setIconSize(QSize(17, 17))
            self.nav_group.addButton(btn)
            btn.clicked.connect(lambda _, k=screen_key: self.navigate_to(k))
            sidebar_layout.addWidget(btn)
            self.nav_buttons[screen_key] = btn
            self._nav_icon_map[screen_key] = icon_name

        # Admin and Instructor buttons are role-restricted and hidden by default
        for restricted in ("admin", "instructor"):
            if restricted in self.nav_buttons:
                self.nav_buttons[restricted].hide()

        sidebar_layout.addStretch()

        # Bottom Profile Bar
        self.profile_card = QFrame()
        self.profile_card.setObjectName("profileBox")
        p_layout = QVBoxLayout(self.profile_card)
        p_layout.setSpacing(6)
        p_layout.setContentsMargins(12, 12, 12, 12)

        self.user_lbl = QLabel("Learner")
        self.user_lbl.setWordWrap(True)
        self.user_lbl.setStyleSheet("font-weight: 800; font-size: 13px; border: none; background: transparent;")
        self.role_lbl = QLabel("Student | Treatment")

        self.logout_btn = QPushButton("Sign Out")
        self.logout_btn.setObjectName("logoutBtn")
        self.logout_btn.setIconSize(QSize(15, 15))
        self.logout_btn.setCursor(Qt.PointingHandCursor)
        self.logout_btn.setFixedHeight(34)
        self.logout_btn.clicked.connect(self.handle_logout)

        p_layout.addWidget(self.user_lbl)
        p_layout.addWidget(self.role_lbl)
        p_layout.addSpacing(4)
        p_layout.addWidget(self.logout_btn)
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
        self.screen_datasets.openCopilotRequested.connect(lambda: self.navigate_to("copilot"))
        self.screen_settings.themeChanged.connect(self.on_theme_changed)
        self.screen_settings.profileNameUpdated.connect(self.on_profile_updated)

        # Initial view
        self.sidebar.hide()
        self.stack.setCurrentIndex(0)

    def _apply_theme_styles(self):
        """Synchronize sidebar solid icons and role badge colors with active palette."""
        pal = get_palette(self.current_theme)
        self.brand_title.setStyleSheet(
            f"font-size: 16px; font-weight: 900; color: {pal['primary']}; letter-spacing: 0.4px; border: none; background: transparent;"
        )
        for key, btn in self.nav_buttons.items():
            icon_name = self._nav_icon_map.get(key, "dashboard")
            btn.setIcon(get_nav_icon(icon_name, self.current_theme, 17))
        self.logout_btn.setIcon(get_icon("logout", pal["danger_text"], 15))
        self._refresh_role_badge_style()

    def _refresh_role_badge_style(self):
        pal = get_palette(self.current_theme)
        if self._active_role == "admin":
            color = pal["warning_text"]
            weight = "700"
        elif self._active_role == "instructor":
            color = pal["accent_text"]
            weight = "700"
        else:
            color = pal["muted"]
            weight = "600"
        self.role_lbl.setStyleSheet(
            f"color: {color}; font-weight: {weight}; font-size: 11px; border: none; background: transparent;"
        )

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

        self._active_role = role
        self.current_user = dict(user_dict)
        self.current_user["role"] = role
        if hasattr(self.screen_settings, "set_role_context"):
            self.screen_settings.set_role_context(role)

        arm = user_dict.get("study_arm", "treatment").title()
        self.user_lbl.setText(name)

        if role == "admin":
            self.role_lbl.setText("Admin | System Superuser")
            visible_keys = {"admin", "settings"}
            start_screen = "admin"
        elif role == "instructor":
            self.role_lbl.setText("Instructor | Faculty")
            visible_keys = {"instructor", "copilot", "deck", "datasets", "settings"}
            start_screen = "instructor"
        else:
            self.role_lbl.setText(f"Student | {arm}")
            visible_keys = {"dashboard", "copilot", "deck", "datasets", "assessments", "progress", "settings"}
            start_screen = "dashboard"

        for k, btn in self.nav_buttons.items():
            btn.setVisible(k in visible_keys)

        self._refresh_role_badge_style()
        self.screen_copilot.reset_session_view()
        self.screen_datasets.reset_session_view()
        self.navigate_to(start_screen)

    def on_profile_updated(self, new_name: str):
        self.user_lbl.setText(new_name)
        if hasattr(self.screen_dashboard, "welcome_lbl"):
            self.screen_dashboard.welcome_lbl.setText(f"Welcome back, {new_name}")

    def handle_logout(self):
        self.service.logout()
        self.current_user = None
        self._active_role = "student"
        if hasattr(self.screen_settings, "set_role_context"):
            self.screen_settings.set_role_context(None)
        self.user_lbl.setText("Learner")
        self.role_lbl.setText("Student | Treatment")
        self._refresh_role_badge_style()
        for btn in self.nav_buttons.values():
            btn.hide()
        self.screen_copilot.reset_session_view()
        self.screen_datasets.reset_session_view()
        self.screen_login.reset_form()
        self.sidebar.hide()
        self.stack.setCurrentIndex(0)

    def navigate_to(self, screen_key: str):
        sub_arg = None
        if ":" in screen_key:
            screen_key, sub_arg = screen_key.split(":", 1)

        # Strict RBAC Navigation Guard per Role Portal
        curr_user = getattr(self, "current_user", None) or self.service.get_current_user() or {}
        curr_email = (curr_user.get("email", "") or "").strip().lower()
        curr_role = str(curr_user.get("role", "student") or "student").lower()
        if curr_email == "muhammadhamadasghar@gmail.com":
            curr_role = "admin"

        if curr_role == "admin":
            if screen_key not in ("admin", "settings"):
                screen_key = "admin"
        elif curr_role == "instructor":
            if screen_key not in ("instructor", "copilot", "deck", "datasets", "settings"):
                screen_key = "instructor"
        else:
            if screen_key in ("admin", "instructor"):
                screen_key = "dashboard"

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
        self.current_theme = "dark" if (theme_name or "").strip().lower() == "dark" else "light"
        app = QApplication.instance()
        if app:
            app.setStyleSheet(get_stylesheet(self.current_theme))
        apply_windows_dark_titlebar(self, dark=(self.current_theme == "dark"))
        self._apply_theme_styles()

        for i in range(self.stack.count()):
            scr = self.stack.widget(i)
            if hasattr(scr, "apply_theme"):
                scr.apply_theme()
