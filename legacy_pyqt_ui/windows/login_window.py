"""
Login Window for DataMind.
Handles user authentication form with email/password, validation, and show/hide password toggle.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit,
    QPushButton, QLabel, QFrame, QSizePolicy
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from core.auth_service import AuthService
from database.connection import init_db


class LoginWindow(QWidget):
    login_successful = Signal()
    go_to_signup = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("login_window")
        init_db()
        self._auth_service = AuthService()
        self._build_ui()

    def _build_ui(self):
        # Outer layout - full screen centering
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Left branding panel
        left_panel = QFrame()
        left_panel.setObjectName("card")
        left_panel.setMinimumWidth(420)
        left_panel.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        left_panel.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #1E3A5F, stop:1 #0F172A);
                border: none;
            }
        """)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        left_layout.setSpacing(16)

        logo_lbl = QLabel("🧠")
        logo_lbl.setFont(QFont("Segoe UI", 56))
        logo_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_lbl.setStyleSheet("background: transparent; color: white;")

        brand_lbl = QLabel("DataMind")
        brand_lbl.setFont(QFont("Segoe UI", 32, QFont.Weight.Bold))
        brand_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand_lbl.setStyleSheet("background: transparent; color: #F8FAFC; letter-spacing: 2px;")

        tagline_lbl = QLabel("AI-Powered Educational\nData Analysis Tutor")
        tagline_lbl.setFont(QFont("Segoe UI", 13))
        tagline_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tagline_lbl.setStyleSheet("background: transparent; color: #94A3B8; line-height: 1.6;")

        # Autonomy dial badge preview
        badges_widget = QWidget()
        badges_widget.setStyleSheet("background: transparent;")
        badges_layout = QHBoxLayout(badges_widget)
        badges_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badges_layout.setSpacing(8)
        for level_text, color in [("Level 1", "#10B981"), ("Level 2", "#F59E0B"), ("Level 3", "#3B82F6")]:
            badge = QLabel(level_text)
            badge.setStyleSheet(
                f"background-color: {color}22; color: {color}; border: 1px solid {color};"
                f"border-radius: 12px; padding: 4px 12px; font-size: 12px; font-weight: 600;"
            )
            badges_layout.addWidget(badge)

        left_layout.addWidget(logo_lbl)
        left_layout.addWidget(brand_lbl)
        left_layout.addWidget(tagline_lbl)
        left_layout.addSpacing(20)
        left_layout.addWidget(badges_widget)

        # Right login form panel
        right_panel = QFrame()
        right_panel.setFixedWidth(480)
        right_panel.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)

        right_layout = QVBoxLayout(right_panel)
        right_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right_layout.setContentsMargins(60, 60, 60, 60)
        right_layout.setSpacing(0)

        # Form card
        form_card = QFrame()
        form_card.setObjectName("card")
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(40, 40, 40, 40)
        form_layout.setSpacing(0)

        # Heading
        title = QLabel("Welcome Back")
        title.setFont(QFont("Segoe UI", 24, QFont.Weight.Bold))
        title.setObjectName("heading")
        subtitle = QLabel("Sign in to your DataMind account")
        subtitle.setObjectName("muted")
        subtitle.setFont(QFont("Segoe UI", 13))

        form_layout.addWidget(title)
        form_layout.addSpacing(4)
        form_layout.addWidget(subtitle)
        form_layout.addSpacing(28)

        # Email field
        email_label = QLabel("Email Address")
        email_label.setObjectName("subheading")
        email_label.setFont(QFont("Segoe UI", 12, QFont.Weight.DemiBold))
        self._email_input = QLineEdit()
        self._email_input.setPlaceholderText("your@email.com")
        self._email_input.setObjectName("email_input")
        self._email_input.setMinimumHeight(44)

        form_layout.addWidget(email_label)
        form_layout.addSpacing(6)
        form_layout.addWidget(self._email_input)
        form_layout.addSpacing(16)

        # Password field with show/hide toggle
        pass_label = QLabel("Password")
        pass_label.setObjectName("subheading")
        pass_label.setFont(QFont("Segoe UI", 12, QFont.Weight.DemiBold))

        pass_row = QHBoxLayout()
        pass_row.setSpacing(0)
        self._password_input = QLineEdit()
        self._password_input.setPlaceholderText("Enter password")
        self._password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._password_input.setObjectName("password_input")
        self._password_input.setMinimumHeight(44)

        self._show_pass_btn = QPushButton("👁")
        self._show_pass_btn.setObjectName("secondary_btn")
        self._show_pass_btn.setFixedSize(44, 44)
        self._show_pass_btn.setCheckable(True)
        self._show_pass_btn.setToolTip("Show/hide password")
        self._show_pass_btn.clicked.connect(self._toggle_password_visibility)
        self._show_pass_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        pass_row.addWidget(self._password_input)
        pass_row.addSpacing(6)
        pass_row.addWidget(self._show_pass_btn)

        form_layout.addWidget(pass_label)
        form_layout.addSpacing(6)
        form_layout.addLayout(pass_row)
        form_layout.addSpacing(12)

        # Error / success message label
        self._msg_label = QLabel("")
        self._msg_label.setObjectName("error_label")
        self._msg_label.setWordWrap(True)
        self._msg_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._msg_label.setMinimumHeight(20)
        form_layout.addWidget(self._msg_label)
        form_layout.addSpacing(16)

        # Login button
        self._login_btn = QPushButton("Sign In")
        self._login_btn.setMinimumHeight(48)
        self._login_btn.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        self._login_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._login_btn.clicked.connect(self._on_login)
        self._password_input.returnPressed.connect(self._on_login)
        form_layout.addWidget(self._login_btn)
        form_layout.addSpacing(20)

        # Signup link
        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setObjectName("card")
        form_layout.addWidget(divider)
        form_layout.addSpacing(16)

        signup_row = QHBoxLayout()
        signup_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        signup_lbl = QLabel("Don't have an account?")
        signup_lbl.setObjectName("muted")
        signup_btn = QPushButton("Create Account")
        signup_btn.setObjectName("link_btn")
        signup_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        signup_btn.clicked.connect(self.go_to_signup.emit)
        signup_row.addWidget(signup_lbl)
        signup_row.addWidget(signup_btn)
        form_layout.addLayout(signup_row)

        right_layout.addWidget(form_card)

        outer.addWidget(left_panel)
        outer.addWidget(right_panel)

    def _toggle_password_visibility(self, checked: bool):
        mode = QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
        self._password_input.setEchoMode(mode)
        self._show_pass_btn.setText("🙈" if checked else "👁")

    def _show_message(self, message: str, is_error: bool = True):
        self._msg_label.setObjectName("error_label" if is_error else "success_label")
        self._msg_label.setText(message)
        self._msg_label.style().unpolish(self._msg_label)
        self._msg_label.style().polish(self._msg_label)

    def _on_login(self):
        email = self._email_input.text().strip()
        password = self._password_input.text()

        if not email or not password:
            self._show_message("Please enter your email and password.")
            return

        self._login_btn.setText("Signing in...")
        self._login_btn.setEnabled(False)

        success, message, user = self._auth_service.login(email, password)

        self._login_btn.setText("Sign In")
        self._login_btn.setEnabled(True)

        if success:
            self._show_message("Login successful!", is_error=False)
            self._password_input.clear()
            self._msg_label.setText("")
            self.login_successful.emit()
        else:
            self._show_message(message)

    def clear_form(self):
        """Reset fields (called when returning from main app)."""
        self._email_input.clear()
        self._password_input.clear()
        self._msg_label.setText("")
