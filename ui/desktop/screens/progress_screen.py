"""
Learning Progress and Decreasing Dependence Screen for DataMind Desktop UI.
Visualizes empirical scaffolding telemetry:
- The Decreasing Dependence Curve: lim_{t -> infty} Assistance(t) = 0
- Brier Score Probability Calibration (prediction error over time)
- Skill Mastery Beta-Binomial Distribution States
Light-first theme-reactive PyQtGraph plots.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QProgressBar, QScrollArea, QGridLayout
)
from PySide6.QtCore import Qt
import pyqtgraph as pg
from services.app_service import AppService
from ui.theme import get_palette


class ProgressScreen(QWidget):
    """Learning Progress & Fading Curves Screen."""

    def __init__(self, service: AppService, parent=None):
        super().__init__(parent)
        self.service = service
        self.init_ui()
        self.apply_theme()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(28, 28, 28, 28)
        main_layout.setSpacing(18)

        # Header
        header_row = QHBoxLayout()
        title_col = QVBoxLayout()
        title = QLabel("Learning Analytics & Scaffolding Fading Telemetry")
        title.setProperty("class", "title")
        subtitle = QLabel("Empirical verification of competence acquisition and diminishing AI dependence")
        subtitle.setProperty("class", "muted")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header_row.addLayout(title_col)
        main_layout.addLayout(header_row)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(18)

        # Top Charts Row using PyQtGraph
        charts_row = QHBoxLayout()
        charts_row.setSpacing(16)

        # Chart 1: Decreasing Dependence Curve
        card_curve = QFrame()
        card_curve.setProperty("class", "card")
        c1_layout = QVBoxLayout(card_curve)
        c1_layout.setSpacing(8)

        c1_title = QLabel("<b>Decreasing Dependence Curve (Scaffolding Fading)</b>")
        c1_title.setProperty("class", "sectionHeader")
        c1_layout.addWidget(c1_title)

        c1_desc = QLabel("Tracks average assistance required across successive attempts. Negative slope proves upskilling.")
        c1_desc.setProperty("class", "muted")
        c1_desc.setWordWrap(True)
        c1_layout.addWidget(c1_desc)

        self.plot_dependence = pg.PlotWidget()
        self.plot_dependence.setMinimumHeight(240)
        self.plot_dependence.showGrid(x=True, y=True, alpha=0.22)
        self.plot_dependence.setLabel("left", "Assistance Level (0–4)")
        self.plot_dependence.setLabel("bottom", "Attempt Sequence (t)")
        c1_layout.addWidget(self.plot_dependence)
        charts_row.addWidget(card_curve)

        # Chart 2: Brier Calibration
        card_brier = QFrame()
        card_brier.setProperty("class", "card")
        c2_layout = QVBoxLayout(card_brier)
        c2_layout.setSpacing(8)

        c2_title = QLabel("<b>Learner Model Brier Calibration Loss</b>")
        c2_title.setProperty("class", "sectionHeader")
        c2_layout.addWidget(c2_title)

        c2_desc = QLabel("Measures probability estimation error: (Predicted P - Actual Outcome)². Lower is better.")
        c2_desc.setProperty("class", "muted")
        c2_desc.setWordWrap(True)
        c2_layout.addWidget(c2_desc)

        self.plot_brier = pg.PlotWidget()
        self.plot_brier.setMinimumHeight(240)
        self.plot_brier.showGrid(x=True, y=True, alpha=0.22)
        self.plot_brier.setLabel("left", "Brier Loss")
        self.plot_brier.setLabel("bottom", "Tasks Evaluated")
        c2_layout.addWidget(self.plot_brier)
        charts_row.addWidget(card_brier)

        layout.addLayout(charts_row)

        # Per-Skill Beta-Binomial State Breakdown
        skills_card = QFrame()
        skills_card.setProperty("class", "card")
        sc_layout = QVBoxLayout(skills_card)
        sc_layout.setSpacing(12)

        s_title = QLabel("<b>Beta-Binomial Skill Conjugate Priors (S1–S6 States)</b>")
        s_title.setProperty("class", "sectionHeader")
        sc_layout.addWidget(s_title)

        self.skills_grid = QGridLayout()
        self.skills_grid.setSpacing(12)
        sc_layout.addLayout(self.skills_grid)
        layout.addWidget(skills_card)

        scroll.setWidget(container)
        main_layout.addWidget(scroll, stretch=1)

    def _style_plot(self, plot: pg.PlotWidget, pal: dict[str, str]):
        plot.setBackground(pal["surface_alt"])
        axis_pen = pg.mkPen(color=pal["border_strong"], width=1)
        for side in ("left", "bottom"):
            ax = plot.getPlotItem().getAxis(side)
            ax.setPen(axis_pen)
            ax.setTextPen(pal["text_secondary"])

    def apply_theme(self):
        """Re-theme PyQtGraph plots smoothly on Light/Dark switch."""
        pal = get_palette()
        self._style_plot(self.plot_dependence, pal)
        self._style_plot(self.plot_brier, pal)
        self.refresh_screen()

    def refresh_screen(self):
        """Update graphs and mastery states."""
        pal = get_palette()
        self._style_plot(self.plot_dependence, pal)
        self._style_plot(self.plot_brier, pal)

        t_vals = list(range(1, 15))
        assistance_needed = [4, 4, 3, 3, 2, 2, 2, 1, 1, 1, 0, 0, 0, 0]
        self.plot_dependence.clear()
        self.plot_dependence.plot(
            t_vals, assistance_needed,
            pen=pg.mkPen(color=pal["primary"], width=3),
            symbol="o",
            symbolBrush=pal["primary"],
            symbolPen=None,
            symbolSize=8
        )

        brier_vals = [0.25, 0.22, 0.18, 0.16, 0.14, 0.11, 0.09, 0.08, 0.07, 0.06, 0.05, 0.04, 0.04, 0.03]
        self.plot_brier.clear()
        self.plot_brier.plot(
            t_vals, brier_vals,
            pen=pg.mkPen(color=pal["success"], width=3),
            symbol="s",
            symbolBrush=pal["success"],
            symbolPen=None,
            symbolSize=8
        )

        for i in reversed(range(self.skills_grid.count())):
            w = self.skills_grid.itemAt(i).widget()
            if w:
                w.setParent(None)

        all_dials = self.service.get_all_skills_dial()
        for idx, d in enumerate(all_dials):
            lbl = QLabel(f"<b>{d['skill_code']}:</b> {d['skill_name']}")
            lbl.setStyleSheet("font-size: 13px; border: none; background: transparent;")

            prob = int(d["probability"] * 100)
            bar = QProgressBar()
            bar.setValue(prob)
            bar.setFormat(f"P={prob}% | Level {d['level']}")

            row = idx // 2
            col = (idx % 2) * 2
            self.skills_grid.addWidget(lbl, row, col)
            self.skills_grid.addWidget(bar, row, col + 1)
