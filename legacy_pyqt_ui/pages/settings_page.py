"""
Settings page — theme switching, autonomy dial preference, profile info, and logout.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QPushButton, QSlider, QComboBox, QLineEdit, QMessageBox, QScrollArea
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from core.session import get_session
from core.auth_service import AuthService
from database.connection import get_db_connection
from database.settings_repository import SettingsRepository
import config


class SettingsPage(QWidget):
    theme_changed = Signal(str)
    logout_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        main = QVBoxLayout(container)
        main.setContentsMargins(32, 28, 32, 28)
        main.setSpacing(20)
        main.setAlignment(Qt.AlignmentFlag.AlignTop)

        title = QLabel('⚙️  Settings')
        title.setFont(QFont('Segoe UI', 20, QFont.Weight.Bold))
        title.setObjectName('heading')
        main.addWidget(title)

        # Profile section
        profile_card = QFrame()
        profile_card.setObjectName('card')
        prof_layout = QVBoxLayout(profile_card)
        prof_layout.setContentsMargins(24, 20, 24, 20)
        prof_layout.setSpacing(14)

        prof_title = QLabel('👤  Profile')
        prof_title.setFont(QFont('Segoe UI', 14, QFont.Weight.Bold))
        prof_title.setObjectName('subheading')
        prof_layout.addWidget(prof_title)

        self._name_lbl = QLabel('Name: ')
        self._name_lbl.setFont(QFont('Segoe UI', 12))
        self._email_lbl = QLabel('Email: ')
        self._email_lbl.setObjectName('muted')
        prof_layout.addWidget(self._name_lbl)
        prof_layout.addWidget(self._email_lbl)
        main.addWidget(profile_card)

        # Appearance section
        appear_card = QFrame()
        appear_card.setObjectName('card')
        appear_layout = QVBoxLayout(appear_card)
        appear_layout.setContentsMargins(24, 20, 24, 20)
        appear_layout.setSpacing(14)

        appear_title = QLabel('🎨  Appearance')
        appear_title.setFont(QFont('Segoe UI', 14, QFont.Weight.Bold))
        appear_title.setObjectName('subheading')
        appear_layout.addWidget(appear_title)

        theme_row = QHBoxLayout()
        theme_lbl = QLabel('Theme:')
        theme_lbl.setFont(QFont('Segoe UI', 12, QFont.Weight.DemiBold))
        self._theme_combo = QComboBox()
        self._theme_combo.addItems(['Dark', 'Light'])
        self._theme_combo.setMinimumHeight(38)
        self._theme_combo.setMinimumWidth(160)
        self._theme_combo.currentTextChanged.connect(self._on_theme_changed)

        theme_row.addWidget(theme_lbl)
        theme_row.addWidget(self._theme_combo)
        theme_row.addStretch()
        appear_layout.addLayout(theme_row)
        main.addWidget(appear_card)

        # Autonomy Dial section
        dial_card = QFrame()
        dial_card.setObjectName('card')
        dial_layout = QVBoxLayout(dial_card)
        dial_layout.setContentsMargins(24, 20, 24, 20)
        dial_layout.setSpacing(14)

        dial_title = QLabel('🎯  Autonomy Dial Default')
        dial_title.setFont(QFont('Segoe UI', 14, QFont.Weight.Bold))
        dial_title.setObjectName('subheading')
        dial_layout.addWidget(dial_title)

        self._dial_badge = QLabel()
        self._dial_badge.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self._dial_badge.setMinimumHeight(32)
        dial_layout.addWidget(self._dial_badge)

        self._dial_slider = QSlider(Qt.Orientation.Horizontal)
        self._dial_slider.setMinimum(0)
        self._dial_slider.setMaximum(4)
        self._dial_slider.setValue(2)
        self._dial_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self._dial_slider.setTickInterval(1)
        self._dial_slider.setMaximumWidth(420)
        self._dial_slider.valueChanged.connect(self._on_dial_changed)
        dial_layout.addWidget(self._dial_slider)

        ticks_row = QHBoxLayout()
        for lbl in ['0: Do for me', '1: Do+explain', '2: Prompt me', '3: Check work', '4: Hands-off']:
            l = QLabel(lbl)
            l.setObjectName('muted')
            l.setFont(QFont('Segoe UI', 8))
            ticks_row.addWidget(l)
        dial_layout.addLayout(ticks_row)

        save_btn = QPushButton('Save Autonomy Preference')
        save_btn.setMaximumWidth(240)
        save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_btn.clicked.connect(self._save_dial)
        dial_layout.addWidget(save_btn)

        self._save_msg = QLabel('')
        self._save_msg.setObjectName('success_label')
        dial_layout.addWidget(self._save_msg)
        main.addWidget(dial_card)

        # Logout section
        logout_card = QFrame()
        logout_card.setObjectName('card')
        logout_layout = QHBoxLayout(logout_card)
        logout_layout.setContentsMargins(24, 20, 24, 20)
        logout_lbl = QLabel('Sign out of your DataMind account.')
        logout_lbl.setObjectName('muted')
        logout_btn = QPushButton('🚪  Logout')
        logout_btn.setObjectName('danger_btn')
        logout_btn.setMinimumHeight(42)
        logout_btn.setMinimumWidth(160)
        logout_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        logout_btn.clicked.connect(self._on_logout)
        logout_layout.addWidget(logout_lbl)
        logout_layout.addStretch()
        logout_layout.addWidget(logout_btn)
        main.addWidget(logout_card)

        # App info
        info_card = QFrame()
        info_card.setObjectName('card')
        info_layout = QVBoxLayout(info_card)
        info_layout.setContentsMargins(24, 16, 24, 16)
        info_lbl = QLabel(f'DataMind v{config.APP_VERSION}  |  Team: {" & ".join(config.APP_TEAM)}')
        info_lbl.setObjectName('muted')
        info_layout.addWidget(info_lbl)
        main.addWidget(info_card)

        scroll.setWidget(container)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

        self._update_dial_badge(2)

    def refresh(self):
        session = get_session()
        if not session.is_authenticated:
            return

        self._name_lbl.setText(f'Name:  {session.full_name}')
        self._email_lbl.setText(f'Email:  {session.email}')

        conn = get_db_connection()
        try:
            repo = SettingsRepository(conn)
            settings = repo.get_by_user_id(session.user_id)
            if settings:
                theme = settings.get('theme', 'dark')
                level = settings.get('autonomy_level', 2)
                self._theme_combo.blockSignals(True)
                self._theme_combo.setCurrentText('Dark' if theme == 'dark' else 'Light')
                self._theme_combo.blockSignals(False)
                self._dial_slider.setValue(level)
                self._update_dial_badge(level)
        finally:
            conn.close()

    def _on_theme_changed(self, theme_text: str):
        session = get_session()
        if not session.is_authenticated:
            return
        theme = theme_text.lower()
        conn = get_db_connection()
        try:
            repo = SettingsRepository(conn)
            repo.update_theme(session.user_id, theme)
        finally:
            conn.close()
        self.theme_changed.emit(theme)

    def _on_dial_changed(self, level: int):
        self._update_dial_badge(level)

    def _update_dial_badge(self, level: int):
        info = config.AUTONOMY_LEVELS[level]
        color = info['badge_color']
        self._dial_badge.setText(info['name'])
        self._dial_badge.setStyleSheet(
            f'background-color: {color}22; color: {color}; border: 1px solid {color};'
            f'border-radius: 10px; padding: 4px 14px; font-weight: 700; font-size: 12px;'
        )

    def _save_dial(self):
        session = get_session()
        if not session.is_authenticated:
            return
        level = self._dial_slider.value()
        conn = get_db_connection()
        try:
            repo = SettingsRepository(conn)
            repo.update_autonomy_level(session.user_id, level)
        finally:
            conn.close()
        self._save_msg.setText('✅ Autonomy preference saved!')

    def _on_logout(self):
        reply = QMessageBox.question(
            self, 'Logout', 'Are you sure you want to logout?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            AuthService().logout()
            self.logout_requested.emit()
