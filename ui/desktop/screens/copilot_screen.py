"""
Co-Pilot and Task Workspace Screen for DataMind Desktop UI.
Clean two-pane interactive coding & scaffolding workspace:
- Left Pane: AI Educational Tutor dialogue with animated 5-segment Autonomy Dial.
- Right Pane: Active Isomorphic Transfer Task, Python Code Editor, 1-5 Confidence Slider,
  and Subprocess Execution Sandbox terminal feedback.
- Light-first palette tokens + solid vector icons + theme hot-reload.
"""

import html
import re
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QPlainTextEdit, QPushButton, QComboBox, QSlider, QFrame,
    QSplitter, QProgressBar, QSizePolicy
)
from PySide6.QtCore import Qt, QSize, QThreadPool, QTimer
from services.app_service import AppService, SKILL_MAP
from ui.components.autonomy_dial_widget import AutonomyDialWidget
from ui.components.worker import Worker
from ui.theme import get_palette
from ui.icons import get_icon


class CopilotScreen(QWidget):
    """Interactive Co-Pilot and Coding Workspace."""

    def __init__(self, service: AppService, parent=None):
        super().__init__(parent)
        self.service = service
        self.threadpool = QThreadPool.globalInstance()
        self._current_worker = None
        self.active_skill_code = "S1"
        self.active_modality = None
        self._loaded_probe_id = None
        self._current_task_plain = ""
        self._active_chat_owner = None
        self._user_chat_snippets: dict[tuple[int, str], list[str]] = {}
        self.init_ui()
        self.apply_theme()

    def init_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)

        splitter = QSplitter(Qt.Horizontal)

        # -------------------------------------------------------------
        # LEFT PANE: AI Tutor & Autonomy Dial
        # -------------------------------------------------------------
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setSpacing(12)
        left_layout.setContentsMargins(0, 0, 10, 0)

        # Top Controls: Skill Selector
        top_ctrl = QHBoxLayout()
        top_ctrl.setSpacing(10)
        self.lbl_skill = QLabel("Target Skill:")
        self.lbl_skill.setProperty("class", "subtitle")
        top_ctrl.addWidget(self.lbl_skill)

        self.skill_combo = QComboBox()
        for sc, info in SKILL_MAP.items():
            self.skill_combo.addItem(f"{sc}: {info['name']}", sc)
        self.skill_combo.currentIndexChanged.connect(self.on_skill_changed)
        self.skill_combo.setFixedHeight(36)
        top_ctrl.addWidget(self.skill_combo, stretch=1)
        left_layout.addLayout(top_ctrl)

        # Custom Autonomy Dial Radial Widget Card
        self.dial_card = QFrame()
        self.dial_card.setProperty("class", "card")
        dial_card_layout = QVBoxLayout(self.dial_card)
        dial_card_layout.setContentsMargins(4, 4, 4, 4)

        self.dial_notice = QLabel("Scaffolding Dial Inactive (Active in Student Mode only)")
        self.dial_notice.setProperty("class", "noticeBadge")
        self.dial_notice.setAlignment(Qt.AlignCenter)
        self.dial_notice.hide()
        dial_card_layout.addWidget(self.dial_notice)

        self.dial_widget = AutonomyDialWidget()
        dial_card_layout.addWidget(self.dial_widget, alignment=Qt.AlignCenter)
        left_layout.addWidget(self.dial_card)

        # Chat Dialogue Display (HTML Card Renderer)
        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        self.chat_display.setPlaceholderText("AI Educational Tutor responses will appear here...")
        left_layout.addWidget(self.chat_display, stretch=1)

        # Progress indicator for background calls
        self.tutor_progress = QProgressBar()
        self.tutor_progress.setRange(0, 0)
        self.tutor_progress.setFixedHeight(4)
        self.tutor_progress.hide()
        left_layout.addWidget(self.tutor_progress)

        # Chat Input Box
        input_card = QFrame()
        input_card.setProperty("class", "card")
        input_card_layout = QHBoxLayout(input_card)
        input_card_layout.setContentsMargins(2, 2, 2, 2)
        input_card_layout.setSpacing(10)

        self.chat_input = QTextEdit()
        self.chat_input.setFixedHeight(50)
        self.chat_input.setPlaceholderText("Ask a conceptual question or request scaffolding guidance...")
        input_card_layout.addWidget(self.chat_input, stretch=1)

        self.ask_btn = QPushButton("Ask Tutor")
        self.ask_btn.setProperty("class", "primaryBtn")
        self.ask_btn.setIconSize(QSize(15, 15))
        self.ask_btn.setCursor(Qt.PointingHandCursor)
        self.ask_btn.setFixedHeight(44)
        self.ask_btn.clicked.connect(self.handle_ask_tutor)
        input_card_layout.addWidget(self.ask_btn)
        left_layout.addWidget(input_card)

        splitter.addWidget(left_widget)

        # -------------------------------------------------------------
        # RIGHT PANE: Task Workspace & Code Sandbox
        # -------------------------------------------------------------
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setSpacing(12)
        right_layout.setContentsMargins(10, 0, 0, 0)

        # Task Card
        task_card = QFrame()
        task_card.setProperty("class", "card")
        task_card.setMinimumHeight(140)
        task_layout = QVBoxLayout(task_card)
        task_layout.setContentsMargins(4, 4, 4, 6)
        task_layout.setSpacing(6)

        self.task_header_row = QHBoxLayout()
        self.task_header_row.setSpacing(8)
        self.task_title = QLabel("<b>Active Task: Loading...</b>")
        self.task_title.setProperty("class", "sectionHeader")
        self.task_title.setWordWrap(True)
        self.task_title.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
        self.task_title.setCursor(Qt.IBeamCursor)

        self.difficulty_badge = QLabel("Tier 1: Foundation")
        self.target_col_badge = QLabel("Target: None")
        self.target_col_badge.setProperty("class", "badgePrimary")

        self.copy_task_btn = QPushButton("Copy")
        self.copy_task_btn.setProperty("class", "secondaryBtn")
        self.copy_task_btn.setIconSize(QSize(14, 14))
        self.copy_task_btn.setFixedHeight(28)
        self.copy_task_btn.setCursor(Qt.PointingHandCursor)
        self.copy_task_btn.setToolTip("Copy right-side question to clipboard")
        self.copy_task_btn.clicked.connect(self.copy_task_to_clipboard)

        self.task_header_row.addWidget(self.task_title, stretch=1)
        self.task_header_row.addWidget(self.difficulty_badge, alignment=Qt.AlignTop)
        self.task_header_row.addWidget(self.target_col_badge, alignment=Qt.AlignTop)
        self.task_header_row.addWidget(self.copy_task_btn, alignment=Qt.AlignTop)
        task_layout.addLayout(self.task_header_row)

        self.dataset_source_lbl = QLabel("Active Dataset: Built-in Practice Probe")
        self.dataset_source_lbl.setProperty("class", "muted")
        self.dataset_source_lbl.setStyleSheet("font-size: 11px; font-weight: 600; border: none; background: transparent;")
        task_layout.addWidget(self.dataset_source_lbl)

        self.task_instruction = QLabel("Task instructions will appear here.")
        self.task_instruction.setWordWrap(True)
        self.task_instruction.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
        self.task_instruction.setCursor(Qt.IBeamCursor)
        self.task_instruction.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.MinimumExpanding)
        self.task_instruction.setMinimumHeight(78)
        self.task_instruction.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.task_instruction.setStyleSheet("font-size: 13px; border: none; background: transparent;")
        task_layout.addWidget(self.task_instruction)

        # Faculty-Only Quick Paper & Curriculum Actions (Hidden for Students)
        self.faculty_actions_widget = QWidget()
        fa_layout = QHBoxLayout(self.faculty_actions_widget)
        fa_layout.setContentsMargins(0, 6, 0, 0)
        fa_layout.setSpacing(8)
        self.faculty_quiz_btn = QPushButton("Generate Quiz (Selected Topic)")
        self.faculty_quiz_btn.setProperty("class", "primaryBtn")
        self.faculty_quiz_btn.setFixedHeight(34)
        self.faculty_quiz_btn.setCursor(Qt.PointingHandCursor)
        self.faculty_quiz_btn.clicked.connect(self._ask_faculty_topic_quiz)
        self.faculty_exam_btn = QPushButton("Full 6-Skill Exam Paper")
        self.faculty_exam_btn.setProperty("class", "secondaryBtn")
        self.faculty_exam_btn.setFixedHeight(34)
        self.faculty_exam_btn.setCursor(Qt.PointingHandCursor)
        self.faculty_exam_btn.clicked.connect(self._ask_faculty_full_exam)
        fa_layout.addWidget(self.faculty_quiz_btn)
        fa_layout.addWidget(self.faculty_exam_btn)
        self.faculty_actions_widget.hide()
        task_layout.addWidget(self.faculty_actions_widget)

        right_layout.addWidget(task_card)

        # Python Code Editor
        editor_header = QHBoxLayout()
        self.lbl_editor = QLabel("Python Solution Workspace:")
        self.lbl_editor.setProperty("class", "subtitle")
        editor_header.addWidget(self.lbl_editor)
        editor_header.addStretch()

        self.reset_code_btn = QPushButton("Reset Template")
        self.reset_code_btn.setProperty("class", "secondaryBtn")
        self.reset_code_btn.setIconSize(QSize(14, 14))
        self.reset_code_btn.setFixedHeight(34)
        self.reset_code_btn.setCursor(Qt.PointingHandCursor)
        self.reset_code_btn.clicked.connect(self.reset_code_editor)
        editor_header.addWidget(self.reset_code_btn)
        right_layout.addLayout(editor_header)

        self.code_editor = QPlainTextEdit()
        self.code_editor.setProperty("class", "codeEditor")
        self.code_editor.setPlaceholderText("# Write your Python Pandas solution here\n# The dataset is pre-loaded as 'df'\n\n")
        right_layout.addWidget(self.code_editor, stretch=1)

        # Metacognitive Confidence Slider (1 to 5)
        self.conf_card = QFrame()
        self.conf_card.setProperty("class", "card")
        conf_layout = QVBoxLayout(self.conf_card)
        conf_layout.setSpacing(6)

        conf_header = QHBoxLayout()
        conf_title = QLabel("<b>Metacognitive Confidence Slider:</b>")
        conf_title.setStyleSheet("border: none; background: transparent;")
        conf_header.addWidget(conf_title)
        self.conf_lbl = QLabel("3 - Moderate Confidence")
        conf_header.addStretch()
        conf_header.addWidget(self.conf_lbl)
        conf_layout.addLayout(conf_header)

        self.conf_slider = QSlider(Qt.Horizontal)
        self.conf_slider.setRange(1, 5)
        self.conf_slider.setValue(3)
        self.conf_slider.valueChanged.connect(self.on_confidence_changed)
        conf_layout.addWidget(self.conf_slider)
        right_layout.addWidget(self.conf_card)

        # Run Button (Solid play icon, zero mnemonic ampersand bug)
        self.run_btn = QPushButton("Run && Verify Solution")
        self.run_btn.setProperty("class", "successBtn")
        self.run_btn.setIconSize(QSize(15, 15))
        self.run_btn.setCursor(Qt.PointingHandCursor)
        self.run_btn.setFixedHeight(42)
        self.run_btn.clicked.connect(self.handle_run_code)
        right_layout.addWidget(self.run_btn)

        # Terminal / Verification Output
        self.terminal_output = QTextEdit()
        self.terminal_output.setReadOnly(True)
        self.terminal_output.setFixedHeight(120)
        self.terminal_output.setPlaceholderText("Execution sandbox outputs and mathematical ground truth verdicts...")
        right_layout.addWidget(self.terminal_output)

        splitter.addWidget(right_widget)
        splitter.setSizes([460, 580])

        main_layout.addWidget(splitter)

    def apply_theme(self):
        """Sync button icons, sandbox console, confidence indicator, and dial to active theme."""
        pal = get_palette()
        self.ask_btn.setIcon(get_icon("send", "#FFFFFF", 15))
        self.copy_task_btn.setIcon(get_icon("copy", pal["text_secondary"], 14))
        self.reset_code_btn.setIcon(get_icon("refresh", pal["text_secondary"], 14))
        self.run_btn.setIcon(get_icon("play", "#FFFFFF", 15))
        self.terminal_output.setStyleSheet(
            f"background-color: {pal['code_bg']}; color: {pal['code_fg']}; "
            f"font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 12px; "
            f"border: 1px solid {pal['border_strong']}; border-radius: 8px; padding: 8px;"
        )
        self.on_confidence_changed(self.conf_slider.value())
        self.dial_widget.update()

    def _get_chat_owner_key(self) -> tuple[int, str] | None:
        curr_user = self.service.get_current_user()
        if not curr_user or not curr_user.get("id"):
            return None
        role = self.service._get_effective_role(curr_user)
        return (int(curr_user["id"]), role)

    def _sync_chat_owner_session(self):
        """Ensure Co-Pilot chat and workspace strictly match only the currently signed-in user & role."""
        new_owner = self._get_chat_owner_key()
        if new_owner != self._active_chat_owner:
            self.chat_display.clear()
            self.chat_input.clear()
            self.terminal_output.clear()
            self.code_editor.clear()
            self._loaded_probe_id = None
            self._current_task_plain = ""
            self._active_chat_owner = new_owner
            if new_owner is not None:
                for snippet in self._user_chat_snippets.get(new_owner, []):
                    self.chat_display.append(snippet)

    def reset_session_view(self):
        """Clear visible Co-Pilot prompts, responses, editor, and terminal on sign-out."""
        self._active_chat_owner = None
        self._loaded_probe_id = None
        self._current_task_plain = ""
        self.chat_display.clear()
        self.chat_input.clear()
        self.code_editor.clear()
        self.terminal_output.clear()
        self.ask_btn.setEnabled(True)
        self.run_btn.setEnabled(True)
        self.tutor_progress.hide()

    def refresh_screen(self):
        """Update dial and reload current probe according to user role."""
        self._sync_chat_owner_session()
        curr_user = self.service.get_current_user() or {}
        role = self.service._get_effective_role(curr_user)

        is_student = (role == "student")

        # Strict Student vs Faculty/Instructor UI Separation (Teachers NEVER have Skill-Improvement UI)
        self.dial_card.setVisible(is_student)
        self.difficulty_badge.setVisible(is_student)
        self.target_col_badge.setVisible(is_student)
        self.copy_task_btn.setVisible(is_student)
        self.reset_code_btn.setVisible(is_student)
        self.conf_card.setVisible(is_student)
        self.run_btn.setVisible(is_student)
        self.terminal_output.setVisible(is_student)
        self.faculty_actions_widget.setVisible(not is_student)

        pal = get_palette()
        skill_meta = SKILL_MAP.get(self.active_skill_code, SKILL_MAP["S1"])

        if not is_student:
            self.lbl_skill.setText("Topic Reference:")
            self.chat_input.setPlaceholderText(
                "Ask to build a Quiz/Exam Paper (single skill or all 6 skills), explain S1-S6 concepts, or inspect student datasets..."
            )
            self.lbl_editor.setText("Canonical Reference Implementation (Teaching View):")
            self.task_title.setText(f"<b>Faculty Assistant — {self.active_skill_code}: {skill_meta['name']}</b>")

            df_active, ds_meta = self.service.get_active_dataset()
            if self.service.has_active_uploaded_dataset() and ds_meta and df_active is not None:
                owner_info = ds_meta.get("owner_name") or ds_meta.get("owner_email") or ""
                owner_suffix = f" | Student: {owner_info}" if owner_info else ""
                self.dataset_source_lbl.setText(
                    f"Active Student Dataset: {ds_meta.get('name', 'Dataset')} ({df_active.shape[0]:,} rows x {df_active.shape[1]} cols{owner_suffix})"
                )
                self.dataset_source_lbl.setStyleSheet(
                    f"font-size: 11px; font-weight: 700; color: {pal['accent_text']}; border: none; background: transparent;"
                )
            else:
                self.dataset_source_lbl.setText("Faculty Mode: All 6 Curriculum Skills (S1-S6) & Student Datasets Ready")
                self.dataset_source_lbl.setStyleSheet(
                    f"font-size: 11px; font-weight: 600; color: {pal['muted']}; border: none; background: transparent;"
                )

            from ai.prompts import CANONICAL_SKILL_META
            meta_desc = CANONICAL_SKILL_META.get(self.active_skill_code, {})
            self.task_instruction.setText(
                f"Category: {meta_desc.get('category', skill_meta.get('category', 'Data Science'))}\n"
                f"Curriculum Focus: {meta_desc.get('focus', skill_meta.get('description', ''))}\n"
                f"Use Co-Pilot on the left (or quick buttons below) to generate Quiz/Exam Papers or inspect student datasets — no learner skill exercises active for Faculty."
            )
            faculty_ref_key = f"faculty_{self.active_skill_code}_{ds_meta.get('id') if ds_meta else 'base'}"
            if faculty_ref_key != self._loaded_probe_id or not self.code_editor.toPlainText().strip():
                self._loaded_probe_id = faculty_ref_key
                t_col, g_col = self.service._resolve_df_columns_for_skill(df_active, self.active_skill_code)
                ref_snippets = {
                    "S1": f"df['{t_col}'] = df['{t_col}'].fillna(df['{t_col}'].median())",
                    "S2": "df = df.drop_duplicates()",
                    "S3": f"df['{t_col}'] = pd.to_numeric(df['{t_col}'].astype(str).str.replace(r'[^0-9.\\-]', '', regex=True), errors='coerce')",
                    "S4": f"result = df.groupby('{g_col}')['{t_col}'].mean()",
                    "S5": f"q1, q3 = df['{t_col}'].quantile(0.25), df['{t_col}'].quantile(0.75)\niqr = q3 - q1\ndf = df[(df['{t_col}'] >= q1 - 1.5*iqr) & (df['{t_col}'] <= q3 + 1.5*iqr)]",
                    "S6": f"df['{t_col}'] = (df['{t_col}'] - df['{t_col}'].min()) / (df['{t_col}'].max() - df['{t_col}'].min())",
                }
                self.code_editor.setPlainText(
                    f"# ==========================================================\n"
                    f"# Faculty Curriculum Reference ({role.title()} Mode)\n"
                    f"# Topic: {self.active_skill_code} — {skill_meta['name']}\n"
                    f"# ==========================================================\n\n"
                    f"{ref_snippets.get(self.active_skill_code, ref_snippets['S1'])}\n"
                )
            return

        self.lbl_skill.setText("Target Skill:")
        self.chat_input.setPlaceholderText("Ask a conceptual question or request scaffolding guidance...")
        self.dial_notice.hide()
        self.dial_widget.setEnabled(True)
        dial = self.service.get_dial_state(self.active_skill_code)
        self.dial_widget.set_level(dial["level"], dial["probability"])
        self.lbl_editor.setText("Python Solution Workspace:")
        self.reset_code_btn.setText("Reset Template")

        task = self.service.get_current_task(self.active_skill_code)
        probe_id = task.get("probe_id")
        difficulty = int(task.get("difficulty", 1))
        diff_label = task.get("difficulty_label", f"Tier {difficulty}")
        tier_styles = {
            1: (pal["success_soft"], pal["success_text"], pal["success_border"]),
            2: (pal["warning_soft"], pal["warning_text"], pal["warning_border"]),
            3: (pal["danger_soft"], pal["danger_text"], pal["danger_border"]),
        }
        t_bg, t_fg, t_brd = tier_styles.get(difficulty, tier_styles[1])
        self.difficulty_badge.setText(diff_label)
        self.difficulty_badge.setStyleSheet(
            f"background-color: {t_bg}; color: {t_fg}; border: 1px solid {t_brd}; "
            f"border-radius: 6px; padding: 5px 10px; font-weight: 700; font-size: 11px;"
        )

        self.task_title.setText(f"<b>Task: {task.get('title', 'Analytical Task')}</b>")
        df_active, ds_meta = self.service.get_active_dataset()
        if self.service.has_active_uploaded_dataset() and ds_meta and df_active is not None:
            self.dataset_source_lbl.setText(
                f"Active Dataset (Uploaded): {ds_meta.get('name', 'Uploaded CSV')} ({df_active.shape[0]:,} rows x {df_active.shape[1]} cols)"
            )
            self.dataset_source_lbl.setStyleSheet(
                f"font-size: 11px; font-weight: 700; color: {pal['accent_text']}; border: none; background: transparent;"
            )
        else:
            rows_cnt = len(df_active) if df_active is not None else 0
            cols_cnt = df_active.shape[1] if df_active is not None else 0
            self.dataset_source_lbl.setText(
                f"Active Dataset: Built-in Practice Mode ({rows_cnt} rows x {cols_cnt} cols)"
            )
            self.dataset_source_lbl.setStyleSheet(
                f"font-size: 11px; font-weight: 600; color: {pal['muted']}; border: none; background: transparent;"
            )
        self.task_instruction.setText(task.get("instruction", ""))
        target_col = task.get("target_column", "Col")
        self.target_col_badge.setText(f"Target: {target_col}")
        self._current_task_plain = (
            f"Task: {task.get('title', 'Analytical Task')} ({diff_label})\n"
            f"Target Column: {target_col}\n"
            f"{task.get('instruction', '')}"
        ).strip()

        probe_changed = (probe_id != self._loaded_probe_id) or (not self.code_editor.toPlainText().strip())
        if probe_changed:
            self._loaded_probe_id = probe_id
            dial_lvl = self.service.get_dial_state(self.active_skill_code)["level"]
            if dial_lvl == 2 and task.get("skeleton"):
                self.code_editor.setPlainText(task["skeleton"])
            else:
                self.code_editor.setPlainText(
                    f"# Active dataset available as 'df'\n"
                    f"# Task: {task.get('title', 'Analytical Task')} ({diff_label})\n"
                    f"# Target Column: {target_col}\n\n"
                )

    def set_active_skill(self, skill_code: str):
        self.active_skill_code = skill_code
        for idx in range(self.skill_combo.count()):
            if self.skill_combo.itemData(idx) == skill_code:
                self.skill_combo.setCurrentIndex(idx)
                break
        self.code_editor.clear()
        self.refresh_screen()

    def on_skill_changed(self, idx):
        self.active_skill_code = self.skill_combo.currentData()
        self.code_editor.clear()
        self.refresh_screen()

    def on_confidence_changed(self, val):
        pal = get_palette()
        labels = {
            1: ("1 - Pure Guessing (High Uncertainty)", pal["danger_text"]),
            2: ("2 - Low Confidence (Tentative)", "#EA580C" if pal["name"] == "light" else "#F97316"),
            3: ("3 - Moderate Confidence", pal["warning_text"]),
            4: ("4 - High Confidence (Confident)", pal["accent_text"]),
            5: ("5 - Absolute Certainty (Calibrated)", pal["success_text"]),
        }
        text, color = labels.get(val, (f"{val}", pal["text"]))
        self.conf_lbl.setText(text)
        self.conf_lbl.setStyleSheet(f"font-weight: 700; color: {color}; border: none; background: transparent;")

    def reset_code_editor(self):
        self._loaded_probe_id = None
        self.code_editor.clear()
        self.refresh_screen()

    def copy_task_to_clipboard(self):
        """Copy the active right-side question text cleanly to system clipboard."""
        clipboard = QApplication.clipboard()
        text_to_copy = self._current_task_plain or self.task_instruction.text()
        if clipboard is not None and text_to_copy:
            clipboard.setText(text_to_copy)
        pal = get_palette()
        self.copy_task_btn.setText("Copied")
        self.copy_task_btn.setIcon(get_icon("check_circle", pal["success_text"], 14))
        QTimer.singleShot(1500, self._restore_copy_btn_label)

    def _restore_copy_btn_label(self):
        pal = get_palette()
        self.copy_task_btn.setText("Copy")
        self.copy_task_btn.setIcon(get_icon("copy", pal["text_secondary"], 14))

    def _ask_faculty_topic_quiz(self):
        self.chat_input.setPlainText(
            f"Create a structured quiz paper with MCQs, coding tasks, and Answer Key on {self.active_skill_code}."
        )
        self.handle_ask_tutor()

    def _ask_faculty_full_exam(self):
        self.chat_input.setPlainText(
            "Create a comprehensive exam paper with Answer Key covering all 6 core skills (S1-S6)."
        )
        self.handle_ask_tutor()

    # -------------------------------------------------------------
    # Asynchronous Execution Handlers (Non-Blocking)
    # -------------------------------------------------------------
    def handle_ask_tutor(self):
        query = self.chat_input.toPlainText().strip()
        if not query:
            return

        request_owner = self._get_chat_owner_key()
        self._sync_chat_owner_session()

        pal = get_palette()
        safe_q = html.escape(query).replace("\n", "<br>")
        user_card_html = (
            f"<div style='background-color: {pal['primary_soft']}; border: 1px solid {pal['primary_soft_border']}; "
            f"border-radius: 8px; padding: 10px 14px; margin-bottom: 10px;'>"
            f"<b style='color: {pal['primary_soft_text']}; font-size: 12px;'>You:</b><br>"
            f"<span style='color: {pal['text']}; font-size: 13px;'>{safe_q}</span>"
            f"</div>"
        )
        if request_owner is not None:
            self._user_chat_snippets.setdefault(request_owner, []).append(user_card_html)
        self.chat_display.append(user_card_html)
        self.chat_input.clear()
        self.ask_btn.setEnabled(False)
        self.tutor_progress.show()

        curr_user = self.service.get_current_user() or {}
        role = self.service._get_effective_role(curr_user)
        is_student = (role == "student")

        raw_code = self.code_editor.toPlainText().strip()
        non_comment_lines = [
            ln for ln in raw_code.splitlines()
            if ln.strip() and not ln.strip().startswith("#") and "___" not in ln and "..." not in ln
        ]
        student_code = raw_code if (is_student and len(non_comment_lines) > 0) else None

        worker = Worker(
            self.service.ask_tutor,
            query=query,
            skill_code=self.active_skill_code,
            modality=self.active_modality,
            student_code=student_code
        )
        worker.signals.result.connect(lambda res, owner=request_owner: self._on_tutor_result(res, owner))
        worker.signals.error.connect(lambda err, owner=request_owner: self._on_tutor_error(err, owner))
        worker.signals.finished.connect(self._on_tutor_finished)
        self.threadpool.start(worker)

    def _on_tutor_result(self, res: dict, request_owner=None):
        pal = get_palette()
        resp_text = res.get("response", "")
        level = res.get("level", 0)
        modality = res.get("modality", "procedural").title()

        role = request_owner[1] if request_owner else self.service._get_effective_role(self.service.get_current_user())
        badge_tag = f"{role.title()} Mode" if role in ("instructor", "admin") else f"Level {level} • {modality}"

        cleaned_resp = resp_text
        cleaned_resp = re.sub(r"\\texttt\{([^}]*)\}", r"`\1`", cleaned_resp)
        cleaned_resp = re.sub(r"\\text\{([^}]*)\}", r"\1", cleaned_resp)
        cleaned_resp = cleaned_resp.replace("\\[", "").replace("\\]", "").replace("\\(", "").replace("\\)", "")
        safe_resp = html.escape(cleaned_resp).replace("\n", "<br>")
        safe_resp = re.sub(
            r"```(?:python|py|text)?(?:<br>)?(.*?)(?:<br>)?```",
            lambda m: (
                f"<pre style='background:{pal['code_bg']}; color:{pal['code_fg']}; "
                f"border:1px solid {pal['border_strong']}; padding:8px; border-radius:6px;'>{m.group(1)}</pre>"
            ),
            safe_resp,
            flags=re.IGNORECASE,
        )

        citations = res.get("rag_citations") or []
        cite_html = ""
        if citations:
            cite_str = " • ".join(html.escape(c) for c in citations[:3])
            cite_html = (
                f"<div style='margin-top: 10px; padding-top: 8px; border-top: 1px solid {pal['border']}; "
                f"font-size: 11px; color: {pal['muted']};'>"
                f"<b>RAG Grounded ({len(citations)} sources):</b> {cite_str}"
                f"</div>"
            )

        ai_card_html = (
            f"<div style='background-color: {pal['surface']}; border: 1px solid {pal['border_strong']}; "
            f"border-left: 4px solid {pal['primary']}; border-radius: 8px; padding: 12px 16px; margin-bottom: 12px;'>"
            f"<b style='color: {pal['accent_text']}; font-size: 12px;'>DataMind Co-Pilot ({badge_tag}):</b><br><br>"
            f"<span style='color: {pal['text']}; font-size: 13px;'>{safe_resp}</span>"
            f"{cite_html}"
            f"</div>"
        )
        if request_owner is not None:
            self._user_chat_snippets.setdefault(request_owner, []).append(ai_card_html)
        if request_owner is None or self._get_chat_owner_key() == request_owner:
            self.chat_display.append(ai_card_html)

    def _on_tutor_error(self, err_msg: str, request_owner=None):
        pal = get_palette()
        err_html = (
            f"<div style='background-color: {pal['danger_soft']}; border: 1px solid {pal['danger_border']}; "
            f"border-radius: 8px; padding: 10px; margin-bottom: 10px;'>"
            f"<b style='color: {pal['danger_text']};'>Error:</b> "
            f"<span style='color: {pal['text']};'>{html.escape(err_msg)}</span>"
            f"</div>"
        )
        if request_owner is not None:
            self._user_chat_snippets.setdefault(request_owner, []).append(err_html)
        if request_owner is None or self._get_chat_owner_key() == request_owner:
            self.chat_display.append(err_html)

    def _on_tutor_finished(self):
        self.ask_btn.setEnabled(True)
        self.tutor_progress.hide()

    def handle_run_code(self):
        code_str = self.code_editor.toPlainText().strip()
        if not code_str:
            self.terminal_output.setPlainText("Notice: Please write your Python solution in the workspace above before clicking Run & Verify.")
            return

        self.run_btn.setEnabled(False)
        self.terminal_output.setPlainText("Executing in isolated subprocess sandbox...")

        conf = self.conf_slider.value()
        try:
            self._current_worker = Worker(
                self.service.submit_task_attempt,
                skill_code=self.active_skill_code,
                code_str=code_str,
                confidence=conf,
                modality_used=self.active_modality
            )
            self._current_worker.signals.result.connect(self._on_run_result)
            self._current_worker.signals.error.connect(self._on_run_error)
            self._current_worker.signals.finished.connect(lambda: self.run_btn.setEnabled(True))
            self.threadpool.start(self._current_worker)
        except Exception as ex:
            self.run_btn.setEnabled(True)
            self.terminal_output.setPlainText(f"Error launching execution: {ex}")

    def _on_run_result(self, res: dict):
        self.run_btn.setEnabled(True)
        stdout_text = (res.get("stdout") or "").strip()
        printed_block = ""
        if stdout_text and stdout_text != "Execution completed successfully.":
            printed_block = f"\nPrinted Output:\n{stdout_text}"

        if res.get("is_correct"):
            new_dial = res.get("new_dial", {})
            next_task = res.get("next_task") or {}
            next_title = next_task.get("title", "New Challenge")
            next_tier = next_task.get("difficulty_label", f"Tier {next_task.get('difficulty', 1)}")
            is_indep = res.get("is_independent", True)
            out = "VERIFICATION PASSED: Mathematical ground truth satisfied.\n"
            out += f"Autonomy Dial: Level {new_dial.get('level')} | P(Success): {int(new_dial.get('probability', 0)*100)}%\n"
            out += f"Independent Streak: {new_dial.get('streak')} consecutive verified solves."
            if not is_indep:
                out += "\nNote: Co-Pilot help / copied code was used on this question — Autonomy Level & P(Success) did NOT increase. Solve a challenge independently to advance!"
            elif (res.get("dial_update") or {}).get("is_promoted"):
                out += f"\nLEVEL UP: Autonomy promoted to Level {new_dial.get('level')}!"
            if printed_block:
                out += printed_block
            if res.get("task_rotated"):
                out += f"\nNext Challenge Loaded ({next_tier}): {next_title}"
            self.terminal_output.setPlainText(out)
            self.refresh_screen()
        else:
            err = res.get("error") or "Solution did not match expected mathematical criteria."
            fail_out = f"ATTEMPT INCORRECT:\n{err}"
            if printed_block:
                fail_out += printed_block
            fail_out += "\nCurrent question preserved — fix your code and retry."
            self.terminal_output.setPlainText(fail_out)
            new_dial = res.get("new_dial", {})
            self.dial_widget.set_level(new_dial.get("level", 0), new_dial.get("probability", 0.5))

    def _on_run_error(self, err_msg: str):
        self.run_btn.setEnabled(True)
        self.terminal_output.setPlainText(f"System Error: {err_msg}")
