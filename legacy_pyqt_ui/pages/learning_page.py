"""
Learning Analytics & Research Metric Page for DataMind.
Visualizes the Decreasing Dependence Curve (Wood, Bruner & Ross, 1976),
per-skill Learner Model telemetry, and empirical scaffolding growth metrics.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QPushButton, QScrollArea, QTableWidget, QTableWidgetItem,
    QHeaderView, QFileDialog
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QCursor

import matplotlib
matplotlib.use('Qt5Agg')
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import numpy as np

from core.session import get_session
from core.learner_model import LearnerModel
from database.connection import get_db_connection
from database.learner_repository import LearnerRepository
import config


class DependenceCurveCanvas(FigureCanvas):
    """Matplotlib canvas rendering the Decreasing Dependence Curve."""

    def __init__(self, parent=None):
        self.fig = Figure(figsize=(8, 4.2), dpi=100)
        self.axes = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self._format_dark_theme()

    def _format_dark_theme(self):
        self.fig.patch.set_facecolor('#1E293B')
        self.axes.set_facecolor('#0F172A')
        self.axes.tick_params(colors='#94A3B8', labelsize=9)
        for spine in self.axes.spines.values():
            spine.set_edgecolor('#334155')

    def plot_curve(self, data: dict):
        self.axes.clear()
        self._format_dark_theme()

        sessions = data.get("sessions", [1])
        autonomy_levels = data.get("autonomy_levels", [1])
        assistance_needed = data.get("assistance_needed", [3])

        # If only 1 data point, generate synthetic progression illustration based on user's current level
        if len(sessions) < 2:
            sessions = [1, 2, 3, 4, 5]
            autonomy_levels = [0, 1, 2, 3, 4]
            assistance_needed = [4, 3, 2, 1, 0]
            is_illustration = True
        else:
            is_illustration = False

        # Plot 1: Learner Independence (Autonomy Level 0 to 4) - Ascending Curve
        line1, = self.axes.plot(
            sessions, autonomy_levels,
            color='#10B981', linewidth=2.5, marker='o', markersize=6,
            label='Learner Autonomy (Level 0–4)'
        )

        # Plot 2: AI Scaffolding / Dependence - Fading Curve (Descending)
        line2, = self.axes.plot(
            sessions, assistance_needed,
            color='#EF4444', linewidth=2.0, linestyle='--', marker='s', markersize=5,
            label='AI Assistance Needed (Fading Scaffolding)'
        )

        # Theoretical Scaffolding Corridor Shading
        self.axes.fill_between(
            sessions, autonomy_levels, assistance_needed,
            color='#3B82F6', alpha=0.08, label='Transfer of Responsibility Zone'
        )

        # Labels & Grid
        self.axes.set_xlabel('Learning Sessions / Problem-Solving Steps', color='#94A3B8', fontsize=10)
        self.axes.set_ylabel('Level / Scaffolding Scale (0–4)', color='#94A3B8', fontsize=10)
        title_suffix = " (Empirical Telemetry)" if not is_illustration else " (Illustrative Progression — Wood et al., 1976)"
        self.axes.set_title(f'Decreasing Dependence Curve{title_suffix}', color='#F8FAFC', fontsize=11, fontweight='bold')
        self.axes.set_yticks([0, 1, 2, 3, 4])
        self.axes.set_yticklabels(['0: Do for me', '1: Do+explain', '2: Prompt me', '3: Check work', '4: Hands-off'], color='#94A3B8', fontsize=8)
        self.axes.grid(True, linestyle=':', alpha=0.3, color='#475569')

        self.axes.legend(loc='center right', facecolor='#1E293B', edgecolor='#334155', labelcolor='#F8FAFC', fontsize=8)
        self.fig.subplots_adjust(bottom=0.20, top=0.90, left=0.15, right=0.95)
        self.draw()


class LearningPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        main = QVBoxLayout(container)
        main.setContentsMargins(28, 24, 28, 24)
        main.setSpacing(18)

        # Header
        header = QHBoxLayout()
        title = QLabel("🎓  Learning Analytics & Research Metrics")
        title.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        title.setObjectName("heading")
        header.addWidget(title)
        header.addStretch()

        export_btn = QPushButton("💾  Export Chart for Research")
        export_btn.setObjectName("secondary_btn")
        export_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        export_btn.clicked.connect(self._export_chart)
        header.addWidget(export_btn)
        main.addLayout(header)

        sub = QLabel("Headline Research Metric: Decreasing Dependence Curve under Wood, Bruner & Ross (1976) Scaffolding Theory.")
        sub.setObjectName("muted")
        main.addWidget(sub)

        # 1. Headline Research Metric Cards
        self._metrics_layout = QHBoxLayout()
        self._metrics_layout.setSpacing(12)

        self._start_card = self._make_metric_card("🎯", "Starting Level", "Level 1.0", "#60A5FA")
        self._curr_card = self._make_metric_card("🚀", "Current Autonomy", "Level 2.4", "#10B981")
        self._delta_card = self._make_metric_card("📈", "Independence Growth", "+1.4 Levels", "#F59E0B")
        self._indep_card = self._make_metric_card("🏆", "Independent Skills", "2 / 5 Skills", "#8B5CF6")
        self._error_card = self._make_metric_card("📐", "Prediction Accuracy", "87.5%", "#14B8A6")

        self._metrics_layout.addWidget(self._start_card)
        self._metrics_layout.addWidget(self._curr_card)
        self._metrics_layout.addWidget(self._delta_card)
        self._metrics_layout.addWidget(self._indep_card)
        self._metrics_layout.addWidget(self._error_card)
        main.addLayout(self._metrics_layout)

        # 2. Decreasing Dependence Curve Chart Card
        chart_frame = QFrame()
        chart_frame.setObjectName("card")
        cf_layout = QVBoxLayout(chart_frame)
        cf_layout.setContentsMargins(16, 14, 16, 14)
        cf_layout.setSpacing(10)

        cf_head = QHBoxLayout()
        cf_title = QLabel("📉  Empirical Decreasing Dependence Curve")
        cf_title.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        cf_title.setObjectName("subheading")
        cf_head.addWidget(cf_title)
        cf_head.addStretch()

        cf_info = QLabel("Green = Learner Autonomy | Red = AI Assistance Needed")
        cf_info.setObjectName("muted")
        cf_info.setFont(QFont("Segoe UI", 9))
        cf_head.addWidget(cf_info)
        cf_layout.addLayout(cf_head)

        self._chart_canvas = DependenceCurveCanvas()
        cf_layout.addWidget(self._chart_canvas)
        main.addWidget(chart_frame)

        # 3. Per-Skill Mastery Table (Learner Model)
        table_frame = QFrame()
        table_frame.setObjectName("card")
        tf_layout = QVBoxLayout(table_frame)
        tf_layout.setContentsMargins(16, 14, 16, 14)
        tf_layout.setSpacing(10)

        tf_head = QHBoxLayout()
        tf_title = QLabel("🧠  Per-Skill Autonomy & Learner Model Estimates")
        tf_title.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        tf_title.setObjectName("subheading")
        tf_head.addWidget(tf_title)
        tf_head.addStretch()

        sim_step_btn = QPushButton("⚡ Simulate Successful Practice Step")
        sim_step_btn.setFixedHeight(28)
        sim_step_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        sim_step_btn.setToolTip("Record a successful problem-solving step to observe the Learner Model update live!")
        sim_step_btn.clicked.connect(self._simulate_learning_step)
        tf_head.addWidget(sim_step_btn)
        tf_layout.addLayout(tf_head)

        self._skills_table = QTableWidget()
        self._skills_table.setColumnCount(6)
        self._skills_table.setHorizontalHeaderLabels([
            "Skill Domain", "Category", "Current Dial", "P(Success)", "Prediction Error", "Status"
        ])
        self._skills_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._skills_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._skills_table.setMinimumHeight(190)
        tf_layout.addWidget(self._skills_table)
        main.addWidget(table_frame)

        # 4. Scaffolding Theory Reference Framework Card
        theo_frame = QFrame()
        theo_frame.setObjectName("card")
        theo_frame.setStyleSheet("QFrame#card { border-left: 4px solid #14B8A6; }")
        tl = QVBoxLayout(theo_frame)
        tl.setContentsMargins(16, 12, 16, 12)
        tl.setSpacing(4)

        t_title = QLabel("📚 Research Foundation — Wood, Bruner & Ross (1976)")
        t_title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        tl.addWidget(t_title)

        t_body = QLabel(
            "<b>1. Contingency:</b> Providing tailored assistance based on the student's real-time success probability.<br>"
            "<b>2. Fading:</b> Gradually withdrawing AI intervention as the learner demonstrates mastery.<br>"
            "<b>3. Transfer of Responsibility:</b> Shifting ownership of data analysis from Level 0 (Do it for me) to Level 4 (Hands-off)."
        )
        t_body.setObjectName("muted")
        t_body.setFont(QFont("Segoe UI", 9))
        tl.addWidget(t_body)
        main.addWidget(theo_frame)

        scroll.setWidget(container)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def _make_metric_card(self, icon: str, title: str, val: str, color: str) -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(14, 12, 14, 12)
        cl.setSpacing(4)

        icon_lbl = QLabel(f"{icon}  {title}")
        icon_lbl.setObjectName("muted")
        icon_lbl.setFont(QFont("Segoe UI", 9))
        val_lbl = QLabel(val)
        val_lbl.setStyleSheet(f"color: {color}; font-size: 18px; font-weight: 700; background: transparent;")
        cl.addWidget(icon_lbl)
        cl.addWidget(val_lbl)
        card._val_lbl = val_lbl
        return card

    def refresh(self):
        session = get_session()
        if not session.is_authenticated:
            return

        conn = get_db_connection()
        try:
            repo = LearnerRepository(conn)
            learner = LearnerModel(conn)
            metrics = repo.get_research_metrics(session.user_id)
            skills = learner.get_all_skills(session.user_id)
            curve_data = learner.get_dependence_curve_data(session.user_id)
        finally:
            conn.close()

        # Update Metric Cards
        self._start_card._val_lbl.setText(f"Level {metrics['starting_level']:.1f}")
        self._curr_card._val_lbl.setText(f"Level {metrics['current_level']:.1f}")
        delta = metrics['level_delta']
        sign = "+" if delta >= 0 else ""
        self._delta_card._val_lbl.setText(f"{sign}{delta:.1f} Levels")
        self._indep_card._val_lbl.setText(f"{metrics['independent_skills_count']} / {metrics['total_skills_count']} Skills")
        acc = max(0.0, 100.0 - (metrics['mean_prediction_error'] * 100.0))
        self._error_card._val_lbl.setText(f"{acc:.1f}%")

        # Update Decreasing Dependence Curve
        self._chart_canvas.plot_curve(curve_data)

        # Update Skills Table
        self._skills_table.setRowCount(len(skills))
        for row_idx, s in enumerate(skills):
            lvl = s["current_level"]
            info = config.AUTONOMY_LEVELS.get(lvl, config.AUTONOMY_LEVELS[2])
            prob_pct = s.get("prob_percent", 50.0)
            err = s.get("last_prediction_error", 0.0)

            status_str = "🏆 Independent" if lvl >= 3 else ("💡 Guided" if lvl >= 2 else "🛠️ Assisted")

            self._skills_table.setItem(row_idx, 0, QTableWidgetItem(s["skill_name"]))
            cat_name = next((c["category"] for c in config.CORE_SKILLS if c["id"] == s["skill_id"]), "Analysis")
            self._skills_table.setItem(row_idx, 1, QTableWidgetItem(cat_name))
            self._skills_table.setItem(row_idx, 2, QTableWidgetItem(f"{lvl}: {info['short_name']}"))
            self._skills_table.setItem(row_idx, 3, QTableWidgetItem(f"{prob_pct:.1f}%"))
            self._skills_table.setItem(row_idx, 4, QTableWidgetItem(f"{err:+.3f}"))
            self._skills_table.setItem(row_idx, 5, QTableWidgetItem(status_str))

    def _simulate_learning_step(self):
        """Allows testing the adaptive Learner Model updates in 1 click."""
        session = get_session()
        if not session.is_authenticated:
            return
        conn = get_db_connection()
        try:
            learner = LearnerModel(conn)
            # Pick a skill that can advance
            skills = learner.get_all_skills(session.user_id)
            target = next((s for s in skills if s["current_level"] < 4), skills[0])
            history = learner.repo.get_dependence_history(session.user_id)
            next_sess = len(history) + 1
            learner.process_step_outcome(
                user_id=session.user_id,
                skill_id=target["skill_id"],
                actual_outcome=1,
                session_number=next_sess
            )
        finally:
            conn.close()
        self.refresh()

    def _export_chart(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Decreasing Dependence Curve",
            str(config.EXPORTS_DIR / "decreasing_dependence_curve.png"),
            "PNG Image (*.png);;PDF Document (*.pdf)"
        )
        if path:
            self._chart_canvas.fig.savefig(path, bbox_inches="tight", dpi=300)
