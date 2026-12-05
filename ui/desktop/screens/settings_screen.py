"""
Settings and Credential Vault Screen for DataMind Desktop UI.
Features:
- Light-first theme switcher: Light (Sky & Cobalt) vs Dark (Obsidian & Sky)
- LLM Provider Selection: Google Gemini / Groq / Ollama Local / Offline
- Secure Keyring API Key Vault (Windows Credential Manager / OS Keyring)
- Crisp solid SVG icons and unified theme tokens
"""

import webbrowser
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QComboBox, QFrame, QMessageBox, QScrollArea
)
from PySide6.QtCore import Qt, Signal, QSize
from services.app_service import AppService
from ai.llm_client import KeyringVault
from ui.theme import get_palette, is_dark_theme
from ui.icons import get_icon


class SettingsScreen(QWidget):
    """Configuration and Keyring Vault screen."""

    themeChanged = Signal(str)
    profileNameUpdated = Signal(str)

    def __init__(self, service: AppService, parent=None):
        super().__init__(parent)
        self.service = service
        self._role_override = None
        self.init_ui()
        self.apply_theme()

    def set_role_context(self, role: str = None):
        """Sync UI visibility role context (called by MainWindow on login/logout)."""
        self._role_override = str(role).lower() if role else None
        self.refresh_screen()

    def init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll_area.setFrameShape(QFrame.NoFrame)
        scroll_area.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        container = QWidget()
        container.setObjectName("settingsContainer")
        container.setStyleSheet("QWidget#settingsContainer { background: transparent; }")
        main_layout = QVBoxLayout(container)
        main_layout.setContentsMargins(28, 24, 28, 24)
        main_layout.setSpacing(16)

        # Title
        title_col = QVBoxLayout()
        title_col.setSpacing(4)
        title = QLabel("Settings")
        title.setProperty("class", "title")
        self.subtitle_lbl = QLabel("Configure your user profile and display theme preferences")
        self.subtitle_lbl.setProperty("class", "muted")
        self.subtitle_lbl.setWordWrap(True)
        title_col.addWidget(title)
        title_col.addWidget(self.subtitle_lbl)
        main_layout.addLayout(title_col)

        # Section 0: User Profile
        profile_card = QFrame()
        profile_card.setProperty("class", "card")
        pc_layout = QVBoxLayout(profile_card)
        pc_layout.setSpacing(10)

        pc_heading = QLabel("<b>User Profile & Display Name:</b>")
        pc_heading.setStyleSheet("border: none; background: transparent;")
        pc_layout.addWidget(pc_heading)
        name_desc = QLabel("Your display name is shown in the navigation sidebar, study reports, and dashboard.")
        name_desc.setProperty("class", "muted")
        name_desc.setWordWrap(True)
        pc_layout.addWidget(name_desc)

        info_row = QHBoxLayout()
        info_row.setSpacing(12)
        self.profile_name_input = QLineEdit()
        self.profile_name_input.setPlaceholderText("Enter your display name")
        self.profile_name_input.setFixedHeight(40)

        self.save_name_btn = QPushButton("Update Display Name")
        self.save_name_btn.setProperty("class", "primaryBtn")
        self.save_name_btn.setIconSize(QSize(15, 15))
        self.save_name_btn.setFixedHeight(40)
        self.save_name_btn.setCursor(Qt.PointingHandCursor)
        self.save_name_btn.clicked.connect(self.handle_update_name)

        info_row.addWidget(self.profile_name_input, stretch=1)
        info_row.addWidget(self.save_name_btn)
        pc_layout.addLayout(info_row)

        self.profile_status_lbl = QLabel("")
        self.profile_status_lbl.hide()
        pc_layout.addWidget(self.profile_status_lbl)

        main_layout.addWidget(profile_card)

        # Section 1: Appearance & Theme (Light First)
        theme_card = QFrame()
        theme_card.setProperty("class", "card")
        tc_layout = QVBoxLayout(theme_card)
        tc_layout.setSpacing(10)

        tc_heading = QLabel("<b>Appearance Theme:</b>")
        tc_heading.setStyleSheet("border: none; background: transparent;")
        tc_layout.addWidget(tc_heading)
        theme_row = QHBoxLayout()
        self.theme_combo = QComboBox()
        self.theme_combo.setFixedHeight(40)
        self.theme_combo.addItems(["Light (Sky & Cobalt)", "Dark (Obsidian & Sky)"])
        self.theme_combo.setCurrentIndex(1 if is_dark_theme() else 0)
        self.theme_combo.currentIndexChanged.connect(self.handle_theme_change)
        theme_row.addWidget(self.theme_combo)
        theme_row.addStretch()
        tc_layout.addLayout(theme_row)
        main_layout.addWidget(theme_card)

        # Section 2: LLM Provider & Keyring Vault (Admin-Only System Configuration)
        self.llm_card = QFrame()
        llm_card = self.llm_card
        llm_card.setProperty("class", "card")
        lc_layout = QVBoxLayout(llm_card)
        lc_layout.setSpacing(10)

        lc_heading = QLabel("<b>AI Reasoning Provider:</b>")
        lc_heading.setStyleSheet("border: none; background: transparent;")
        lc_layout.addWidget(lc_heading)
        provider_row = QHBoxLayout()
        self.provider_combo = QComboBox()
        self.provider_combo.setFixedHeight(40)
        self.provider_combo.addItems([
            "Google Gemini (Gemini 1.5 Flash - Free & Recommended)",
            "Groq Cloud (Llama 3.3 70B Versatile - Ultra Fast)",
            "Ollama (Local Endpoint http://localhost:11434)",
            "Offline (Deterministic Rule-Based Pedagogical Engine)"
        ])
        self.provider_combo.currentIndexChanged.connect(self.handle_provider_change)
        provider_row.addWidget(self.provider_combo)
        provider_row.addStretch()
        lc_layout.addLayout(provider_row)

        lc_layout.addSpacing(4)

        # Key Label & Open Console Link Row
        key_header_row = QHBoxLayout()
        self.key_label = QLabel("<b>Google Gemini API Key (Stored in OS Keyring Vault):</b>")
        self.key_label.setStyleSheet("border: none; background: transparent;")
        self.get_key_btn = QPushButton("Get Free API Key (Google AI Studio)")
        self.get_key_btn.setProperty("class", "subtleInfoBtn")
        self.get_key_btn.setIconSize(QSize(14, 14))
        self.get_key_btn.setFixedHeight(32)
        self.get_key_btn.setCursor(Qt.PointingHandCursor)
        self.get_key_btn.clicked.connect(self.handle_open_console)
        key_header_row.addWidget(self.key_label)
        key_header_row.addStretch()
        key_header_row.addWidget(self.get_key_btn)
        lc_layout.addLayout(key_header_row)

        # Row 1: Key Input + Eye Toggle
        self.key_row_widget = QWidget()
        key_row = QHBoxLayout(self.key_row_widget)
        key_row.setContentsMargins(0, 0, 0, 0)
        key_row.setSpacing(8)
        self.key_input = QLineEdit()
        self.key_input.setPlaceholderText("AIzaSy... (Paste from Google AI Studio)")
        self.key_input.setEchoMode(QLineEdit.Password)
        self.key_input.setFixedHeight(40)
        key_row.addWidget(self.key_input, stretch=1)

        self.show_key_btn = QPushButton()
        self.show_key_btn.setProperty("class", "iconBtn")
        self.show_key_btn.setFixedSize(40, 40)
        self.show_key_btn.setIconSize(QSize(18, 18))
        self.show_key_btn.setCursor(Qt.PointingHandCursor)
        self.show_key_btn.setToolTip("Show API Key")
        self.show_key_btn.clicked.connect(self.toggle_show_key)
        key_row.addWidget(self.show_key_btn)
        lc_layout.addWidget(self.key_row_widget)

        # Row 2: Actions (Save & Clear)
        self.action_row_widget = QWidget()
        action_row = QHBoxLayout(self.action_row_widget)
        action_row.setContentsMargins(0, 0, 0, 0)
        action_row.setSpacing(10)

        self.save_key_btn = QPushButton("Save to Keyring")
        self.save_key_btn.setProperty("class", "primaryBtn")
        self.save_key_btn.setIconSize(QSize(15, 15))
        self.save_key_btn.setFixedHeight(40)
        self.save_key_btn.setCursor(Qt.PointingHandCursor)
        self.save_key_btn.clicked.connect(self.handle_save_key)
        action_row.addWidget(self.save_key_btn)

        self.delete_key_btn = QPushButton("Clear Key")
        self.delete_key_btn.setProperty("class", "dangerBtn")
        self.delete_key_btn.setIconSize(QSize(15, 15))
        self.delete_key_btn.setFixedHeight(40)
        self.delete_key_btn.setCursor(Qt.PointingHandCursor)
        self.delete_key_btn.clicked.connect(self.handle_delete_key)
        action_row.addWidget(self.delete_key_btn)
        action_row.addStretch()
        lc_layout.addWidget(self.action_row_widget)

        self.key_status = QLabel("Keyring Status: Checking...")
        self.key_status.setProperty("class", "muted")
        lc_layout.addWidget(self.key_status)

        main_layout.addWidget(llm_card)

        # Section 3: System Details
        about_card = QFrame()
        about_card.setProperty("class", "card")
        ac_layout = QVBoxLayout(about_card)
        ac_layout.setSpacing(6)
        about_title = QLabel("<b>About DataMind Desktop</b>")
        about_title.setStyleSheet("border: none; background: transparent;")
        ac_layout.addWidget(about_title)
        for info_line in (
            "Version: 2.0.0 (Native PySide6 Qt Desktop Edition)",
            "Authors: Muhammad Hamad Asghar & Muhammad Aftab Asghar",
            "Research Thesis: Capability-Preserving AI Data Science Co-Pilot",
        ):
            lbl = QLabel(info_line)
            lbl.setProperty("class", "muted")
            ac_layout.addWidget(lbl)
        main_layout.addWidget(about_card)

        main_layout.addStretch()

        scroll_area.setWidget(container)
        root_layout.addWidget(scroll_area)
        self.refresh_screen()

    def apply_theme(self):
        """Sync Settings icons and theme selector state with active palette."""
        pal = get_palette()
        self.save_name_btn.setIcon(get_icon("save", "#FFFFFF", 15))
        self.get_key_btn.setIcon(get_icon("external_link", pal["primary_soft_text"], 14))
        self.save_key_btn.setIcon(get_icon("save", "#FFFFFF", 15))
        self.delete_key_btn.setIcon(get_icon("trash", "#FFFFFF", 15))

        is_shown = self.key_input.echoMode() == QLineEdit.Normal
        self.show_key_btn.setIcon(get_icon("eye_off" if is_shown else "eye", pal["text_secondary"], 18))

        target_idx = 1 if is_dark_theme() else 0
        if self.theme_combo.currentIndex() != target_idx:
            self.theme_combo.blockSignals(True)
            self.theme_combo.setCurrentIndex(target_idx)
            self.theme_combo.blockSignals(False)

    def get_selected_provider(self) -> str:
        idx = self.provider_combo.currentIndex()
        mapping = {0: "gemini", 1: "groq", 2: "ollama", 3: "offline"}
        return mapping.get(idx, "gemini")

    def handle_provider_change(self, idx: int):
        provider = self.get_selected_provider()
        self.service.set_active_provider(provider)
        self.update_key_ui_for_provider(provider)

    def handle_open_console(self):
        provider = self.get_selected_provider()
        if provider == "gemini":
            webbrowser.open("https://aistudio.google.com/api-keys")
        elif provider == "groq":
            webbrowser.open("https://console.groq.com/keys")

    def update_key_ui_for_provider(self, provider: str):
        if provider == "gemini":
            self.key_label.setText("<b>Google Gemini API Key (Stored in OS Keyring Vault):</b>")
            self.key_input.setPlaceholderText("AIzaSy... (Paste from Google AI Studio)")
            self.key_input.setEnabled(True)
            self.key_row_widget.show()
            self.action_row_widget.show()
            self.get_key_btn.setText("Get Free API Key (Google AI Studio)")
            self.get_key_btn.show()
            key = KeyringVault.get_api_key("gemini")
            if key and len(key) > 5:
                masked = key[:6] + "..." + key[-4:]
                self.key_input.setText(key)
                self.key_status.setText(f"Gemini Key securely stored in OS Credential Manager ({masked})")
            else:
                self.key_input.clear()
                self.key_status.setText("No Gemini Key saved. Paste key and click 'Save to Keyring'.")
        elif provider == "groq":
            self.key_label.setText("<b>Groq API Key (Stored in OS Keyring Vault):</b>")
            self.key_input.setPlaceholderText("gsk_...")
            self.key_input.setEnabled(True)
            self.key_row_widget.show()
            self.action_row_widget.show()
            self.get_key_btn.setText("Open Groq Console")
            self.get_key_btn.show()
            key = KeyringVault.get_api_key("groq")
            if key and len(key) > 5:
                masked = key[:6] + "..." + key[-4:]
                self.key_input.setText(key)
                self.key_status.setText(f"Groq Key securely stored in OS Credential Manager ({masked})")
            else:
                self.key_input.clear()
                self.key_status.setText("No Groq Key saved. Paste key and click 'Save to Keyring'.")
        elif provider == "ollama":
            self.key_label.setText("<b>Ollama Local Service:</b>")
            self.key_row_widget.hide()
            self.action_row_widget.hide()
            self.get_key_btn.hide()
            self.key_status.setText("Ollama runs locally at http://localhost:11434 without cloud keys.")
        else:
            self.key_label.setText("<b>Offline Pedagogical Engine:</b>")
            self.key_row_widget.hide()
            self.action_row_widget.hide()
            self.get_key_btn.hide()
            self.key_status.setText("Deterministic rule-based pedagogical tutor active. Zero internet or API keys needed.")

    def refresh_screen(self):
        user = self.service.get_current_user()
        if user and hasattr(self, 'profile_name_input'):
            self.profile_name_input.setText(user.get("full_name", ""))
            if hasattr(self, 'profile_status_lbl'):
                self.profile_status_lbl.hide()

        role = self._role_override or str((user or {}).get("role", "student") or "student").lower()
        email = str((user or {}).get("email", "") or "").strip().lower()
        is_admin = (role == "admin" or (self._role_override is None and email == "muhammadhamadasghar@gmail.com"))

        if hasattr(self, "llm_card"):
            if is_admin:
                self.llm_card.show()
                if hasattr(self, "subtitle_lbl"):
                    self.subtitle_lbl.setText("Configure your user profile, display themes, and system AI provider credentials")
            else:
                self.llm_card.hide()
                if hasattr(self, "subtitle_lbl"):
                    self.subtitle_lbl.setText("Configure your user profile and display theme preferences")

        active_provider = self.service.get_active_provider()
        provider_map = {"gemini": 0, "groq": 1, "ollama": 2, "offline": 3}
        idx = provider_map.get(active_provider, 0)
        self.provider_combo.blockSignals(True)
        self.provider_combo.setCurrentIndex(idx)
        self.provider_combo.blockSignals(False)
        self.update_key_ui_for_provider(active_provider)

    def handle_update_name(self):
        pal = get_palette()
        new_name = self.profile_name_input.text().strip()
        if not new_name:
            self.profile_status_lbl.setText("Display name cannot be empty.")
            self.profile_status_lbl.setStyleSheet(
                f"color: {pal['danger_text']}; font-size: 12px; font-weight: 600; border: none; background: transparent;"
            )
            self.profile_status_lbl.show()
            return

        ok, msg = self.service.update_current_user_name(new_name)
        if ok:
            self.profile_status_lbl.setText(f"Display name updated to '{new_name}' successfully.")
            self.profile_status_lbl.setStyleSheet(
                f"color: {pal['success_text']}; font-size: 12px; font-weight: 600; border: none; background: transparent;"
            )
            self.profile_status_lbl.show()
            self.profileNameUpdated.emit(new_name)
        else:
            self.profile_status_lbl.setText(str(msg))
            self.profile_status_lbl.setStyleSheet(
                f"color: {pal['danger_text']}; font-size: 12px; font-weight: 600; border: none; background: transparent;"
            )
            self.profile_status_lbl.show()

    def toggle_show_key(self):
        pal = get_palette()
        is_hidden = self.key_input.echoMode() == QLineEdit.Password
        self.key_input.setEchoMode(QLineEdit.Normal if is_hidden else QLineEdit.Password)
        self.show_key_btn.setIcon(get_icon("eye_off" if is_hidden else "eye", pal["text_secondary"], 18))
        self.show_key_btn.setToolTip("Hide API Key" if is_hidden else "Show API Key")

    def handle_save_key(self):
        provider = self.get_selected_provider()
        if provider not in ("gemini", "groq"):
            return
        key = self.key_input.text().strip()
        if not key:
            QMessageBox.warning(self, "Empty Key", f"Please provide a valid {provider.title()} API key.")
            return

        ok = KeyringVault.set_api_key(key, provider)
        if ok:
            self.service.set_active_provider(provider)
            QMessageBox.information(self, "Saved", f"{provider.title()} API Key successfully stored in OS Keyring Vault!")
            self.update_key_ui_for_provider(provider)
        else:
            QMessageBox.warning(self, "Save Failed", "Could not write to OS Keyring.")

    def handle_delete_key(self):
        provider = self.get_selected_provider()
        if provider not in ("gemini", "groq"):
            return
        KeyringVault.delete_api_key(provider)
        self.key_input.clear()
        QMessageBox.information(self, "Cleared", f"{provider.title()} API Key removed from Keyring Vault.")
        self.update_key_ui_for_provider(provider)

    def handle_theme_change(self, idx: int):
        theme_name = "light" if idx == 0 else "dark"
        self.themeChanged.emit(theme_name)
