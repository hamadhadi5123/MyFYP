"""
Main Application Window for DataMind.
Manages page routing, theme loading, and sidebar navigation.
"""

from pathlib import Path
from PySide6.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QStackedWidget, QApplication
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QFont

from ui.components.sidebar import Sidebar
from ui.pages.dashboard_page import DashboardPage
from ui.pages.dataset_page import DatasetPage
from ui.pages.analysis_page import AnalysisPage
from ui.pages.visualization_page import VisualizationPage
from ui.pages.ai_tutor_page import AiTutorPage
from ui.pages.learning_page import LearningPage
from ui.pages.settings_page import SettingsPage
from core.session import get_session
import config


class MainWindow(QMainWindow):
    def __init__(self, on_logout_callback=None):
        super().__init__()
        self._on_logout_callback = on_logout_callback
        self._current_theme = config.DEFAULT_THEME
        self._setup_window()
        self._build_ui()
        self._load_theme(self._current_theme)

    def _setup_window(self):
        self.setWindowTitle(config.APP_TITLE)
        self.setMinimumSize(QSize(1100, 700))
        self.resize(1280, 800)
        self.setFont(QFont('Segoe UI', 10))

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Sidebar
        self._sidebar = Sidebar()
        self._sidebar.page_changed.connect(self._navigate_to)
        layout.addWidget(self._sidebar)

        # Stacked pages
        self._stack = QStackedWidget()
        layout.addWidget(self._stack)

        # Instantiate all pages
        self._dashboard = DashboardPage()
        self._dashboard.navigate_to.connect(self._navigate_to)

        self._datasets = DatasetPage()
        self._analysis = AnalysisPage()
        self._visualization = VisualizationPage()
        self._ai_tutor = AiTutorPage()
        self._learning = LearningPage()
        self._settings = SettingsPage()
        self._settings.theme_changed.connect(self._on_theme_changed)
        self._settings.logout_requested.connect(self._on_logout)

        # Register pages with stack
        self._pages = {
            'dashboard': self._dashboard,
            'datasets': self._datasets,
            'analysis': self._analysis,
            'visualization': self._visualization,
            'ai_tutor': self._ai_tutor,
            'learning': self._learning,
            'settings': self._settings,
        }
        for page in self._pages.values():
            self._stack.addWidget(page)

    def show_dashboard(self):
        """Called after successful login to initialize the main application."""
        session = get_session()
        if not session.is_authenticated:
            return

        # Load user theme preference from DB
        from database.connection import get_db_connection
        from database.settings_repository import SettingsRepository
        conn = get_db_connection()
        try:
            repo = SettingsRepository(conn)
            settings = repo.get_by_user_id(session.user_id)
            if settings:
                theme = settings.get('theme', config.DEFAULT_THEME)
                self._current_theme = theme
                self._load_theme(theme)
        finally:
            conn.close()

        # Update sidebar with user info
        self._sidebar.set_user(session.full_name, session.email)

        # Navigate to dashboard
        self._navigate_to('dashboard')
        self.show()

    def _navigate_to(self, page_key: str):
        """Switch to a given page and refresh it."""
        page = self._pages.get(page_key)
        if page is None:
            return
        self._stack.setCurrentWidget(page)
        self._sidebar.set_active(page_key)
        if hasattr(page, 'refresh'):
            page.refresh()

    def _load_theme(self, theme: str):
        """Load a QSS theme file and apply it to the application."""
        theme_file = config.THEMES_DIR / f'{theme}.qss'
        if not theme_file.exists():
            # Fallback: try dark theme
            theme_file = config.THEMES_DIR / 'dark.qss'
        if theme_file.exists():
            qss = theme_file.read_text(encoding='utf-8')
            QApplication.instance().setStyleSheet(qss)
        self._current_theme = theme

    def _on_theme_changed(self, theme: str):
        """Slot for theme_changed signal from SettingsPage."""
        self._load_theme(theme)

    def _on_logout(self):
        """Handle logout: hide this window and call the callback."""
        self.hide()
        if self._on_logout_callback:
            self._on_logout_callback()
