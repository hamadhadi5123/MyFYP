"""
Dashboard Overview Screen for DataMind Desktop UI.
Displays learner autonomy levels across S1-S6 skills, active streaks,
probabilistic mastery, and quick-action navigation shortcuts.
Clean light-first design with solid vector icons and unified theme tokens.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QGridLayout, QProgressBar, QScrollArea
)
from PySide6.QtCore import Qt, Signal, QSize
from services.app_service import AppService
from ui.theme import get_palette
from ui.icons import get_icon, get_pixmap


class DashboardScreen(QWidget):
    """Main overview dashboard supporting Light and Dark theme palettes."""

    navigateRequested = Signal(str)

    def __init__(self, service: AppService, parent=None):
        super().__init__(parent)
        self.service = service
        self._stat_icons: list[tuple[QLabel, str, str]] = []
        self.init_ui()

    def init_ui(self):
        scroll = QScrollArea(self)
        scroll.setObjectName("dashboardScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("QScrollArea#dashboardScroll { background: transparent; border: none; }")

        container = QWidget()
        container.setObjectName("dashboardContainer")
        container.setStyleSheet("QWidget#dashboardContainer { background: transparent; }")
        layout = QVBoxLayout(container)
        layout.setSpacing(20)
        layout.setContentsMargins(28, 28, 28, 28)

        # -------------------------------------------------------------
        # Header Hero Card
        # -------------------------------------------------------------
        header_card = QFrame()
        header_card.setProperty("class", "heroCard")
        header_layout = QHBoxLayout(header_card)
        header_layout.setContentsMargins(22, 18, 22, 18)

        welcome_col = QVBoxLayout()
        welcome_col.setSpacing(6)
        self.welcome_lbl = QLabel("Welcome to DataMind Co-Pilot")
        self.welcome_lbl.setProperty("class", "heroTitle")

        self.arm_lbl = QLabel("Study Group: Treatment Arm  •  Target: Maximize Self-Reliance")
        self.arm_lbl.setProperty("class", "badgePrimary")
        welcome_col.addWidget(self.welcome_lbl)
        welcome_col.addSpacing(2)
        welcome_col.addWidget(self.arm_lbl, alignment=Qt.AlignLeft)
        header_layout.addLayout(welcome_col)

        header_layout.addStretch()

        self.copilot_btn = QPushButton("Open Co-Pilot Workspace")
        self.copilot_btn.setProperty("class", "primaryBtn")
        self.copilot_btn.setIcon(get_icon("copilot", "#FFFFFF", 16))
        self.copilot_btn.setIconSize(QSize(16, 16))
        self.copilot_btn.setCursor(Qt.PointingHandCursor)
        self.copilot_btn.setFixedHeight(42)
        self.copilot_btn.clicked.connect(lambda: self.navigateRequested.emit("copilot"))
        header_layout.addWidget(self.copilot_btn)

        layout.addWidget(header_card)

        # -------------------------------------------------------------
        # 4 Metric Highlights
        # -------------------------------------------------------------
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(14)

        pal = get_palette()
        self.card_streak = self._create_stat_card("flame", "Learning Streak", "3 Days", "Active engagement streak", pal["warning"])
        self.card_prob = self._create_stat_card("progress", "Avg. Competence", "68.4%", "Across data science skills", pal["success"])
        self.card_dial = self._create_stat_card("gauge", "Dominant Dial Level", "Level 2", "Faded Scaffolding mode", pal["primary"])
        self.card_tasks = self._create_stat_card("check_circle", "Tasks Verified", "14 Solved", "Subprocess ground truth", pal["accent_text"])

        stats_layout.addWidget(self.card_streak)
        stats_layout.addWidget(self.card_prob)
        stats_layout.addWidget(self.card_dial)
        stats_layout.addWidget(self.card_tasks)
        layout.addLayout(stats_layout)

        # -------------------------------------------------------------
        # Section: Skill Autonomy Map
        # -------------------------------------------------------------
        skills_header_col = QVBoxLayout()
        skills_header_col.setSpacing(3)
        skills_header = QLabel("Core Skills Autonomy & Competence Map (S1 – S6)")
        skills_header.setProperty("class", "sectionHeader")
        skills_sub = QLabel("Continuous Bayesian mastery estimates powering empirical scaffolding fading (Wood et al., 1976)")
        skills_sub.setProperty("class", "muted")
        skills_header_col.addWidget(skills_header)
        skills_header_col.addWidget(skills_sub)
        layout.addLayout(skills_header_col)

        self.skills_grid = QGridLayout()
        self.skills_grid.setSpacing(14)
        layout.addLayout(self.skills_grid)

        layout.addStretch()
        scroll.setWidget(container)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

    def _create_stat_card(self, icon_name: str, title: str, value: str, subtext: str, color_hex: str) -> QFrame:
        card = QFrame()
        card.setProperty("class", "statCard")
        cl = QVBoxLayout(card)
        cl.setSpacing(6)
        cl.setContentsMargins(16, 14, 16, 14)

        head_row = QHBoxLayout()
        head_row.setSpacing(6)
        icon_lbl = QLabel()
        icon_lbl.setFixedSize(16, 16)
        icon_lbl.setPixmap(get_pixmap(icon_name, color_hex, 16))
        icon_lbl.setStyleSheet("border: none; background: transparent;")
        self._stat_icons.append((icon_lbl, icon_name, color_hex))

        t_lbl = QLabel(title)
        t_lbl.setProperty("class", "kpiTitle")
        head_row.addWidget(icon_lbl)
        head_row.addWidget(t_lbl)
        head_row.addStretch()

        val_lbl = QLabel(value)
        val_lbl.setStyleSheet(
            f"font-size: 26px; font-weight: 800; color: {color_hex}; letter-spacing: -0.4px; border: none; background: transparent;"
        )

        sub_lbl = QLabel(subtext)
        sub_lbl.setProperty("class", "muted")

        cl.addLayout(head_row)
        cl.addWidget(val_lbl)
        cl.addWidget(sub_lbl)
        return card

    def apply_theme(self):
        """Refresh dashboard icons & cards on theme toggle."""
        self.copilot_btn.setIcon(get_icon("copilot", "#FFFFFF", 16))
        self.refresh_data()

    def refresh_data(self):
        """Update displayed data based on active user state."""
        pal = get_palette()
        user = self.service.get_current_user()
        name = user["full_name"] if user else "Learner"
        arm = user["study_arm"].title() if user else "Treatment"

        self.welcome_lbl.setText(f"Welcome back, {name}")
        self.arm_lbl.setText(f"Study Group: {arm} Arm  •  Target: Maximize Self-Reliance")

        # Clear and repopulate skills grid
        for i in reversed(range(self.skills_grid.count())):
            widget = self.skills_grid.itemAt(i).widget()
            if widget:
                widget.setParent(None)

        all_dials = self.service.get_all_skills_dial()
        for idx, d in enumerate(all_dials):
            card = QFrame()
            card.setProperty("class", "skillCard")
            card.setMinimumHeight(156)
            card_layout = QVBoxLayout(card)
            card_layout.setSpacing(8)
            card_layout.setContentsMargins(16, 14, 16, 14)

            top_row = QHBoxLayout()
            top_row.setSpacing(10)
            name_lbl = QLabel(f"<b>{d['skill_code']}: {d['skill_name']}</b>")
            name_lbl.setStyleSheet("font-size: 14px; font-weight: 700; border: none; background: transparent;")
            name_lbl.setWordWrap(True)

            level_badge = QLabel(f"Level {d['level']}")
            level_badge.setStyleSheet(
                f"background-color: {d['badge_color']}; color: #FFFFFF; "
                f"font-weight: 800; border-radius: 6px; padding: 4px 10px; font-size: 11px; border: none;"
            )
            top_row.addWidget(name_lbl, stretch=1)
            top_row.addWidget(level_badge)
            card_layout.addLayout(top_row)

            cat_lbl = QLabel(f"Category: {d['category']}")
            cat_lbl.setProperty("class", "muted")
            card_layout.addWidget(cat_lbl)

            p_val = int(d["probability"] * 100)
            p_bar = QProgressBar()
            p_bar.setValue(p_val)
            p_bar.setFixedHeight(20)
            p_bar.setTextVisible(True)
            p_bar.setFormat(f"Empirical Mastery: {p_val}%")
            card_layout.addWidget(p_bar)

            btn_row = QHBoxLayout()
            btn_row.setSpacing(6)
            streak_ico = QLabel()
            streak_ico.setFixedSize(14, 14)
            streak_ico.setPixmap(get_pixmap("flame", pal["warning"], 14))
            streak_ico.setStyleSheet("border: none; background: transparent;")
            streak_lbl = QLabel(f"Streak: {d['streak']}")
            streak_lbl.setStyleSheet(
                f"font-size: 12px; font-weight: 700; color: {pal['warning_text']}; border: none; background: transparent;"
            )
            btn_row.addWidget(streak_ico)
            btn_row.addWidget(streak_lbl)
            btn_row.addStretch()

            practice_btn = QPushButton("Practice Skill")
            practice_btn.setProperty("class", "secondaryBtn")
            practice_btn.setIcon(get_icon("arrow_right", pal["text_secondary"], 14))
            practice_btn.setIconSize(QSize(14, 14))
            practice_btn.setCursor(Qt.PointingHandCursor)
            practice_btn.setFixedHeight(34)
            practice_btn.clicked.connect(lambda _, sc=d["skill_code"]: self.navigateRequested.emit(f"copilot:{sc}"))
            btn_row.addWidget(practice_btn)
            card_layout.addLayout(btn_row)

            row = idx // 2
            col = idx % 2
            self.skills_grid.addWidget(card, row, col)
