"""
Dashboard Overview Screen for Outgrow Desktop UI.
Displays learner autonomy levels across S1-S6 skills, active streaks,
probabilistic mastery, and quick-action navigation shortcuts.
Fully reactive to both Dark and Light themes via clean QSS class selectors.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QGridLayout, QProgressBar, QScrollArea
)
from PySide6.QtCore import Qt, Signal
from services.app_service import AppService


class DashboardScreen(QWidget):
    """Main overview dashboard supporting both Dark and Light theme palettes."""

    navigateRequested = Signal(str)

    def __init__(self, service: AppService, parent=None):
        super().__init__(parent)
        self.service = service
        self.init_ui()

    def init_ui(self):
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(24)
        layout.setContentsMargins(32, 32, 32, 32)

        # -------------------------------------------------------------
        # Header Hero Card
        # -------------------------------------------------------------
        header_card = QFrame()
        header_card.setProperty("class", "heroCard")
        header_layout = QHBoxLayout(header_card)
        header_layout.setContentsMargins(24, 20, 24, 20)

        welcome_col = QVBoxLayout()
        welcome_col.setSpacing(6)
        self.welcome_lbl = QLabel("Welcome to DataMind Co-Pilot")
        self.welcome_lbl.setProperty("class", "heroTitle")

        self.arm_lbl = QLabel("Study Group: Treatment Arm  •  Target: Maximize Self-Reliance")
        self.arm_lbl.setProperty("class", "badgePrimary")
        welcome_col.addWidget(self.welcome_lbl)
        welcome_col.addSpacing(4)
        welcome_col.addWidget(self.arm_lbl, alignment=Qt.AlignLeft)
        header_layout.addLayout(welcome_col)

        header_layout.addStretch()

        copilot_btn = QPushButton("🚀 Open Co-Pilot Workspace")
        copilot_btn.setCursor(Qt.PointingHandCursor)
        copilot_btn.setFixedHeight(44)
        copilot_btn.setStyleSheet(
            "QPushButton {"
            "   background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4F46E5, stop:1 #6366F1); "
            "   color: #FFFFFF; font-size: 13px; font-weight: 800; border-radius: 8px; "
            "   border: 1px solid #818CF8; padding: 0 20px; text-align: center;"
            "}"
            "QPushButton:hover {"
            "   background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4338CA, stop:1 #4F46E5);"
            "   border-color: #A5B4FC;"
            "}"
            "QPushButton:pressed { background-color: #3730A3; }"
        )
        copilot_btn.clicked.connect(lambda: self.navigateRequested.emit("copilot"))
        header_layout.addWidget(copilot_btn)

        layout.addWidget(header_card)

        # -------------------------------------------------------------
        # 4 Metric Highlights
        # -------------------------------------------------------------
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(16)

        self.card_streak = self._create_stat_card("🔥 Learning Streak", "3 Days", "Active engagement streak", "#F59E0B")
        self.card_prob = self._create_stat_card("📊 Avg. Competence", "68.4%", "Across data science skills", "#10B981")
        self.card_dial = self._create_stat_card("🎛️ Dominant Dial Level", "Level 2", "Faded Scaffolding mode", "#8B5CF6")
        self.card_tasks = self._create_stat_card("✅ Tasks Verified", "14 Solved", "Subprocess ground truth", "#0284C7")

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
        skills_header.setProperty("class", "title")
        skills_sub = QLabel("Continuous Bayesian mastery estimates powering empirical scaffolding fading (Wood et al., 1976)")
        skills_sub.setProperty("class", "muted")
        skills_header_col.addWidget(skills_header)
        skills_header_col.addWidget(skills_sub)
        layout.addLayout(skills_header_col)

        self.skills_grid = QGridLayout()
        self.skills_grid.setSpacing(16)
        layout.addLayout(self.skills_grid)

        layout.addStretch()
        scroll.setWidget(container)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

    def _create_stat_card(self, title: str, value: str, subtext: str, color_hex: str) -> QFrame:
        card = QFrame()
        card.setProperty("class", "statCard")
        cl = QVBoxLayout(card)
        cl.setSpacing(6)
        cl.setContentsMargins(16, 16, 16, 16)

        t_lbl = QLabel(title)
        t_lbl.setProperty("class", "subtitle")

        val_lbl = QLabel(value)
        val_lbl.setStyleSheet(f"font-size: 28px; font-weight: 900; color: {color_hex}; letter-spacing: -0.5px;")

        sub_lbl = QLabel(subtext)
        sub_lbl.setProperty("class", "muted")

        cl.addWidget(t_lbl)
        cl.addWidget(val_lbl)
        cl.addWidget(sub_lbl)
        return card

    def refresh_data(self):
        """Update displayed data based on active user state."""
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
            card_layout = QVBoxLayout(card)
            card_layout.setSpacing(10)
            card_layout.setContentsMargins(18, 18, 18, 18)

            top_row = QHBoxLayout()
            top_row.setSpacing(10)
            name_lbl = QLabel(f"<b>{d['skill_code']}: {d['skill_name']}</b>")
            name_lbl.setStyleSheet("font-size: 15px; font-weight: 800;")
            name_lbl.setWordWrap(True)

            level_badge = QLabel(f"  Level {d['level']}  ")
            level_badge.setStyleSheet(
                f"background-color: {d['badge_color']}; color: #FFFFFF; "
                f"font-weight: 900; border-radius: 6px; padding: 4px 10px; font-size: 11px;"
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
            p_bar.setFixedHeight(22)
            p_bar.setTextVisible(True)
            p_bar.setFormat(f"Empirical Mastery: {p_val}%")
            card_layout.addWidget(p_bar)

            btn_row = QHBoxLayout()
            streak_lbl = QLabel(f"🔥 Streak: {d['streak']}")
            streak_lbl.setStyleSheet("font-size: 12px; font-weight: 700; color: #F59E0B;")
            btn_row.addWidget(streak_lbl)
            btn_row.addStretch()

            practice_btn = QPushButton("Practice Skill →")
            practice_btn.setProperty("class", "secondaryBtn")
            practice_btn.setCursor(Qt.PointingHandCursor)
            practice_btn.setFixedHeight(34)
            practice_btn.clicked.connect(lambda _, sc=d["skill_code"]: self.navigateRequested.emit(f"copilot:{sc}"))
            btn_row.addWidget(practice_btn)
            card_layout.addLayout(btn_row)

            row = idx // 2
            col = idx % 2
            self.skills_grid.addWidget(card, row, col)
