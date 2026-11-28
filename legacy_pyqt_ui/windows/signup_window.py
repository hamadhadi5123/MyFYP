"""
Signup Window for DataMind.
Handles new user registration with real-time validation and secure PBKDF2 hashing.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit,
    QPushButton, QLabel, QFrame, QSizePolicy
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from core.auth_service import AuthService


class SignupWindow(QWidget):
    signup_successful = Signal()
    go_to_login = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("signup_window")
        self._auth_service = AuthService()
        self._build_ui()

    def _build_ui(self):
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Left branding panel
        left_panel = QFrame()
        left_panel.setMinimumWidth(380)
        left_panel.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        left_panel.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0D3349, stop:0.5 #14532D, stop:1 #0F172A);
                border: none;
            }
        """)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        left_layout.setSpacing(16)

        logo = QLabel("📊")
        logo.setFont(QFont("Segoe UI", 56))
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setStyleSheet("background: transparent; color: white;")

        brand = QLabel("Join DataMind")
        brand.setFont(QFont("Segoe UI", 28, QFont.Weight.Bold))
        brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand.setStyleSheet("background: transparent; color: #F8FAFC;")

        tagline = QLabel("Start your data analysis journey\nwith AI-guided learning")
        tagline.setFont(QFont("Segoe UI", 13))
        tagline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tagline.setStyleSheet("background: transparent; color: #94A3B8;")

        # Feature highlights
        features = ["📁  Upload Datasets", "🔬  Run Analysis", "📈  Create Visualizations", "🤖  AI Tutor with Autonomy Dial"]
        for feature in features:
            feat_lbl = QLabel(feature)
            feat_lbl.setFont(QFont("Segoe UI", 12))
            feat_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            feat_lbl.setStyleSheet("background: transparent; color: #CBD5E1;")
            left_layout.addWidget(feat_lbl) if feature == features[0] else None

        left_layout.addWidget(logo)
        left_layout.addWidget(brand)
        left_layout.addWidget(tagline)
        left_layout.addSpacing(20)
        for feature in features:
            fl = QLabel(feature)
            fl.setFont(QFont("Segoe UI", 12))
            fl.setAlignment(Qt.AlignmentFlag.AlignLeft)
            fl.setContentsMargins(80, 0, 0, 0)
            fl.setStyleSheet("background: transparent; color: #CBD5E1;")
            left_layout.addWidget(fl)

        # Right form panel
        right_panel = QFrame()
        right_panel.setFixedWidth(500)
        right_layout = QVBoxLayout(right_panel)
        right_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right_layout.setContentsMargins(50, 40, 50, 40)

        form_card = QFrame()
        form_card.setObjectName("card")
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(36, 36, 36, 36)
        form_layout.setSpacing(0)

        title = QLabel("Create Account")
        title.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        title.setObjectName("heading")
        subtitle = QLabel("Fill in your details to get started")
        subtitle.setObjectName("muted")

        form_layout.addWidget(title)
        form_layout.addSpacing(4)
        form_layout.addWidget(subtitle)
        form_layout.addSpacing(24)

        # Full Name
        form_layout.addWidget(self._make_label("Full Name"))
        form_layout.addSpacing(5)
        self._name_input = QLineEdit()
        self._name_input.setPlaceholderText("e.g. Muhammad Hamad Asghar")
        self._name_input.setMinimumHeight(42)
        form_layout.addWidget(self._name_input)
        form_layout.addSpacing(12)

        # Email
        form_layout.addWidget(self._make_label("Email Address"))
        form_layout.addSpacing(5)
        self._email_input = QLineEdit()
        self._email_input.setPlaceholderText("your@email.com")
        self._email_input.setMinimumHeight(42)
        form_layout.addWidget(self._email_input)
        form_layout.addSpacing(12)

        # Password
        form_layout.addWidget(self._make_label("Password"))
        form_layout.addSpacing(5)
        pass_row = QHBoxLayout()
        self._pass_input = QLineEdit()
        self._pass_input.setPlaceholderText("Min 8 chars, uppercase, number")
        self._pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._pass_input.setMinimumHeight(42)
        self._toggle_pass = QPushButton("👁")
        self._toggle_pass.setObjectName("secondary_btn")
        self._toggle_pass.setFixedSize(42, 42)
        self._toggle_pass.setCheckable(True)
        self._toggle_pass.clicked.connect(lambda c: self._pass_input.setEchoMode(
            QLineEdit.EchoMode.Normal if c else QLineEdit.EchoMode.Password))
        self._toggle_pass.setCursor(Qt.CursorShape.PointingHandCursor)
        pass_row.addWidget(self._pass_input)
        pass_row.addSpacing(6)
        pass_row.addWidget(self._toggle_pass)
        form_layout.addLayout(pass_row)

        # Password strength hint
        self._pass_hint = QLabel("Must contain uppercase, lowercase, and a number")
        self._pass_hint.setObjectName("muted")
        form_layout.addSpacing(4)
        form_layout.addWidget(self._pass_hint)
        form_layout.addSpacing(12)

        # Confirm Password
        form_layout.addWidget(self._make_label("Confirm Password"))
        form_layout.addSpacing(5)
        self._confirm_input = QLineEdit()
        self._confirm_input.setPlaceholderText("Re-enter your password")
        self._confirm_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._confirm_input.setMinimumHeight(42)
        form_layout.addWidget(self._confirm_input)
        form_layout.addSpacing(14)

        # Status message
        self._msg_label = QLabel("")
        self._msg_label.setObjectName("error_label")
        self._msg_label.setWordWrap(True)
        self._msg_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        form_layout.addWidget(self._msg_label)
        form_layout.addSpacing(12)

        # Create account button
        self._create_btn = QPushButton("Create Account")
        self._create_btn.setMinimumHeight(48)
        self._create_btn.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        self._create_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._create_btn.clicked.connect(self._on_signup)
        self._confirm_input.returnPressed.connect(self._on_signup)
        form_layout.addWidget(self._create_btn)
        form_layout.addSpacing(16)

        # Login link
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setObjectName("card")
        form_layout.addWidget(sep)
        form_layout.addSpacing(12)

        login_row = QHBoxLayout()
        login_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        login_lbl = QLabel("Already have an account?")
        login_lbl.setObjectName("muted")
        login_btn = QPushButton("Sign In")
        login_btn.setObjectName("link_btn")
        login_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        login_btn.clicked.connect(self.go_to_login.emit)
        login_row.addWidget(login_lbl)
        login_row.addWidget(login_btn)
        form_layout.addLayout(login_row)

        right_layout.addWidget(form_card)
        outer.addWidget(left_panel)
        outer.addWidget(right_panel)

    def _make_label(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setObjectName("subheading")
        lbl.setFont(QFont("Segoe UI", 12, QFont.Weight.DemiBold))
        return lbl

    def _show_message(self, message: str, is_error: bool = True):
        self._msg_label.setObjectName("error_label" if is_error else "success_label")
        self._msg_label.setText(message)
        self._msg_label.style().unpolish(self._msg_label)
        self._msg_label.style().polish(self._msg_label)

    def _on_signup(self):
        name = self._name_input.text().strip()
        email = self._email_input.text().strip()
        password = self._pass_input.text()
        confirm = self._confirm_input.text()

        self._create_btn.setText("Creating account...")
        self._create_btn.setEnabled(False)

        success, message, user_id = self._auth_service.register(name, email, password, confirm)

        self._create_btn.setText("Create Account")
        self._create_btn.setEnabled(True)

        if success:
            self._show_message("Account created successfully! Please sign in.", is_error=False)
            self._clear_form()
            import time; time.sleep(0.3)
            self.signup_successful.emit()
        else:
            self._show_message(message)

    def _clear_form(self):
        self._name_input.clear()
        self._email_input.clear()
        self._pass_input.clear()
        self._confirm_input.clear()
        self._msg_label.setText("")
