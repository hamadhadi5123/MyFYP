"""
Custom Autonomy Dial Radial Widget for Outgrow Desktop UI.
Renders an instrument-grade 5-segment radial gauge using QPainter:
- Level 0: Red (#EF4444) - Do it for me
- Level 1: Orange (#F97316) - Do + Explain
- Level 2: Amber (#F59E0B) - Prompt Me
- Level 3: Blue (#3B82F6) - Check My Work
- Level 4: Emerald (#10B981) - Hands-Off
Displays active level, assistance mode, and empirical P(Success) probability with high contrast.
"""

import math
from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt, QRectF, Signal, QPointF
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QPolygonF
from ui.theme import get_palette


LEVEL_CONFIGS = [
    {"level": 0, "name": "Do it for me", "color": "#EF4444", "sub": "Max AI Assistance"},
    {"level": 1, "name": "Do + Explain", "color": "#F97316", "sub": "High AI Assistance"},
    {"level": 2, "name": "Prompt Me", "color": "#F59E0B", "sub": "Guided Scaffolding"},
    {"level": 3, "name": "Check My Work", "color": "#3B82F6", "sub": "Low AI Assistance"},
    {"level": 4, "name": "Hands-Off", "color": "#10B981", "sub": "Learner Independence"},
]


class AutonomyDialWidget(QWidget):
    """High-contrast visual radial gauge representing the 5 autonomy levels."""

    levelChanged = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(280, 195)
        self._current_level = 0
        self._probability = 0.45
        self._needle_angle = 162.0

    @property
    def current_level(self) -> int:
        return self._current_level

    def set_level(self, level: int, probability: float = 0.5):
        """Update dial state with new level and probability."""
        clamped_level = max(0, min(4, int(level)))
        self._current_level = clamped_level
        self._probability = max(0.0, min(1.0, float(probability)))

        # Arc spans from 180 deg (left) to 0 deg (right)
        self._needle_angle = 180.0 - (clamped_level * 36.0 + 18.0)
        self.update()
        self.levelChanged.emit(self._current_level)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        pal = get_palette()

        width = self.width()
        height = self.height()
        center_x = width / 2.0
        center_y = height - 58
        radius = min(width / 2.0 - 24, center_y - 16)

        arc_rect = QRectF(center_x - radius, center_y - radius, radius * 2, radius * 2)

        # Draw Background Track Arc
        bg_pen = QPen(QColor(pal["dial_track"]), 16)
        bg_pen.setCapStyle(Qt.FlatCap)
        painter.setPen(bg_pen)
        painter.drawArc(arc_rect, 0, 180 * 16)

        # Draw 5 Colored Segments
        pen_width = 16

        for i, cfg in enumerate(LEVEL_CONFIGS):
            start_angle = (180 - (i * 36)) * 16
            span_angle = -34 * 16  # Small crisp gap between segments

            base_color = QColor(cfg["color"])
            if i == self._current_level:
                pen_color = base_color
            else:
                pen_color = QColor(base_color.red(), base_color.green(), base_color.blue(), 65)

            pen = QPen(pen_color, pen_width)
            pen.setCapStyle(Qt.RoundCap)
            painter.setPen(pen)
            painter.drawArc(arc_rect, start_angle, span_angle)

        # Draw Tapered Needle
        active_color = QColor(LEVEL_CONFIGS[self._current_level]["color"])
        rad = math.radians(self._needle_angle)
        needle_len = radius - 14

        # Needle tip
        tip_x = center_x + needle_len * math.cos(rad)
        tip_y = center_y - needle_len * math.sin(rad)

        # Needle base perpendicular
        perp_rad = rad + math.pi / 2.0
        base_w = 6.0
        b1_x = center_x + base_w * math.cos(perp_rad)
        b1_y = center_y - base_w * math.sin(perp_rad)
        b2_x = center_x - base_w * math.cos(perp_rad)
        b2_y = center_y + base_w * math.sin(perp_rad)

        needle_poly = QPolygonF([QPointF(b1_x, b1_y), QPointF(tip_x, tip_y), QPointF(b2_x, b2_y)])
        painter.setPen(QPen(QColor(pal["dial_needle_border"]), 1))
        painter.setBrush(QBrush(active_color))
        painter.drawPolygon(needle_poly)

        # Draw Central Hub
        hub_outer = QPen(QColor(pal["dial_hub_border"]), 3)
        painter.setPen(hub_outer)
        painter.setBrush(QBrush(QColor(pal["dial_hub_bg"])))
        painter.drawEllipse(QPointF(center_x, center_y), 13, 13)

        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(active_color))
        painter.drawEllipse(QPointF(center_x, center_y), 6, 6)

        # High-Contrast Readout Labels
        cur_cfg = LEVEL_CONFIGS[self._current_level]

        # Top Badge / Level Name cleanly below the pivot hub (zero needle overlap)
        painter.setPen(QColor(pal["text"]))
        title_font = QFont("Segoe UI", 12, QFont.Bold)
        painter.setFont(title_font)
        level_str = f"LEVEL {self._current_level}: {cur_cfg['name'].upper()}"
        painter.drawText(QRectF(0, center_y + 18, width, 22), Qt.AlignCenter, level_str)

        # Subtitle: P(Success) & Assistance description
        sub_font = QFont("Segoe UI", 10, QFont.Medium)
        painter.setFont(sub_font)
        painter.setPen(QColor(pal["accent_text"]))
        p_pct = int(self._probability * 100)
        p_str = f"P(Success) = {p_pct}%  •  {cur_cfg['sub']}"
        painter.drawText(QRectF(0, center_y + 40, width, 18), Qt.AlignCenter, p_str)
