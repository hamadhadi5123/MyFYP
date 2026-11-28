"""
Dashboard page for DataMind.
Displays welcome message, statistics cards, recent datasets, and quick actions.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QPushButton, QScrollArea, QGridLayout, QSizePolicy
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from core.session import get_session
from database.connection import get_db_connection
from database.dataset_repository import DatasetRepository
from database.settings_repository import SettingsRepository


class StatCard(QFrame):
    def __init__(self, icon: str, title: str, value: str, accent: str = "#2563EB"):
        super().__init__()
        self.setObjectName("card")
        self.setMinimumHeight(110)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)

        row = QHBoxLayout()
        icon_lbl = QLabel(icon)
        icon_lbl.setFont(QFont("Segoe UI", 26))
        icon_lbl.setFixedWidth(44)
        icon_lbl.setStyleSheet(f"background: transparent; color: {accent};")

        info = QVBoxLayout()
        val_lbl = QLabel(value)
        val_lbl.setObjectName("stat_value")
        val_lbl.setStyleSheet(f"color: {accent}; font-size: 26px; font-weight: 700; background: transparent;")

        title_lbl = QLabel(title)
        title_lbl.setObjectName("stat_title")

        info.addWidget(val_lbl)
        info.addWidget(title_lbl)
        row.addWidget(icon_lbl)
        row.addLayout(info)
        row.addStretch()
        layout.addLayout(row)

        self._val_lbl = val_lbl

    def update_value(self, value: str):
        self._val_lbl.setText(value)


class DashboardPage(QWidget):
    navigate_to = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background: transparent;")

        container = QWidget()
        main_layout = QVBoxLayout(container)
        main_layout.setContentsMargins(32, 28, 32, 28)
        main_layout.setSpacing(24)

        # Header
        header = QHBoxLayout()
        self._welcome_lbl = QLabel("Welcome back, Student! 👋")
        self._welcome_lbl.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        self._welcome_lbl.setObjectName("heading")

        self._date_lbl = QLabel()
        self._date_lbl.setObjectName("muted")
        from datetime import datetime
        self._date_lbl.setText(datetime.now().strftime("%A, %d %B %Y"))

        header.addWidget(self._welcome_lbl)
        header.addStretch()
        header.addWidget(self._date_lbl)
        main_layout.addLayout(header)

        # Stat cards row
        stats_grid = QGridLayout()
        stats_grid.setSpacing(16)

        self._ds_card = StatCard("📁", "Total Datasets", "0", "#2563EB")
        self._analysis_card = StatCard("🔬", "Analyses Run", "0", "#14B8A6")
        self._learning_card = StatCard("🎓", "Activities", "0", "#F59E0B")
        self._level_card = StatCard("🎯", "Autonomy Level", "2", "#8B5CF6")

        stats_grid.addWidget(self._ds_card, 0, 0)
        stats_grid.addWidget(self._analysis_card, 0, 1)
        stats_grid.addWidget(self._learning_card, 0, 2)
        stats_grid.addWidget(self._level_card, 0, 3)
        main_layout.addLayout(stats_grid)

        # Content row: Recent Datasets + Quick Actions
        content_row = QHBoxLayout()
        content_row.setSpacing(20)

        # Recent datasets card
        ds_card = QFrame()
        ds_card.setObjectName("card")
        ds_layout = QVBoxLayout(ds_card)
        ds_layout.setContentsMargins(20, 20, 20, 20)
        ds_layout.setSpacing(12)

        ds_title = QLabel("📁  Recent Datasets")
        ds_title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        ds_title.setObjectName("subheading")
        ds_layout.addWidget(ds_title)

        self._ds_list_layout = QVBoxLayout()
        self._ds_list_layout.setSpacing(8)
        ds_layout.addLayout(self._ds_list_layout)
        ds_layout.addStretch()

        view_all_btn = QPushButton("View All Datasets →")
        view_all_btn.setObjectName("link_btn")
        view_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        view_all_btn.clicked.connect(lambda: self.navigate_to.emit("datasets"))
        ds_layout.addWidget(view_all_btn)

        # Quick actions card
        qa_card = QFrame()
        qa_card.setObjectName("card")
        qa_layout = QVBoxLayout(qa_card)
        qa_layout.setContentsMargins(20, 20, 20, 20)
        qa_layout.setSpacing(12)
        qa_card.setFixedWidth(260)

        qa_title = QLabel("⚡  Quick Actions")
        qa_title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        qa_title.setObjectName("subheading")
        qa_layout.addWidget(qa_title)

        actions = [
            ("📁  Upload Dataset", "datasets", "#2563EB"),
            ("🔬  Run Analysis", "analysis", "#14B8A6"),
            ("📈  Visualize Data", "visualization", "#F59E0B"),
            ("🤖  Ask AI Tutor", "ai_tutor", "#8B5CF6"),
        ]
        for label, page, color in actions:
            btn = QPushButton(label)
            btn.setMinimumHeight(40)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(
                f"QPushButton {{ background-color: {color}22; color: {color}; border: 1px solid {color}55; border-radius: 8px; font-weight: 600; }}"
                f"QPushButton:hover {{ background-color: {color}44; }}"
            )
            btn.clicked.connect(lambda checked, p=page: self.navigate_to.emit(p))
            qa_layout.addWidget(btn)

        qa_layout.addStretch()

        # Learning overview
        learn_card = QFrame()
        learn_card.setObjectName("card")
        learn_layout = QVBoxLayout(learn_card)
        learn_layout.setContentsMargins(20, 20, 20, 20)
        learn_layout.setSpacing(10)
        learn_card.setFixedWidth(260)

        learn_title = QLabel("🎓  Learning Overview")
        learn_title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        learn_title.setObjectName("subheading")
        learn_layout.addWidget(learn_title)

        from PySide6.QtWidgets import QProgressBar
        for label, val in [("Datasets Explored", 0), ("Analyses Done", 0), ("Visualizations", 0)]:
            row_widget = QWidget()
            row_layout = QVBoxLayout(row_widget)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(4)

            row_lbl = QLabel(f"{label}   {val}/10")
            row_lbl.setObjectName("muted")
            bar = QProgressBar()
            bar.setValue(val * 10)
            bar.setTextVisible(False)
            bar.setFixedHeight(6)

            row_layout.addWidget(row_lbl)
            row_layout.addWidget(bar)
            learn_layout.addWidget(row_widget)

        learn_layout.addStretch()

        right_col = QVBoxLayout()
        right_col.setSpacing(16)
        right_col.addWidget(qa_card)
        right_col.addWidget(learn_card)

        content_row.addWidget(ds_card, stretch=1)
        content_row.addLayout(right_col)
        main_layout.addLayout(content_row)

        scroll.setWidget(container)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def refresh(self):
        """Reload dashboard data from database for the active user."""
        session = get_session()
        if not session.is_authenticated:
            return

        # Update welcome message
        self._welcome_lbl.setText(f"Welcome back, {session.full_name}! 👋")

        # Load stats from DB
        conn = get_db_connection()
        try:
            ds_repo = DatasetRepository(conn)
            ds_count = ds_repo.count_for_user(session.user_id)
            datasets = ds_repo.get_all_for_user(session.user_id)

            self._ds_card.update_value(str(ds_count))

            settings_repo = SettingsRepository(conn)
            settings = settings_repo.get_by_user_id(session.user_id)
            if settings:
                lvl = settings.get("autonomy_level", 2)
                import config
                lvl_info = config.AUTONOMY_LEVELS.get(lvl, config.AUTONOMY_LEVELS[2])
                self._level_card.update_value(f"L{lvl}: {lvl_info['short_name']}")
        finally:
            conn.close()

        # Rebuild recent datasets list
        self._clear_layout(self._ds_list_layout)

        if not datasets:
            empty_lbl = QLabel("No datasets uploaded yet.\nClick 'Upload Dataset' to get started!")
            empty_lbl.setObjectName("muted")
            empty_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_lbl.setWordWrap(True)
            self._ds_list_layout.addWidget(empty_lbl)
        else:
            for ds in datasets[:5]:
                row = QFrame()
                row.setObjectName("card")
                row_layout = QHBoxLayout(row)
                row_layout.setContentsMargins(12, 10, 12, 10)

                name_lbl = QLabel(f"📄  {ds['name']}")
                name_lbl.setFont(QFont("Segoe UI", 12))

                info_lbl = QLabel(f"{ds['row_count']:,} rows · {ds['column_count']} cols · {ds['file_type'].upper()}")
                info_lbl.setObjectName("muted")

                row_layout.addWidget(name_lbl)
                row_layout.addStretch()
                row_layout.addWidget(info_lbl)
                self._ds_list_layout.addWidget(row)

    def _clear_layout(self, layout):
        while layout.count():
            child = layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
