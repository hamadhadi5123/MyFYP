"""
AI Tutor Page with 5-Level Autonomy Dial (Levels 0–4).
Features Scaffolding Theory implementation (Wood, Bruner & Ross, 1976),
per-skill adaptive calibration, live dataset contextual chat, and code evaluation.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QPushButton, QLineEdit, QScrollArea, QComboBox, QTextEdit
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QCursor

from core.session import get_session
from core.learner_model import LearnerModel
from database.connection import get_db_connection
from database.settings_repository import SettingsRepository
from ui.components.autonomy_dial import AutonomyDialWidget
from ai import generate_scaffolded_response
import config


class AiTutorPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_skill_id = "missing_values"
        self._autonomy_level = 2
        self._build_ui()

    def _build_ui(self):
        main = QHBoxLayout(self)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)

        # ==========================================
        # LEFT PANEL: 5-Level Autonomy Dial & Skills
        # ==========================================
        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setFrameShape(QFrame.Shape.NoFrame)
        left_scroll.setFixedWidth(340)

        left_container = QWidget()
        left_layout = QVBoxLayout(left_container)
        left_layout.setContentsMargins(12, 16, 12, 16)
        left_layout.setSpacing(14)

        # 1. Skill Selector Card
        skill_card = QFrame()
        skill_card.setObjectName("card")
        sc_layout = QVBoxLayout(skill_card)
        sc_layout.setContentsMargins(12, 10, 12, 10)
        sc_layout.setSpacing(6)

        skill_lbl = QLabel("📚  Target Analysis Skill")
        skill_lbl.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        sc_layout.addWidget(skill_lbl)

        self._skill_combo = QComboBox()
        self._skill_combo.setFixedHeight(34)
        for s in config.CORE_SKILLS:
            self._skill_combo.addItem(f"{s['category']}: {s['name']}", s["id"])
        self._skill_combo.currentIndexChanged.connect(self._on_skill_changed)
        sc_layout.addWidget(self._skill_combo)
        left_layout.addWidget(skill_card)

        # 2. 5-Level Autonomy Dial Widget
        self._dial_widget = AutonomyDialWidget(current_level=2)
        self._dial_widget.level_changed.connect(self._on_dial_level_changed)
        left_layout.addWidget(self._dial_widget)

        # 3. Active Dataset Context Card
        ctx_card = QFrame()
        ctx_card.setObjectName("card")
        cc_layout = QVBoxLayout(ctx_card)
        cc_layout.setContentsMargins(12, 10, 12, 10)
        cc_layout.setSpacing(6)

        ctx_lbl = QLabel("📊  Dataset Context")
        ctx_lbl.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        cc_layout.addWidget(ctx_lbl)

        self._ctx_info = QLabel("No active dataset selected.\nUpload one in Datasets tab.")
        self._ctx_info.setObjectName("muted")
        self._ctx_info.setWordWrap(True)
        self._ctx_info.setFont(QFont("Segoe UI", 9))
        cc_layout.addWidget(self._ctx_info)
        left_layout.addWidget(ctx_card)

        # 4. Action Buttons
        save_pref_btn = QPushButton("💾 Save as My Default")
        save_pref_btn.setObjectName("secondary_btn")
        save_pref_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        save_pref_btn.clicked.connect(self._save_default_preference)
        left_layout.addWidget(save_pref_btn)

        clear_btn = QPushButton("🗑️ Clear Chat History")
        clear_btn.setObjectName("secondary_btn")
        clear_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        clear_btn.clicked.connect(self._clear_chat)
        left_layout.addWidget(clear_btn)

        left_layout.addStretch()
        left_scroll.setWidget(left_container)
        main.addWidget(left_scroll)

        # ==========================================
        # RIGHT PANEL: AI Tutor Chat & Scaffolding
        # ==========================================
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(20, 20, 20, 20)
        right_layout.setSpacing(12)

        # Header
        header = QHBoxLayout()
        header_title = QLabel("🤖  AI Educational Tutor")
        header_title.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        header_title.setObjectName("heading")
        header.addWidget(header_title)
        header.addStretch()

        self._theory_badge = QLabel("Scaffolding: Wood, Bruner & Ross (1976)")
        self._theory_badge.setObjectName("muted")
        self._theory_badge.setStyleSheet(
            "background: #1E293B; border: 1px solid #334155; border-radius: 6px; padding: 4px 8px;"
        )
        header.addWidget(self._theory_badge)
        right_layout.addLayout(header)

        # Quick Prompt Chips
        chips_layout = QHBoxLayout()
        chips_layout.setSpacing(6)
        chips = [
            ("🔍 Check Missing Values", "Identify missing values in my dataset and tell me how to handle them."),
            ("📊 Calculate Mean & Median", "Calculate mean and median for numerical columns and explain differences."),
            ("📈 Suggest Visualization", "Which chart is most appropriate for visualizing this dataset's distributions?"),
            ("📝 Check My Code (Level 3)", "df['Age'].fillna(df['Age'].mean())"),
        ]
        for chip_title, chip_prompt in chips:
            btn = QPushButton(chip_title)
            btn.setObjectName("secondary_btn")
            btn.setFixedHeight(28)
            btn.setFont(QFont("Segoe UI", 8))
            btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            btn.clicked.connect(lambda checked, p=chip_prompt: self._send_prompt(p))
            chips_layout.addWidget(btn)
        chips_layout.addStretch()
        right_layout.addLayout(chips_layout)

        # Scrollable Chat History
        self._chat_scroll = QScrollArea()
        self._chat_scroll.setWidgetResizable(True)
        self._chat_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._chat_container = QWidget()
        self._chat_layout = QVBoxLayout(self._chat_container)
        self._chat_layout.setContentsMargins(6, 6, 6, 6)
        self._chat_layout.setSpacing(14)
        self._chat_layout.addStretch()
        self._chat_scroll.setWidget(self._chat_container)
        right_layout.addWidget(self._chat_scroll, stretch=1)

        # Input Box Row
        input_container = QFrame()
        input_container.setObjectName("card")
        ic_layout = QVBoxLayout(input_container)
        ic_layout.setContentsMargins(12, 10, 12, 10)
        ic_layout.setSpacing(8)

        input_row = QHBoxLayout()
        self._input_field = QLineEdit()
        self._input_field.setPlaceholderText("Ask a question, enter pandas code, or request data guidance...")
        self._input_field.setMinimumHeight(42)
        self._input_field.returnPressed.connect(self._on_send)
        input_row.addWidget(self._input_field)

        send_btn = QPushButton("Send  ➤")
        send_btn.setMinimumHeight(42)
        send_btn.setMinimumWidth(100)
        send_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        send_btn.clicked.connect(self._on_send)
        input_row.addWidget(send_btn)
        ic_layout.addLayout(input_row)

        right_layout.addWidget(input_container)
        main.addWidget(right, stretch=1)

    def refresh(self):
        session = get_session()
        if not session.is_authenticated:
            return

        conn = get_db_connection()
        try:
            # Sync user's skill state and recommendation
            learner = LearnerModel(conn)
            skill = learner.get_skill_status(session.user_id, self._current_skill_id)
            if skill:
                level = skill.get("current_level", 2)
                prob = skill.get("predicted_probability", 0.50)
                recom = learner.recommend_level(prob)
                self._dial_widget.set_recommendation(recom, prob * 100, skill.get("skill_name", ""))
                if self._dial_widget.mode == "adaptive":
                    self._dial_widget.set_level(recom, emit_signal=False)
                    self._autonomy_level = recom

            # Load active dataset
            ds_name = session.active_dataset_name
            if ds_name:
                self._ctx_info.setText(
                    f"Active Dataset: <b>{ds_name}</b>\n"
                    f"Context ready for statistical tutoring."
                )
            else:
                self._ctx_info.setText("No active dataset selected.\nUpload in Datasets tab to activate live context.")
        finally:
            conn.close()

        self._add_welcome_message()

    def _on_skill_changed(self, index: int):
        self._current_skill_id = self._skill_combo.currentData()
        session = get_session()
        if not session.is_authenticated:
            return
        conn = get_db_connection()
        try:
            learner = LearnerModel(conn)
            skill = learner.get_skill_status(session.user_id, self._current_skill_id)
            if skill:
                prob = skill.get("predicted_probability", 0.50)
                recom = learner.recommend_level(prob)
                self._dial_widget.set_recommendation(recom, prob * 100, skill.get("skill_name", ""))
                if self._dial_widget.mode == "adaptive":
                    self._dial_widget.set_level(recom)
        finally:
            conn.close()

    def _on_dial_level_changed(self, new_level: int):
        self._autonomy_level = new_level

    def _save_default_preference(self):
        session = get_session()
        if not session.is_authenticated:
            return
        conn = get_db_connection()
        try:
            repo = SettingsRepository(conn)
            repo.update_autonomy_level(session.user_id, self._autonomy_level)
        finally:
            conn.close()

    def _send_prompt(self, text: str):
        self._input_field.setText(text)
        self._on_send()

    def _on_send(self):
        text = self._input_field.text().strip()
        if not text:
            return
        self._input_field.clear()
        self._add_bubble(text, is_user=True)

        session = get_session()
        ds_name = session.active_dataset_name if session.is_authenticated else None

        # Generate authentically calibrated response for active autonomy level (0–4)
        response_text = generate_scaffolded_response(
            query=text,
            autonomy_level=self._autonomy_level,
            skill_id=self._current_skill_id,
            dataset_name=ds_name
        )
        self._add_bubble(response_text, is_user=False)

        # Update Learner Model step outcome in database
        if session.is_authenticated:
            conn = get_db_connection()
            try:
                learner = LearnerModel(conn)
                # Successful outcome if student attempted work in Level 2/3/4; otherwise assistance needed
                outcome = 1 if self._autonomy_level >= 2 else 0
                learner.process_step_outcome(
                    user_id=session.user_id,
                    skill_id=self._current_skill_id,
                    actual_outcome=outcome,
                    session_number=1
                )
            finally:
                conn.close()

    def _add_bubble(self, text: str, is_user: bool):
        bubble = QFrame()
        bubble.setObjectName("card")
        bl = QVBoxLayout(bubble)
        bl.setContentsMargins(14, 12, 14, 12)
        bl.setSpacing(6)

        role_row = QHBoxLayout()
        role_lbl = QLabel("👤  You (Learner)" if is_user else "🤖  AI Tutor — DataMind")
        role_lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        color = "#60A5FA" if is_user else config.AUTONOMY_LEVELS[self._autonomy_level]["badge_color"]
        role_lbl.setStyleSheet(f"color: {color}; background: transparent;")
        role_row.addWidget(role_lbl)
        role_row.addStretch()

        if not is_user:
            level_tag = QLabel(f"Dial: Level {self._autonomy_level}")
            level_tag.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            level_tag.setStyleSheet(
                f"background: {color}22; color: {color}; border: 1px solid {color}; "
                f"border-radius: 4px; padding: 2px 6px;"
            )
            role_row.addWidget(level_tag)

        bl.addLayout(role_row)

        msg_lbl = QLabel(text)
        msg_lbl.setWordWrap(True)
        msg_lbl.setTextFormat(Qt.TextFormat.MarkdownText)
        msg_lbl.setFont(QFont("Segoe UI", 10))
        bl.addWidget(msg_lbl)

        border_color = "#2563EB" if is_user else color
        bubble.setStyleSheet(f"QFrame#card {{ border-left: 4px solid {border_color}; }}")

        self._chat_layout.insertWidget(self._chat_layout.count() - 1, bubble)
        # Scroll to bottom
        self._chat_scroll.verticalScrollBar().setValue(
            self._chat_scroll.verticalScrollBar().maximum()
        )

    def _add_welcome_message(self):
        if self._chat_layout.count() > 1:
            return
        info = config.AUTONOMY_LEVELS[self._autonomy_level]
        welcome = (
            f"### Welcome to DataMind AI Educational Tutor! 🧠\n\n"
            f"Current Scaffolding: **{info['name']}** ({info['assistance']})\n\n"
            f"- **AI Role:** {info['ai_role']}\n"
            f"- **Student Role:** {info['student_role']}\n\n"
            f"Select a skill on the left dial, or use the quick chips above to get started!"
        )
        self._add_bubble(welcome, is_user=False)

    def _clear_chat(self):
        while self._chat_layout.count() > 1:
            item = self._chat_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._add_welcome_message()
