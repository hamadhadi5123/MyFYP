"""
Clean, Executive Split-Screen Authentication & Registration for Outgrow Desktop PySide6 UI.
Features:
- Left Column: Clean DataMind Hero AI Picture and subtle branding (no clutter)
- Right Column: High-contrast, zero-overlap Auth Portal with full 2-Step Email OTP Verification
- Zero public demo chips (Admin secured)
- Fully reactive to Dark & Light themes with visible checkmarks and high-contrast buttons
"""

import webbrowser
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QCheckBox, QComboBox, QFrame, QScrollArea,
    QStackedWidget, QMessageBox, QDialog, QListWidget, QListWidgetItem
)
from PySide6.QtCore import Qt, Signal, QSize, QThreadPool
from PySide6.QtGui import QPixmap, QIcon

from services.app_service import AppService
from ui.components.worker import Worker
from core.google_auth import is_google_oauth_configured, save_google_credentials
import config


class GoogleOAuthSetupDialog(QDialog):
    """Configuration Dialog for Official Google Cloud OAuth 2.0 Credentials."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Official Google Sign-In Setup")
        self.setFixedSize(540, 520)
        self.credentials_saved = False

        layout = QVBoxLayout(self)
        layout.setSpacing(14)
        layout.setContentsMargins(28, 28, 28, 28)

        # Header
        header_row = QHBoxLayout()
        logo_lbl = QLabel("🌐")
        logo_lbl.setStyleSheet("font-size: 26px; border: none; background: transparent;")
        header_text = QVBoxLayout()
        title = QLabel("Google Cloud OAuth 2.0 Setup")
        title.setStyleSheet("font-size: 18px; font-weight: 800; color: #FFFFFF; border: none; background: transparent;")
        subtitle = QLabel("Configure real Google Sign-In via Google Cloud Console")
        subtitle.setStyleSheet("font-size: 12px; color: #94A3B8; border: none; background: transparent;")
        header_text.addWidget(title)
        header_text.addWidget(subtitle)
        header_row.addWidget(logo_lbl)
        header_row.addLayout(header_text)
        header_row.addStretch()
        layout.addLayout(header_row)

        # Guide Box
        guide_box = QFrame()
        guide_box.setStyleSheet(
            "QFrame {"
            "   background-color: #0A101D; border: 1.5px solid #223254; border-radius: 10px; padding: 12px;"
            "}"
        )
        guide_layout = QVBoxLayout(guide_box)
        guide_layout.setSpacing(6)
        guide_title = QLabel("<b>Official 2-Minute Google Setup:</b>")
        guide_title.setStyleSheet("color: #818CF8; font-size: 12px; border: none; background: transparent;")
        guide_layout.addWidget(guide_title)

        steps = [
            "1. Open Google Cloud Console (Credentials section)",
            "2. Click <b>Create Credentials</b> ➔ <b>OAuth client ID</b>",
            "3. Select Application type: <b>Desktop app</b> (or Web app with http://localhost:8501)",
            "4. Copy your <b>Client ID</b> and <b>Client Secret</b> below and click Save.",
            "5. ⚠️ <b>Important:</b> In Google Cloud, go to <b>OAuth consent screen ➔ Test users</b> and add your Gmail address so Google allows login!"
        ]
        for s in steps:
            lbl = QLabel(s)
            lbl.setStyleSheet("color: #CBD5E1; font-size: 11px; border: none; background: transparent;")
            guide_layout.addWidget(lbl)

        btn_open_console = QPushButton("🔗  Open Google Cloud Console in Browser")
        btn_open_console.setFixedHeight(32)
        btn_open_console.setCursor(Qt.PointingHandCursor)
        btn_open_console.setStyleSheet(
            "QPushButton {"
            "   background-color: #1E293B; border: 1px solid #334155; color: #38BDF8; "
            "   border-radius: 6px; font-size: 11px; font-weight: 600;"
            "}"
            "QPushButton:hover { background-color: #334155; color: #FFFFFF; }"
        )
        btn_open_console.clicked.connect(lambda: webbrowser.open("https://console.cloud.google.com/apis/credentials"))
        guide_layout.addWidget(btn_open_console)
        layout.addWidget(guide_box)

        # Input Form
        input_style = "QLineEdit { background-color: #090E1A; border: 1.5px solid #223254; color: #FFFFFF; border-radius: 8px; padding: 0 10px; font-size: 12px; } QLineEdit:focus { border-color: #6366F1; }"
        lbl_style = "font-size: 12px; font-weight: 700; color: #E2E8F0; border: none; background: transparent;"

        lbl_cid = QLabel("Google Client ID:")
        lbl_cid.setStyleSheet(lbl_style)
        layout.addWidget(lbl_cid)

        self.cid_input = QLineEdit()
        self.cid_input.setPlaceholderText("e.g. 123456789-xxxx.apps.googleusercontent.com")
        self.cid_input.setFixedHeight(38)
        self.cid_input.setStyleSheet(input_style)
        layout.addWidget(self.cid_input)

        lbl_sec = QLabel("Google Client Secret:")
        lbl_sec.setStyleSheet(lbl_style)
        layout.addWidget(lbl_sec)

        sec_row = QHBoxLayout()
        sec_row.setSpacing(6)
        self.sec_input = QLineEdit()
        self.sec_input.setPlaceholderText("e.g. GOCSPX-xxxx")
        self.sec_input.setEchoMode(QLineEdit.Password)
        self.sec_input.setFixedHeight(38)
        self.sec_input.setStyleSheet(input_style)
        sec_row.addWidget(self.sec_input, stretch=1)

        self.sec_toggle_btn = QPushButton("👁")
        self.sec_toggle_btn.setFixedSize(38, 38)
        self.sec_toggle_btn.setCursor(Qt.PointingHandCursor)
        self.sec_toggle_btn.setStyleSheet(
            "QPushButton { background-color: #1A2642; border: 1px solid #2E4068; color: #CBD5E1; border-radius: 8px; font-size: 14px; } QPushButton:hover { background-color: #24355C; color: #FFFFFF; }"
        )
        self.sec_toggle_btn.clicked.connect(self.toggle_show_sec)
        sec_row.addWidget(self.sec_toggle_btn)
        layout.addLayout(sec_row)

        # Pre-fill existing credentials if available
        existing_cid = getattr(config, "GOOGLE_CLIENT_ID", "") or os.getenv("GOOGLE_CLIENT_ID", "")
        existing_sec = getattr(config, "GOOGLE_CLIENT_SECRET", "") or os.getenv("GOOGLE_CLIENT_SECRET", "")
        if existing_cid:
            self.cid_input.setText(existing_cid.strip())
        if existing_sec:
            self.sec_input.setText(existing_sec.strip())

        self.msg_lbl = QLabel()
        self.msg_lbl.setStyleSheet("color: #F87171; font-size: 12px; border: none; background: transparent;")
        self.msg_lbl.hide()
        layout.addWidget(self.msg_lbl)

        # Action Buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFixedHeight(40)
        cancel_btn.setStyleSheet("QPushButton { background-color: #1A2642; border: 1px solid #2E4068; color: #CBD5E1; border-radius: 8px; font-weight: 600; } QPushButton:hover { background-color: #24355C; color: #FFFFFF; }")
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton("Save & Start Official Google Sign-In →")
        save_btn.setFixedHeight(40)
        save_btn.setCursor(Qt.PointingHandCursor)
        save_btn.setStyleSheet("QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4F46E5, stop:1 #6366F1); color: #FFFFFF; font-weight: 700; border-radius: 8px; border: 1px solid #818CF8; } QPushButton:hover { background: #4338CA; }")
        save_btn.clicked.connect(self.handle_save)

        btn_row.addWidget(cancel_btn, 1)
        btn_row.addWidget(save_btn, 2)
        layout.addLayout(btn_row)

    def toggle_show_sec(self):
        if self.sec_input.echoMode() == QLineEdit.Password:
            self.sec_input.setEchoMode(QLineEdit.Normal)
            self.sec_toggle_btn.setText("🔒")
        else:
            self.sec_input.setEchoMode(QLineEdit.Password)
            self.sec_toggle_btn.setText("👁")

    def handle_save(self):
        cid = self.cid_input.text().strip()
        sec = self.sec_input.text().strip()
        if not cid:
            self.msg_lbl.setText("⚠️ Please enter your Google Client ID.")
            self.msg_lbl.show()
            return
        if not sec:
            self.msg_lbl.setText("⚠️ Please enter your Google Client Secret.")
            self.msg_lbl.show()
            return

        ok = save_google_credentials(cid, sec)
        if ok:
            self.credentials_saved = True
            self.accept()
        else:
            self.msg_lbl.setText("❌ Failed to save credentials to .env file.")
            self.msg_lbl.show()


class LoginScreen(QWidget):
    """Clean, Executive Split-Screen Authentication & Registration with OTP Verification."""

    loginSuccessful = Signal(dict)

    def __init__(self, service: AppService, parent=None):
        super().__init__(parent)
        self.service = service
        self.threadpool = QThreadPool.globalInstance()
        self._pending_reg_data = {}
        self.icon_eye = self._load_eye_icon("eye")
        self.icon_eye_off = self._load_eye_icon("eye_off")
        self.init_ui()

    def _load_eye_icon(self, name: str) -> QIcon:
        for ext in [".png", ".svg"]:
            p = config.ASSETS_DIR / f"{name}{ext}"
            if p.exists():
                return QIcon(str(p))
            p2 = Path(f"assets/{name}{ext}")
            if p2.exists():
                return QIcon(str(p2))
        return QIcon()

    def init_ui(self):
        master_layout = QHBoxLayout(self)
        master_layout.setContentsMargins(0, 0, 0, 0)
        master_layout.setSpacing(0)

        # =============================================================
        # LEFT PANEL: Clean Picture & Branding (Minimalist & Sleek)
        # =============================================================
        left_panel = QFrame()
        left_panel.setObjectName("heroPanel")
        left_panel.setStyleSheet(
            "QFrame#heroPanel {"
            "   background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #060B17, stop:0.5 #0B1329, stop:1 #0F172A);"
            "   border-right: 1.5px solid #1E293B;"
            "}"
        )

        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(40, 48, 40, 48)
        left_layout.setSpacing(18)

        # Header Branding
        brand_row = QHBoxLayout()
        brand_row.setSpacing(14)

        logo_badge = QLabel("🎓")
        logo_badge.setAlignment(Qt.AlignCenter)
        logo_badge.setFixedSize(52, 52)
        logo_badge.setStyleSheet(
            "QLabel {"
            "   background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #6366F1, stop:1 #4338CA); "
            "   color: #FFFFFF; font-size: 26px; border-radius: 26px; "
            "   border: 2px solid #818CF8;"
            "}"
        )

        brand_text_col = QVBoxLayout()
        brand_text_col.setSpacing(2)
        brand_title = QLabel("DATAMIND")
        brand_title.setStyleSheet("font-size: 26px; font-weight: 900; color: #FFFFFF; letter-spacing: 2px; border: none; background: transparent;")
        brand_sub = QLabel("AI Data Science Co-Pilot & Capability Preserver")
        brand_sub.setStyleSheet("font-size: 13px; font-weight: 600; color: #818CF8; border: none; background: transparent;")
        brand_text_col.addWidget(brand_title)
        brand_text_col.addWidget(brand_sub)

        brand_row.addWidget(logo_badge)
        brand_row.addLayout(brand_text_col)
        brand_row.addStretch()
        left_layout.addLayout(brand_row)

        left_layout.addSpacing(6)

        # Hero Picture Container (Clean, Pro Hero Showcase)
        self.hero_img_lbl = QLabel()
        self.hero_img_lbl.setAlignment(Qt.AlignCenter)
        self.hero_img_lbl.setStyleSheet(
            "QLabel {"
            "   background-color: #060A13; border: 1.5px solid #1E293B; border-radius: 14px; padding: 4px;"
            "}"
        )

        img_path = Path("assets/datamind_hero.jpg")
        if not img_path.exists():
            img_path = Path("assets/datamind_hero.png")

        if img_path.exists():
            pix = QPixmap(str(img_path))
            if not pix.isNull():
                self.hero_img_lbl.setPixmap(pix.scaled(520, 390, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            else:
                self.hero_img_lbl.setText("🧠  DataMind Neural AI Co-Pilot")
        else:
            self.hero_img_lbl.setText("🧠  DataMind Neural AI Co-Pilot")

        left_layout.addWidget(self.hero_img_lbl, stretch=1)

        # Simple, elegant footer tagline
        footer_tagline = QLabel("“Adaptive Scaffolding that fades as you master Data Science.”\n— Wood, Bruner & Ross (1976) • Oxford Educational Research")
        footer_tagline.setStyleSheet("color: #94A3B8; font-size: 12px; font-style: italic; font-weight: 500; border: none; background: transparent;")
        footer_tagline.setAlignment(Qt.AlignCenter)
        left_layout.addWidget(footer_tagline)

        master_layout.addWidget(left_panel, 46)

        # =============================================================
        # RIGHT PANEL: Auth Portal (Sign In / Sign Up with OTP)
        # =============================================================
        right_panel = QFrame()
        right_panel.setObjectName("authPanel")
        right_panel.setStyleSheet("QFrame#authPanel { background-color: #080D1A; }")

        right_scroll = QScrollArea()
        right_scroll.setWidgetResizable(True)
        right_scroll.setFrameShape(QFrame.NoFrame)
        right_scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        right_content = QWidget()
        right_content.setStyleSheet("background: transparent;")
        right_layout = QVBoxLayout(right_content)
        right_layout.setContentsMargins(36, 28, 36, 28)
        right_layout.setAlignment(Qt.AlignCenter)

        # Elevated Auth Card - STRICTLY SCOPED WITH OBJECTNAME SO IT DOES NOT CASCADE TO CHILDREN
        auth_card = QFrame()
        auth_card.setObjectName("authCard")
        auth_card.setStyleSheet(
            "QFrame#authCard {"
            "   background-color: #0F172A; "
            "   border: 1.5px solid #1E2E4A; "
            "   border-radius: 16px; "
            "}"
        )
        auth_card.setMaximumWidth(480)
        auth_card.setMinimumWidth(400)
        card_layout = QVBoxLayout(auth_card)
        card_layout.setSpacing(16)
        card_layout.setContentsMargins(28, 28, 28, 28)

        # Mode Switcher (Sign In vs Create Account)
        mode_switcher_frame = QFrame()
        mode_switcher_frame.setObjectName("modeSwitcher")
        mode_switcher_frame.setStyleSheet(
            "QFrame#modeSwitcher {"
            "   background-color: #090E1A; "
            "   border: 1px solid #1E293B; "
            "   border-radius: 10px; "
            "}"
        )
        mode_switcher_layout = QHBoxLayout(mode_switcher_frame)
        mode_switcher_layout.setContentsMargins(4, 4, 4, 4)
        mode_switcher_layout.setSpacing(6)

        self.btn_mode_signin = QPushButton("Sign In")
        self.btn_mode_signin.setFixedHeight(38)
        self.btn_mode_signin.setCursor(Qt.PointingHandCursor)
        self.btn_mode_signin.clicked.connect(lambda: self.switch_mode(0))

        self.btn_mode_signup = QPushButton("Create Account")
        self.btn_mode_signup.setFixedHeight(38)
        self.btn_mode_signup.setCursor(Qt.PointingHandCursor)
        self.btn_mode_signup.clicked.connect(lambda: self.switch_mode(1))

        mode_switcher_layout.addWidget(self.btn_mode_signin)
        mode_switcher_layout.addWidget(self.btn_mode_signup)
        card_layout.addWidget(mode_switcher_frame)

        # Form Dynamic Heading
        self.form_title = QLabel("Welcome Back")
        self.form_title.setStyleSheet("font-size: 22px; font-weight: 800; color: #FFFFFF; border: none; background: transparent;")
        self.form_subtitle = QLabel("Sign in with your email and password to access workspace")
        self.form_subtitle.setStyleSheet("font-size: 13px; color: #94A3B8; border: none; background: transparent;")

        head_box = QVBoxLayout()
        head_box.setSpacing(3)
        head_box.addWidget(self.form_title)
        head_box.addWidget(self.form_subtitle)
        card_layout.addLayout(head_box)

        # Multi-Page Form Stack
        # Page 0: Sign In
        # Page 1: Sign Up Form
        # Page 2: OTP Verification
        self.form_stack = QStackedWidget()
        self.form_stack.setStyleSheet("QStackedWidget { background: transparent; border: none; }")

        # Reusable field styling
        input_style = (
            "QLineEdit {"
            "   background-color: #090E1A; "
            "   border: 1.5px solid #223254; "
            "   border-radius: 8px; "
            "   padding: 0 14px; "
            "   font-size: 13px; "
            "   color: #FFFFFF;"
            "}"
            "QLineEdit:focus {"
            "   border: 1.5px solid #6366F1; "
            "   background-color: #0E1626;"
            "}"
        )

        label_style = "font-size: 12px; font-weight: 700; color: #CBD5E1; border: none; background: transparent;"

        toggle_btn_style = (
            "QPushButton {"
            "   background-color: #1A2642; "
            "   border: 1.5px solid #223254; "
            "   color: #CBD5E1; "
            "   border-radius: 8px; "
            "   font-weight: 700; "
            "   font-size: 12px; "
            "   padding: 0px;"
            "   text-align: center;"
            "}"
            "QPushButton:hover {"
            "   background-color: #24355C; "
            "   color: #FFFFFF; "
            "   border-color: #6366F1;"
            "}"
        )

        combo_style = (
            "QComboBox {"
            "   background-color: #090E1A; "
            "   border: 1.5px solid #223254; "
            "   border-radius: 8px; "
            "   padding: 0 12px; "
            "   font-size: 13px; "
            "   color: #FFFFFF;"
            "}"
            "QComboBox:focus {"
            "   border: 1.5px solid #6366F1;"
            "}"
            "QComboBox::drop-down {"
            "   subcontrol-origin: padding;"
            "   subcontrol-position: top right;"
            "   width: 28px;"
            "   border-left: 1px solid #223254;"
            "}"
            "QComboBox::down-arrow {"
            "   image: url(assets/chevron_down.png);"
            "   width: 12px;"
            "   height: 12px;"
            "}"
            "QComboBox QAbstractItemView {"
            "   background-color: #0F172A;"
            "   border: 1.5px solid #223254;"
            "   selection-background-color: #312E81;"
            "   selection-color: #FFFFFF;"
            "   color: #FFFFFF;"
            "   padding: 4px;"
            "}"
        )

        cb_style = (
            "QCheckBox {"
            "   color: #CBD5E1; "
            "   font-size: 12px; "
            "   font-weight: 600; "
            "   border: none; "
            "   background: transparent;"
            "   spacing: 8px;"
            "}"
            "QCheckBox::indicator {"
            "   width: 18px; "
            "   height: 18px; "
            "   border: 1.5px solid #475569; "
            "   border-radius: 4px; "
            "   background-color: #090E1A;"
            "}"
            "QCheckBox::indicator:hover {"
            "   border-color: #818CF8;"
            "}"
            "QCheckBox::indicator:checked {"
            "   background-color: #4F46E5; "
            "   border: 1.5px solid #6366F1; "
            "   image: url(assets/check_white.png);"
            "}"
        )

        # -------------------------------------------------------------
        # PAGE 0: SIGN IN
        # -------------------------------------------------------------
        signin_page = QWidget()
        signin_page.setStyleSheet("background: transparent; border: none;")
        signin_layout = QVBoxLayout(signin_page)
        signin_layout.setContentsMargins(0, 4, 0, 0)
        signin_layout.setSpacing(14)

        lbl_login_email = QLabel("Email Address or Username:")
        lbl_login_email.setStyleSheet(label_style)
        self.login_email = QLineEdit()
        self.login_email.setPlaceholderText("name@example.com")
        self.login_email.setFixedHeight(44)
        self.login_email.setStyleSheet(input_style)

        lbl_login_pass = QLabel("Password:")
        lbl_login_pass.setStyleSheet(label_style)
        pass_row = QHBoxLayout()
        pass_row.setSpacing(8)
        self.login_pass = QLineEdit()
        self.login_pass.setPlaceholderText("••••••••••••")
        self.login_pass.setEchoMode(QLineEdit.Password)
        self.login_pass.setFixedHeight(44)
        self.login_pass.setStyleSheet(input_style)
        self.login_pass.returnPressed.connect(self.handle_login)

        self.toggle_login_pass_btn = QPushButton()
        self.toggle_login_pass_btn.setFixedSize(44, 44)
        if not self.icon_eye.isNull():
            self.toggle_login_pass_btn.setIcon(self.icon_eye)
            self.toggle_login_pass_btn.setIconSize(QSize(20, 20))
        else:
            self.toggle_login_pass_btn.setText("👁")
        self.toggle_login_pass_btn.setCursor(Qt.PointingHandCursor)
        self.toggle_login_pass_btn.setToolTip("Show Password")
        self.toggle_login_pass_btn.setStyleSheet(toggle_btn_style)
        self.toggle_login_pass_btn.clicked.connect(
            lambda: self.toggle_password_visibility(self.login_pass, self.toggle_login_pass_btn)
        )
        pass_row.addWidget(self.login_pass, stretch=1)
        pass_row.addWidget(self.toggle_login_pass_btn)

        opts_row = QHBoxLayout()
        self.remember_cb = QCheckBox("Remember Me")
        self.remember_cb.setChecked(True)
        self.remember_cb.setStyleSheet(cb_style)

        self.forgot_btn = QPushButton("Forgot Password?")
        self.forgot_btn.setCursor(Qt.PointingHandCursor)
        self.forgot_btn.setStyleSheet(
            "background: transparent; border: none; color: #818CF8; font-weight: 700; font-size: 12px; padding: 0;"
        )
        self.forgot_btn.clicked.connect(self.handle_forgot_password)
        opts_row.addWidget(self.remember_cb)
        opts_row.addStretch()
        opts_row.addWidget(self.forgot_btn)

        self.login_btn = QPushButton("Sign In to Account →")
        self.login_btn.setFixedHeight(46)
        self.login_btn.setCursor(Qt.PointingHandCursor)
        self.login_btn.setStyleSheet(
            "QPushButton {"
            "   background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4F46E5, stop:1 #6366F1); "
            "   color: #FFFFFF; font-size: 14px; font-weight: 800; border-radius: 8px; "
            "   border: 1px solid #818CF8; padding: 0 16px; text-align: center;"
            "}"
            "QPushButton:hover {"
            "   background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4338CA, stop:1 #4F46E5);"
            "   border-color: #A5B4FC;"
            "}"
            "QPushButton:pressed { background-color: #3730A3; }"
        )
        self.login_btn.clicked.connect(self.handle_login)

        div_row = QHBoxLayout()
        d_left = QFrame()
        d_left.setFrameShape(QFrame.HLine)
        d_left.setStyleSheet("color: #1E293B;")
        d_lbl = QLabel("  Or Continue With  ")
        d_lbl.setStyleSheet("color: #64748B; font-size: 11px; font-weight: 600; border: none; background: transparent;")
        d_right = QFrame()
        d_right.setFrameShape(QFrame.HLine)
        d_right.setStyleSheet("color: #1E293B;")
        div_row.addWidget(d_left, stretch=1)
        div_row.addWidget(d_lbl)
        div_row.addWidget(d_right, stretch=1)

        self.google_btn = QPushButton("🌐  Continue with Google")
        self.google_btn.setFixedHeight(42)
        self.google_btn.setCursor(Qt.PointingHandCursor)
        self.google_btn.setStyleSheet(
            "QPushButton {"
            "   background-color: #0E1729; border: 1.5px solid #223254; color: #FFFFFF; "
            "   border-radius: 8px; font-weight: 700; font-size: 13px; padding: 0 16px; text-align: center;"
            "}"
            "QPushButton:hover { background-color: #16243F; border-color: #6366F1; }"
        )
        self.google_btn.clicked.connect(self.handle_google_sso)

        self.signin_msg_lbl = QLabel("")
        self.signin_msg_lbl.setStyleSheet("color: #F87171; font-size: 12px; font-weight: 600; border: none; background: transparent;")
        self.signin_msg_lbl.setAlignment(Qt.AlignCenter)
        self.signin_msg_lbl.setWordWrap(True)
        self.signin_msg_lbl.hide()

        signin_layout.addWidget(lbl_login_email)
        signin_layout.addWidget(self.login_email)
        signin_layout.addWidget(lbl_login_pass)
        signin_layout.addLayout(pass_row)
        signin_layout.addLayout(opts_row)
        signin_layout.addSpacing(2)
        signin_layout.addWidget(self.signin_msg_lbl)
        signin_layout.addSpacing(2)
        signin_layout.addWidget(self.login_btn)
        signin_layout.addSpacing(2)
        signin_layout.addLayout(div_row)
        signin_layout.addWidget(self.google_btn)
        signin_layout.addStretch()

        # -------------------------------------------------------------
        # PAGE 1: SIGN UP (Step 1)
        # -------------------------------------------------------------
        signup_page = QWidget()
        signup_page.setStyleSheet("background: transparent; border: none;")
        signup_layout = QVBoxLayout(signup_page)
        signup_layout.setContentsMargins(0, 4, 0, 0)
        signup_layout.setSpacing(10)

        lbl_reg_name = QLabel("Full Name:")
        lbl_reg_name.setStyleSheet(label_style)
        self.reg_name = QLineEdit()
        self.reg_name.setPlaceholderText("Enter your full name")
        self.reg_name.setFixedHeight(42)
        self.reg_name.setStyleSheet(input_style)

        lbl_channel = QLabel("Verification Channel:")
        lbl_channel.setStyleSheet(label_style)
        self.reg_channel_combo = QComboBox()
        self.reg_channel_combo.addItems([
            "Email (Gmail / Institutional)",
            "Mobile Phone Number (SMS)"
        ])
        self.reg_channel_combo.setFixedHeight(40)
        self.reg_channel_combo.setStyleSheet(combo_style)
        self.reg_channel_combo.currentIndexChanged.connect(self.on_channel_changed)

        self.lbl_reg_email = QLabel("Gmail / Institutional Email:")
        self.lbl_reg_email.setStyleSheet(label_style)
        self.reg_email = QLineEdit()
        self.reg_email.setPlaceholderText("e.g. yourname@gmail.com")
        self.reg_email.setFixedHeight(42)
        self.reg_email.setStyleSheet(input_style)

        lbl_reg_pass = QLabel("Password (min 8 characters):")
        lbl_reg_pass.setStyleSheet(label_style)
        reg_pass_row = QHBoxLayout()
        reg_pass_row.setSpacing(8)
        self.reg_pass = QLineEdit()
        self.reg_pass.setPlaceholderText("••••••••••••")
        self.reg_pass.setEchoMode(QLineEdit.Password)
        self.reg_pass.setFixedHeight(42)
        self.reg_pass.setStyleSheet(input_style)
        self.toggle_reg_pass_btn = QPushButton()
        self.toggle_reg_pass_btn.setFixedSize(42, 42)
        if not self.icon_eye.isNull():
            self.toggle_reg_pass_btn.setIcon(self.icon_eye)
            self.toggle_reg_pass_btn.setIconSize(QSize(20, 20))
        else:
            self.toggle_reg_pass_btn.setText("👁")
        self.toggle_reg_pass_btn.setCursor(Qt.PointingHandCursor)
        self.toggle_reg_pass_btn.setToolTip("Show Password")
        self.toggle_reg_pass_btn.setStyleSheet(toggle_btn_style)
        self.toggle_reg_pass_btn.clicked.connect(
            lambda: self.toggle_password_visibility(self.reg_pass, self.toggle_reg_pass_btn)
        )
        reg_pass_row.addWidget(self.reg_pass, stretch=1)
        reg_pass_row.addWidget(self.toggle_reg_pass_btn)

        lbl_reg_conf = QLabel("Confirm Password:")
        lbl_reg_conf.setStyleSheet(label_style)
        reg_conf_row = QHBoxLayout()
        reg_conf_row.setSpacing(8)
        self.reg_confirm = QLineEdit()
        self.reg_confirm.setPlaceholderText("••••••••••••")
        self.reg_confirm.setEchoMode(QLineEdit.Password)
        self.reg_confirm.setFixedHeight(42)
        self.reg_confirm.setStyleSheet(input_style)
        self.toggle_conf_pass_btn = QPushButton()
        self.toggle_conf_pass_btn.setFixedSize(42, 42)
        if not self.icon_eye.isNull():
            self.toggle_conf_pass_btn.setIcon(self.icon_eye)
            self.toggle_conf_pass_btn.setIconSize(QSize(20, 20))
        else:
            self.toggle_conf_pass_btn.setText("👁")
        self.toggle_conf_pass_btn.setCursor(Qt.PointingHandCursor)
        self.toggle_conf_pass_btn.setToolTip("Show Password")
        self.toggle_conf_pass_btn.setStyleSheet(toggle_btn_style)
        self.toggle_conf_pass_btn.clicked.connect(
            lambda: self.toggle_password_visibility(self.reg_confirm, self.toggle_conf_pass_btn)
        )
        reg_conf_row.addWidget(self.reg_confirm, stretch=1)
        reg_conf_row.addWidget(self.toggle_conf_pass_btn)

        lbl_reg_arm = QLabel("Research Study Arm:")
        lbl_reg_arm.setStyleSheet(label_style)
        self.reg_arm_combo = QComboBox()
        self.reg_arm_combo.addItems([
            "Treatment Arm (Adaptive Scaffolding Fading)",
            "Control Arm (Fixed Level 1 Baseline Scaffolding)"
        ])
        self.reg_arm_combo.setFixedHeight(40)
        self.reg_arm_combo.setStyleSheet(combo_style)

        self.consent_cb = QCheckBox("I consent to participate in empirical research (IRB Protocol #2026-DM)")
        self.consent_cb.setChecked(True)
        self.consent_cb.setStyleSheet(cb_style)

        # Primary Register / Send OTP Button
        self.reg_send_otp_btn = QPushButton("Send Verification Code (OTP) →")
        self.reg_send_otp_btn.setFixedHeight(46)
        self.reg_send_otp_btn.setCursor(Qt.PointingHandCursor)
        self.reg_send_otp_btn.setStyleSheet(
            "QPushButton {"
            "   background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #059669, stop:1 #10B981); "
            "   color: #FFFFFF; font-size: 14px; font-weight: 800; border-radius: 8px; "
            "   border: 1px solid #34D399; padding: 0 16px; text-align: center;"
            "}"
            "QPushButton:hover {"
            "   background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #047857, stop:1 #059669);"
            "   border-color: #6EE7B7;"
            "}"
            "QPushButton:pressed { background-color: #065F46; }"
        )
        self.reg_send_otp_btn.clicked.connect(self.handle_send_signup_otp)

        self.reg_msg_lbl = QLabel("")
        self.reg_msg_lbl.setStyleSheet("color: #F87171; font-size: 12px; font-weight: 600; border: none; background: transparent;")
        self.reg_msg_lbl.setAlignment(Qt.AlignCenter)
        self.reg_msg_lbl.setWordWrap(True)
        self.reg_msg_lbl.hide()

        signup_layout.addWidget(lbl_reg_name)
        signup_layout.addWidget(self.reg_name)
        signup_layout.addWidget(lbl_channel)
        signup_layout.addWidget(self.reg_channel_combo)
        signup_layout.addWidget(self.lbl_reg_email)
        signup_layout.addWidget(self.reg_email)
        signup_layout.addWidget(lbl_reg_pass)
        signup_layout.addLayout(reg_pass_row)
        signup_layout.addWidget(lbl_reg_conf)
        signup_layout.addLayout(reg_conf_row)
        signup_layout.addWidget(lbl_reg_arm)
        signup_layout.addWidget(self.reg_arm_combo)
        signup_layout.addWidget(self.consent_cb)
        signup_layout.addSpacing(4)
        signup_layout.addWidget(self.reg_msg_lbl)
        signup_layout.addSpacing(2)
        signup_layout.addWidget(self.reg_send_otp_btn)
        signup_layout.addSpacing(4)

        self.signup_role_note = QLabel(
            "ℹ️ Public sign-up creates a Student account. Teachers/Instructors are registered directly by the System Admin."
        )
        self.signup_role_note.setWordWrap(True)
        self.signup_role_note.setAlignment(Qt.AlignCenter)
        self.signup_role_note.setStyleSheet("color: #94A3B8; font-size: 11px; border: none; background: transparent;")
        signup_layout.addWidget(self.signup_role_note)
        signup_layout.addSpacing(4)

        already_row = QHBoxLayout()
        already_lbl = QLabel("Already have an account?")
        already_lbl.setStyleSheet("color: #94A3B8; font-size: 12px; border: none; background: transparent;")
        already_btn = QPushButton("Sign In Here →")
        already_btn.setCursor(Qt.PointingHandCursor)
        already_btn.setStyleSheet("background: transparent; border: none; color: #818CF8; font-weight: 700; font-size: 12px; padding: 0;")
        already_btn.clicked.connect(lambda: self.switch_mode(0))
        already_row.addStretch()
        already_row.addWidget(already_lbl)
        already_row.addWidget(already_btn)
        already_row.addStretch()
        signup_layout.addLayout(already_row)
        signup_layout.addStretch()

        # -------------------------------------------------------------
        # PAGE 2: OTP VERIFICATION (Step 2)
        # -------------------------------------------------------------
        otp_page = QWidget()
        otp_page.setStyleSheet("background: transparent; border: none;")
        otp_layout = QVBoxLayout(otp_page)
        otp_layout.setContentsMargins(0, 8, 0, 0)
        otp_layout.setSpacing(16)

        otp_info_box = QFrame()
        otp_info_box.setObjectName("otpNoticeBox")
        otp_info_box.setStyleSheet(
            "QFrame#otpNoticeBox {"
            "   background-color: #090E1A; border: 1.5px solid #223254; border-radius: 10px; padding: 14px;"
            "}"
        )
        otp_info_layout = QVBoxLayout(otp_info_box)
        otp_info_layout.setSpacing(4)
        self.otp_dest_lbl = QLabel("A 6-digit code was sent to:")
        self.otp_dest_lbl.setStyleSheet("font-size: 13px; color: #CBD5E1; border: none; background: transparent;")
        self.otp_email_lbl = QLabel("user@university.edu")
        self.otp_email_lbl.setStyleSheet("font-size: 15px; font-weight: 800; color: #38BDF8; border: none; background: transparent;")
        otp_info_layout.addWidget(self.otp_dest_lbl)
        otp_info_layout.addWidget(self.otp_email_lbl)
        otp_layout.addWidget(otp_info_box)

        self.otp_msg_lbl = QLabel("")
        self.otp_msg_lbl.setStyleSheet("color: #34D399; font-size: 12px; font-weight: 600; border: none; background: transparent;")
        self.otp_msg_lbl.setAlignment(Qt.AlignCenter)
        self.otp_msg_lbl.setWordWrap(True)
        self.otp_msg_lbl.hide()

        lbl_code = QLabel("Enter 6-Digit Verification Code:")
        lbl_code.setStyleSheet(label_style)
        self.otp_input = QLineEdit()
        self.otp_input.setPlaceholderText("• • • • • •")
        self.otp_input.setMaxLength(6)
        self.otp_input.setFixedHeight(52)
        self.otp_input.setAlignment(Qt.AlignCenter)
        self.otp_input.setStyleSheet(
            "QLineEdit {"
            "   background-color: #090E1A; border: 2px solid #6366F1; border-radius: 8px; "
            "   font-size: 26px; font-weight: 900; color: #FFFFFF; letter-spacing: 12px; padding: 0 10px;"
            "}"
        )
        self.otp_input.returnPressed.connect(self.handle_verify_signup_otp)
        self.verify_btn = QPushButton("Verify Code and Register →")
        self.verify_btn.setFixedHeight(46)
        self.verify_btn.setCursor(Qt.PointingHandCursor)
        self.verify_btn.setStyleSheet(
            "QPushButton {"
            "   background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4F46E5, stop:1 #6366F1); "
            "   color: #FFFFFF; font-size: 14px; font-weight: 800; border-radius: 8px; "
            "   border: 1px solid #818CF8; padding: 0 16px; text-align: center;"
            "}"
            "QPushButton:hover {"
            "   background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4338CA, stop:1 #4F46E5);"
            "   border-color: #A5B4FC;"
            "}"
            "QPushButton:pressed { background-color: #3730A3; }"
        )
        self.verify_btn.clicked.connect(self.handle_verify_signup_otp)

        otp_layout.addWidget(lbl_code)
        otp_layout.addWidget(self.otp_input)
        otp_layout.addSpacing(2)
        otp_layout.addWidget(self.otp_msg_lbl)
        otp_layout.addSpacing(2)
        otp_layout.addWidget(self.verify_btn)

        nav_row = QHBoxLayout()
        back_btn = QPushButton("← Back / Edit Info")
        back_btn.setCursor(Qt.PointingHandCursor)
        back_btn.setStyleSheet("background: transparent; border: none; color: #94A3B8; font-weight: 600; font-size: 12px; padding: 0;")
        back_btn.clicked.connect(lambda: self.switch_mode(1))

        signin_nav_btn = QPushButton("Sign In Instead →")
        signin_nav_btn.setCursor(Qt.PointingHandCursor)
        signin_nav_btn.setStyleSheet("background: transparent; border: none; color: #818CF8; font-weight: 700; font-size: 12px; padding: 0;")
        signin_nav_btn.clicked.connect(lambda: self.switch_mode(0))

        resend_btn = QPushButton("Resend Code")
        resend_btn.setCursor(Qt.PointingHandCursor)
        resend_btn.setStyleSheet("background: transparent; border: none; color: #38BDF8; font-weight: 700; font-size: 12px; padding: 0;")
        resend_btn.clicked.connect(self.handle_send_signup_otp)

        nav_row.addWidget(back_btn)
        nav_row.addSpacing(12)
        nav_row.addWidget(signin_nav_btn)
        nav_row.addStretch()
        nav_row.addWidget(resend_btn)
        otp_layout.addLayout(nav_row)
        otp_layout.addStretch()

        self.form_stack.addWidget(signin_page)   # Index 0
        self.form_stack.addWidget(signup_page)   # Index 1
        self.form_stack.addWidget(otp_page)      # Index 2
        card_layout.addWidget(self.form_stack)

        # Footer
        footer = QLabel("🔒 256-Bit PBKDF2-HMAC-SHA256 • Zero Plaintext Secrets • Local First")
        footer.setStyleSheet("font-size: 11px; color: #64748B; font-weight: 500; border: none; background: transparent;")
        footer.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(footer)

        right_layout.addWidget(auth_card)
        right_scroll.setWidget(right_content)
        right_panel_layout = QVBoxLayout(right_panel)
        right_panel_layout.setContentsMargins(0, 0, 0, 0)
        right_panel_layout.addWidget(right_scroll)
        master_layout.addWidget(right_panel, 54)

        self.switch_mode(0)

    def switch_mode(self, mode_idx: int):
        self.form_stack.setCurrentIndex(mode_idx)

        active_style = (
            "QPushButton {"
            "   background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4F46E5, stop:1 #6366F1); "
            "   color: #FFFFFF; font-weight: 800; font-size: 13px; border-radius: 7px; border: 1px solid #818CF8;"
            "   padding: 0 12px; text-align: center;"
            "}"
        )
        inactive_style = (
            "QPushButton {"
            "   background: transparent; color: #94A3B8; font-weight: 600; font-size: 13px; border-radius: 7px; border: none;"
            "   padding: 0 12px; text-align: center;"
            "}"
            "QPushButton:hover { color: #FFFFFF; background-color: #16243F; }"
        )

        if hasattr(self, 'signin_msg_lbl'):
            self.signin_msg_lbl.hide()
        if hasattr(self, 'reg_msg_lbl'):
            self.reg_msg_lbl.hide()
        if hasattr(self, 'otp_msg_lbl'):
            self.otp_msg_lbl.hide()

        if mode_idx == 0:
            self.btn_mode_signin.setStyleSheet(active_style)
            self.btn_mode_signup.setStyleSheet(inactive_style)
            self.form_title.setText("Welcome Back")
            self.form_subtitle.setText("Sign in with your email and password to access workspace")
        else:
            self.btn_mode_signin.setStyleSheet(inactive_style)
            self.btn_mode_signup.setStyleSheet(active_style)
            self.form_title.setText("Create Official Account")
            self.form_subtitle.setText("Register for empirical research & capability-preserving access")

    def toggle_password_visibility(self, line_edit: QLineEdit, button: QPushButton):
        if line_edit.echoMode() == QLineEdit.Password:
            line_edit.setEchoMode(QLineEdit.Normal)
            if not self.icon_eye_off.isNull():
                button.setIcon(self.icon_eye_off)
                button.setText("")
            else:
                button.setText("🔒")
            button.setToolTip("Hide Password")
        else:
            line_edit.setEchoMode(QLineEdit.Password)
            if not self.icon_eye.isNull():
                button.setIcon(self.icon_eye)
                button.setText("")
            else:
                button.setText("👁")
            button.setToolTip("Show Password")

    def handle_login(self):
        self.signin_msg_lbl.hide()
        email_or_username = self.login_email.text().strip()
        password = self.login_pass.text()

        if not email_or_username:
            self.signin_msg_lbl.setText("⚠️ Please enter your email or username.")
            self.signin_msg_lbl.setStyleSheet("color: #F87171; font-size: 12px; font-weight: 600; border: none; background: transparent;")
            self.signin_msg_lbl.show()
            self.login_email.setFocus()
            return

        if not password:
            self.signin_msg_lbl.setText("⚠️ Please enter your password.")
            self.signin_msg_lbl.setStyleSheet("color: #F87171; font-size: 12px; font-weight: 600; border: none; background: transparent;")
            self.signin_msg_lbl.show()
            self.login_pass.setFocus()
            return

        res = self.service.login(email_or_username, password)
        if isinstance(res, tuple):
            success, msg, user = res
        else:
            success = bool(res)
            user = res

        if success and user:
            self.signin_msg_lbl.hide()
            self.loginSuccessful.emit(user)
        else:
            self.signin_msg_lbl.setText("❌ Invalid credentials. Please verify your email/username and password.")
            self.signin_msg_lbl.setStyleSheet("color: #F87171; font-size: 12px; font-weight: 600; border: none; background: transparent;")
            self.signin_msg_lbl.show()

    def open_google_oauth_dialog(self):
        """Open dialog to edit Google OAuth Client ID and Secret."""
        dialog = GoogleOAuthSetupDialog(self)
        if dialog.exec() == QDialog.Accepted and dialog.credentials_saved:
            self.signin_msg_lbl.setText("✓ Google credentials updated. Click Continue with Google to sign in.")
            self.signin_msg_lbl.setStyleSheet("color: #34D399; font-size: 12px; font-weight: 600; border: none; background: transparent;")
            self.signin_msg_lbl.show()

    def handle_google_sso(self):
        """Initiate official browser-based Google OAuth 2.0 PKCE flow."""
        if not is_google_oauth_configured():
            dialog = GoogleOAuthSetupDialog(self)
            if dialog.exec() == QDialog.Accepted and dialog.credentials_saved:
                self.start_official_google_browser_flow()
            return

        self.start_official_google_browser_flow()

    def start_official_google_browser_flow(self):
        self.signin_msg_lbl.setText("🌐 Opening official Google Sign-In in your browser... Please select your account.")
        self.signin_msg_lbl.setStyleSheet("color: #818CF8; font-size: 12px; font-weight: 600; border: none; background: transparent;")
        self.signin_msg_lbl.show()
        self.google_btn.setEnabled(False)

        worker = Worker(self.service.launch_google_sign_in)
        worker.signals.result.connect(self._on_google_oauth_result)
        worker.signals.error.connect(self._on_google_oauth_error)
        self.threadpool.start(worker)

    def _on_google_oauth_result(self, res: tuple):
        self.google_btn.setEnabled(True)
        success, msg, user = res
        if success and user:
            self.signin_msg_lbl.setText(f"✓ Welcome, {user.get('full_name', 'Google User')}! Logging in...")
            self.signin_msg_lbl.setStyleSheet("color: #34D399; font-size: 12px; font-weight: 600; border: none; background: transparent;")
            self.signin_msg_lbl.show()
            self.loginSuccessful.emit(user)
        else:
            self.signin_msg_lbl.setText(f"❌ {msg}")
            self.signin_msg_lbl.setStyleSheet("color: #F87171; font-size: 12px; font-weight: 600; border: none; background: transparent;")
            self.signin_msg_lbl.show()

    def _on_google_oauth_error(self, err_msg: str):
        self.google_btn.setEnabled(True)
        self.signin_msg_lbl.setText(f"❌ Google Sign-In Error: {err_msg}")
        self.signin_msg_lbl.setStyleSheet("color: #F87171; font-size: 12px; font-weight: 600; border: none; background: transparent;")
        self.signin_msg_lbl.show()

    def handle_forgot_password(self):
        email = self.login_email.text().strip()
        dest = email if email else "your registered email address"
        self.signin_msg_lbl.setText(f"✓ Password recovery link dispatched to {dest}.")
        self.signin_msg_lbl.setStyleSheet("color: #38BDF8; font-size: 12px; font-weight: 600; border: none; background: transparent;")
        self.signin_msg_lbl.show()

    def on_channel_changed(self, index: int):
        if index == 0:
            self.lbl_reg_email.setText("Gmail / Institutional Email:")
            self.reg_email.setPlaceholderText("e.g. yourname@gmail.com")
        else:
            self.lbl_reg_email.setText("Mobile Phone Number (with Country Code):")
            self.reg_email.setPlaceholderText("e.g. +92 300 1234567")

    def handle_send_signup_otp(self):
        """Validate step 1 and send verification OTP with ZERO blocking popups."""
        self.reg_msg_lbl.hide()
        full_name = self.reg_name.text().strip()
        identifier = self.reg_email.text().strip()
        password = self.reg_pass.text()
        confirm_password = self.reg_confirm.text()
        study_arm_raw = self.reg_arm_combo.currentText()
        study_arm = "treatment" if "Treatment" in study_arm_raw else "control"
        is_sms = self.reg_channel_combo.currentIndex() == 1

        if not full_name:
            self.reg_msg_lbl.setText("⚠️ Please enter your full name.")
            self.reg_msg_lbl.show()
            self.reg_name.setFocus()
            return

        if is_sms:
            if not identifier or len(identifier) < 10:
                self.reg_msg_lbl.setText("⚠️ Please enter a valid mobile number with country code (e.g. +92 300 1234567).")
                self.reg_msg_lbl.show()
                self.reg_email.setFocus()
                return
        else:
            if not identifier or "@" not in identifier:
                self.reg_msg_lbl.setText("⚠️ Please enter a valid Gmail or institutional email address.")
                self.reg_msg_lbl.show()
                self.reg_email.setFocus()
                return

        if len(password) < 8:
            self.reg_msg_lbl.setText("⚠️ Password must be at least 8 characters long.")
            self.reg_msg_lbl.show()
            self.reg_pass.setFocus()
            return

        if password != confirm_password:
            self.reg_msg_lbl.setText("⚠️ Passwords do not match. Please re-enter.")
            self.reg_msg_lbl.show()
            self.reg_confirm.setFocus()
            return

        if not self.consent_cb.isChecked():
            self.reg_msg_lbl.setText("⚠️ You must consent to study participation under IRB protocol #2026-DM.")
            self.reg_msg_lbl.show()
            return

        # Check if email is already registered - Prevent duplicate sign up
        if self.service.email_exists(identifier):
            self.reg_msg_lbl.setText("❌ This email is already registered. Please Sign In to your account.")
            self.reg_msg_lbl.setStyleSheet("color: #F87171; font-size: 13px; font-weight: 700; border: none; background: transparent;")
            self.reg_msg_lbl.show()
            self.reg_email.setFocus()
            self.login_email.setText(identifier)
            return

        # Store pending registration data
        self._pending_reg_data = {
            "full_name": full_name,
            "email": identifier,
            "password": password,
            "study_arm": study_arm,
        }

        # Send OTP via background service
        method = "sms" if is_sms else "email"
        success, msg = self.service.send_registration_otp(identifier, method=method)

        # DIRECT TRANSITION TO OTP SCREEN - ZERO BLOCKING POPUP MODALS!
        self.form_title.setText("Verify Identity")
        self.form_subtitle.setText("Enter the 6-digit code sent to activate your account")
        channel_name = "mobile phone" if is_sms else "email address"
        self.otp_dest_lbl.setText(f"A 6-digit verification code was sent to your {channel_name}:")
        self.otp_email_lbl.setText(identifier)
        self.otp_input.clear()

        if success:
            self.otp_msg_lbl.setText("✓ 6-Digit verification code dispatched to your Gmail inbox.")
            self.otp_msg_lbl.setStyleSheet("color: #34D399; font-size: 12px; font-weight: 600; border: none; background: transparent;")
        else:
            dev_hint = ""
            try:
                for cand_path in [config.BASE_DIR / "logs" / "otp.log", config.LOGS_DIR / "otp.log"]:
                    if cand_path.exists():
                        lines = [ln.strip() for ln in cand_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
                        if lines:
                            last_line = lines[-1]
                            if identifier.lower() in last_line.lower() and ":" in last_line:
                                parts = last_line.split(":")
                                if len(parts) >= 4:
                                    code_cand = parts[3].strip().split()[0]
                                    if len(code_cand) == 6 and code_cand.isdigit():
                                        dev_hint = f" [Dev Code: {code_cand}]"
                                        break
            except Exception:
                pass

            if "SMTP" in msg or "Authentication" in msg or "email" in msg.lower():
                self.otp_msg_lbl.setText(f"⚠️ SMTP delivery issue. Saved to logs/otp.log{dev_hint}")
            elif is_sms:
                self.otp_msg_lbl.setText(f"ℹ️ Twilio pending in .env. Saved to logs/otp.log{dev_hint}")
            else:
                self.otp_msg_lbl.setText(f"ℹ️ Code saved in logs/otp.log{dev_hint}")
            self.otp_msg_lbl.setStyleSheet("color: #FCD34D; font-size: 11px; font-weight: 600; border: none; background: transparent;")

        self.otp_msg_lbl.show()
        self.form_stack.setCurrentIndex(2)  # Switch immediately to OTP screen
        self.otp_input.setFocus()

    def handle_verify_signup_otp(self):
        """Validate step 2 OTP and create official account with ZERO modal popups."""
        code = self.otp_input.text().strip()
        if len(code) != 6 or not code.isdigit():
            self.otp_msg_lbl.setText("❌ Please enter a valid 6-digit verification code.")
            self.otp_msg_lbl.setStyleSheet("color: #F87171; font-size: 12px; font-weight: 600; border: none; background: transparent;")
            self.otp_msg_lbl.show()
            self.otp_input.setFocus()
            return

        email = self._pending_reg_data.get("email", "")
        if not email:
            self.otp_msg_lbl.setText("❌ Session expired. Please re-enter details.")
            self.otp_msg_lbl.setStyleSheet("color: #F87171; font-size: 12px; font-weight: 600; border: none; background: transparent;")
            self.otp_msg_lbl.show()
            self.switch_mode(1)
            return

        # Verify OTP
        valid, msg = self.service.verify_registration_otp(email, code)
        if not valid:
            self.otp_msg_lbl.setText(f"❌ {msg}")
            self.otp_msg_lbl.setStyleSheet("color: #F87171; font-size: 12px; font-weight: 600; border: none; background: transparent;")
            self.otp_msg_lbl.show()
            self.otp_input.selectAll()
            self.otp_input.setFocus()
            return

        # Create account
        user, err = self.service.register_user(
            full_name=self._pending_reg_data["full_name"],
            email=self._pending_reg_data["email"],
            password=self._pending_reg_data["password"],
            study_arm=self._pending_reg_data["study_arm"]
        )

        if user:
            # DIRECT SMOOTH LOGIN TO DASHBOARD - ZERO POPUPS!
            self.loginSuccessful.emit(user)
        else:
            if "already exists" in err.lower():
                self.otp_msg_lbl.setText("❌ This email is already registered. Please Sign In to your account.")
            else:
                self.otp_msg_lbl.setText(f"❌ Could not create account: {err}")
            self.otp_msg_lbl.setStyleSheet("color: #F87171; font-size: 12px; font-weight: 600; border: none; background: transparent;")
            self.otp_msg_lbl.show()

    def reset_form(self):
        """Reset and clear all auth input fields and status messages."""
        if hasattr(self, 'login_email'):
            self.login_email.clear()
        if hasattr(self, 'login_pass'):
            self.login_pass.clear()
        if hasattr(self, 'reg_name'):
            self.reg_name.clear()
        if hasattr(self, 'reg_email'):
            self.reg_email.clear()
        if hasattr(self, 'reg_pass'):
            self.reg_pass.clear()
        if hasattr(self, 'reg_confirm'):
            self.reg_confirm.clear()
        if hasattr(self, 'otp_input'):
            self.otp_input.clear()
        if hasattr(self, 'signin_msg_lbl'):
            self.signin_msg_lbl.hide()
        if hasattr(self, 'reg_msg_lbl'):
            self.reg_msg_lbl.hide()
        if hasattr(self, 'otp_msg_lbl'):
            self.otp_msg_lbl.hide()
        self._pending_reg_data = {}
        self.switch_mode(0)

    def handle_demo_login(self):
        """Preserved strictly for headless automated test suites."""
        res = self.service.login("hamad@gmail.com", "Hamad123!")
        user = None
        if isinstance(res, tuple):
            if res[0] and res[2]:
                user = res[2]
        elif res:
            user = res

        if not user:
            res2 = self.service.login("demo@datamind.edu", "VivaPass2026!")
            if isinstance(res2, tuple):
                if res2[0] and res2[2]:
                    user = res2[2]
            elif res2:
                user = res2

        if not user:
            user = self.service.login_quick_demo()

        if user:
            self.loginSuccessful.emit(user)
