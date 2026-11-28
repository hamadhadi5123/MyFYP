"""
Sidebar navigation component for DataMind.
Handles navigation button creation, active state tracking, and user info display.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QFrame, QSpacerItem, QSizePolicy
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont


class Sidebar(QWidget):
    # Signal emits the page name when a nav item is clicked
    page_changed = Signal(str)

    NAV_ITEMS = [
        ("dashboard",    "📊  Dashboard"),
        ("datasets",     "📁  Datasets"),
        ("analysis",     "🔬  Analysis"),
        ("visualization","📈  Visualization"),
        ("ai_tutor",     "🤖  AI Tutor"),
        ("learning",     "🎓  Learning"),
        ("settings",     "⚙️   Settings"),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(220)
        self._active_page = "dashboard"
        self._nav_buttons = {}
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 16, 12, 16)
        layout.setSpacing(4)

        # Logo / Brand header
        brand_frame = QFrame()
        brand_frame.setObjectName("card")
        brand_frame.setFixedHeight(60)
        brand_layout = QHBoxLayout(brand_frame)
        brand_layout.setContentsMargins(12, 8, 12, 8)

        icon_lbl = QLabel("🧠")
        icon_lbl.setFont(QFont("Segoe UI", 22))
        icon_lbl.setFixedWidth(36)

        title_lbl = QLabel("DataMind")
        title_lbl.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))
        title_lbl.setObjectName("heading")

        brand_layout.addWidget(icon_lbl)
        brand_layout.addWidget(title_lbl)
        brand_layout.addStretch()
        layout.addWidget(brand_frame)
        layout.addSpacing(12)

        # Navigation section label
        nav_label = QLabel("NAVIGATION")
        nav_label.setObjectName("muted")
        nav_label.setContentsMargins(8, 0, 0, 0)
        layout.addWidget(nav_label)
        layout.addSpacing(4)

        # Navigation buttons
        for page_name, label in self.NAV_ITEMS:
            btn = QPushButton(label)
            btn.setObjectName("nav_btn")
            btn.setFixedHeight(40)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked, p=page_name: self._on_nav_click(p))
            self._nav_buttons[page_name] = btn
            layout.addWidget(btn)

        layout.addStretch()

        # User info at bottom
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setObjectName("card")
        separator.setFixedHeight(1)
        layout.addWidget(separator)
        layout.addSpacing(8)

        self._user_label = QLabel("👤  Student")
        self._user_label.setObjectName("muted")
        self._user_label.setWordWrap(True)
        layout.addWidget(self._user_label)

        self._version_label = QLabel("DataMind v1.0")
        self._version_label.setObjectName("muted")
        self._version_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self._version_label)

        # Set initial active state
        self.set_active_page(self._active_page)

    def _on_nav_click(self, page_name: str):
        self.set_active_page(page_name)
        self.page_changed.emit(page_name)

    def set_active_page(self, page_name: str):
        """Update which navigation button appears active."""
        self._active_page = page_name
        for name, btn in self._nav_buttons.items():
            if name == page_name:
                btn.setObjectName("nav_btn_active")
            else:
                btn.setObjectName("nav_btn")
            # Force style refresh
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def set_active(self, page_name: str):
        """Alias for set_active_page."""
        self.set_active_page(page_name)

    def set_user_display(self, full_name: str, email: str = ""):
        """Update the user identity label at the bottom of the sidebar."""
        display_name = full_name if full_name else "Student"
        self._user_label.setText(f"👤  {display_name}")
        if email:
            self._user_label.setToolTip(email)

    def set_user(self, full_name: str, email: str = ""):
        """Alias for set_user_display."""
        self.set_user_display(full_name, email)
