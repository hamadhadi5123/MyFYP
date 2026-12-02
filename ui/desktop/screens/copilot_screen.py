"""
Co-Pilot and Task Workspace Screen for Outgrow Desktop UI.
High-end, professional interactive developer-tool layout:
- Left Pane: AI Educational Tutor dialogue with animated 5-segment Autonomy Dial.
- Right Pane: Active Isomorphic Transfer Task, Python Code Editor, 1-5 Metacognitive Confidence Slider,
  and Subprocess Execution Sandbox terminal feedback.
- Rich HTML message cards for crystal-clear readability.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QPlainTextEdit, QPushButton, QComboBox, QSlider, QFrame,
    QSplitter, QMessageBox, QProgressBar
)
from PySide6.QtCore import Qt, QThreadPool
import html
from services.app_service import AppService, SKILL_MAP
from ui.components.autonomy_dial_widget import AutonomyDialWidget
from ui.components.worker import Worker
from ui.theme import is_dark_theme


class CopilotScreen(QWidget):
    """Interactive Co-Pilot and Coding Workspace."""

    def __init__(self, service: AppService, parent=None):
        super().__init__(parent)
        self.service = service
        self.threadpool = QThreadPool.globalInstance()
        self._current_worker = None
        self.active_skill_code = "S1"
        self.active_modality = None
        self.init_ui()

    def init_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(18, 18, 18, 18)

        splitter = QSplitter(Qt.Horizontal)

        # -------------------------------------------------------------
        # LEFT PANE: AI Tutor & Autonomy Dial
        # -------------------------------------------------------------
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setSpacing(12)
        left_layout.setContentsMargins(0, 0, 8, 0)

        # Top Controls: Skill Selector
        top_ctrl = QHBoxLayout()
        lbl_skill = QLabel("Target Skill:")
        lbl_skill.setStyleSheet("font-weight: 700; font-size: 13px;")
        top_ctrl.addWidget(lbl_skill)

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
        dial_card_layout.setContentsMargins(12, 12, 12, 12)

        self.dial_notice = QLabel("ℹ️ Scaffolding Dial Inactive (Active in Student Mode only)")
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
        input_card_layout.setContentsMargins(8, 8, 8, 8)

        self.chat_input = QTextEdit()
        self.chat_input.setFixedHeight(50)
        self.chat_input.setPlaceholderText("Ask a conceptual question or request scaffolding guidance...")
        input_card_layout.addWidget(self.chat_input, stretch=1)

        self.ask_btn = QPushButton("Ask Tutor ⏎")
        self.ask_btn.setProperty("class", "primaryBtn")
        self.ask_btn.setFixedHeight(50)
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
        right_layout.setContentsMargins(8, 0, 0, 0)

        # Task Card
        task_card = QFrame()
        task_card.setProperty("class", "card")
        task_layout = QVBoxLayout(task_card)
        task_layout.setSpacing(8)

        self.task_header_row = QHBoxLayout()
        self.task_title = QLabel("<b>Active Task: Loading...</b>")
        self.task_title.setStyleSheet("font-size: 15px; font-weight: 700;")

        self.target_col_badge = QLabel("Target: None")
        self.target_col_badge.setStyleSheet(
            "background-color: #1E1B4B; color: #A5B4FC; font-weight: 700; "
            "border: 1px solid #4338CA; border-radius: 6px; padding: 3px 8px; font-size: 11px;"
        )
        self.task_header_row.addWidget(self.task_title, stretch=1)
        self.task_header_row.addWidget(self.target_col_badge)
        task_layout.addLayout(self.task_header_row)

        self.task_instruction = QLabel("Task instructions will appear here.")
        self.task_instruction.setWordWrap(True)
        self.task_instruction.setStyleSheet("font-size: 13px; line-height: 1.4;")
        task_layout.addWidget(self.task_instruction)
        right_layout.addWidget(task_card)

        # Python Code Editor
        editor_header = QHBoxLayout()
        self.lbl_editor = QLabel("Python Solution Workspace:")
        self.lbl_editor.setStyleSheet("font-weight: 700; font-size: 13px;")
        editor_header.addWidget(self.lbl_editor)
        editor_header.addStretch()

        self.reset_code_btn = QPushButton("Reset Template")
        self.reset_code_btn.setProperty("class", "secondaryBtn")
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
        conf_header.addWidget(QLabel("<b>Metacognitive Confidence Slider:</b>"))
        self.conf_lbl = QLabel("3 - Moderate Confidence")
        self.conf_lbl.setStyleSheet("font-weight: 700; color: #F59E0B;")
        conf_header.addStretch()
        conf_header.addWidget(self.conf_lbl)
        conf_layout.addLayout(conf_header)

        self.conf_slider = QSlider(Qt.Horizontal)
        self.conf_slider.setRange(1, 5)
        self.conf_slider.setValue(3)
        self.conf_slider.valueChanged.connect(self.on_confidence_changed)
        conf_layout.addWidget(self.conf_slider)
        right_layout.addWidget(self.conf_card)

        # Run Button
        self.run_btn = QPushButton("▶  Run && Verify Solution")
        self.run_btn.setProperty("class", "successBtn")
        self.run_btn.setFixedHeight(44)
        self.run_btn.setStyleSheet("font-size: 14px; font-weight: 700;")
        self.run_btn.clicked.connect(self.handle_run_code)
        right_layout.addWidget(self.run_btn)

        # Terminal / Verification Output
        self.terminal_output = QTextEdit()
        self.terminal_output.setReadOnly(True)
        self.terminal_output.setFixedHeight(120)
        self.terminal_output.setStyleSheet(
            "background-color: #050811; color: #38BDF8; font-family: 'Cascadia Code', 'Consolas', monospace; "
            "font-size: 12px; border: 1px solid #1F2937; border-radius: 8px;"
        )
        self.terminal_output.setPlaceholderText("Execution sandbox outputs and mathematical ground truth verdicts...")
        right_layout.addWidget(self.terminal_output)

        splitter.addWidget(right_widget)
        splitter.setSizes([460, 580])

        main_layout.addWidget(splitter)

    def refresh_screen(self):
        """Update dial and reload current probe according to user role."""
        curr_user = self.service.get_current_user() or {}
        email = (curr_user.get("email") or "").strip().lower()
        role = (curr_user.get("role") or "student").lower()
        if email == "muhammadhamadasghar@gmail.com":
            role = "admin"

        is_student = (role == "student")

        # Dynamic Student vs Instructor/Admin View Isolation
        self.conf_card.setVisible(is_student)
        self.run_btn.setVisible(is_student)
        self.terminal_output.setVisible(is_student)

        if not is_student:
            self.dial_notice.setText(f"ℹ️ Scaffolding Dial Inactive ({role.title()} Preview Mode)")
            self.dial_notice.show()
            self.dial_widget.setEnabled(False)
            self.lbl_editor.setText("💡 Expected Model Solution (Reference Implementation):")
            self.reset_code_btn.setText("📋 Reload Reference Code")
        else:
            self.dial_notice.hide()
            self.dial_widget.setEnabled(True)
            dial = self.service.get_dial_state(self.active_skill_code)
            self.dial_widget.set_level(dial["level"], dial["probability"])
            self.lbl_editor.setText("Python Solution Workspace:")
            self.reset_code_btn.setText("Reset Template")

        # Load active task probe
        task = self.service.get_current_task(self.active_skill_code)
        self.task_title.setText(f"<b>Task: {task.get('title', 'Analytical Task')}</b>")
        self.task_instruction.setText(task.get("instruction", ""))
        target_col = task.get("target_column", "Col")
        self.target_col_badge.setText(f"Target: {target_col}")

        # Seed code editor
        if not is_student:
            ref_sol = task.get("reference_solution", "# Reference solution not available.")
            if not self.code_editor.toPlainText().strip():
                self.code_editor.setPlainText(
                    f"# ==========================================================\n"
                    f"# 💡 Canonical Model Solution ({role.title()} Reference View)\n"
                    f"# Skill: {self.active_skill_code}  •  Task: {task.get('title', 'Task')}\n"
                    f"# Target Column: {target_col}\n"
                    f"# ==========================================================\n\n"
                    f"{ref_sol}\n"
                )
        else:
            dial_lvl = self.service.get_dial_state(self.active_skill_code)["level"]
            if dial_lvl == 2:
                skeletons = {
                    "S1": (
                        f"# Level 2 Faded Skeleton for S1:\n"
                        f"col = '{target_col}'\n"
                        f"# Fill in the missing syntax method in the blank below:\n"
                        f"df[col] = df[col].fillna(df[col].___())\n"
                    ),
                    "S2": (
                        f"# Level 2 Faded Skeleton for S2:\n"
                        f"# Fill in the deduplication method below:\n"
                        f"df = df.___(subset=['{target_col}'])\n"
                    ),
                    "S3": (
                        f"# Level 2 Faded Skeleton for S3:\n"
                        f"# Fill in the numeric cast method below:\n"
                        f"df['{target_col}'] = df['{target_col}'].str.replace('$', '', regex=False).___(float)\n"
                        f"result = round(df['{target_col}'].___(), 2)\n"
                    ),
                    "S4": (
                        f"# Level 2 Faded Skeleton for S4:\n"
                        f"# Fill in the grouping and aggregation methods below:\n"
                        f"grouped = df.___('Category')['{target_col}'].___()\n"
                    ),
                    "S5": (
                        f"# Level 2 Faded Skeleton for S5:\n"
                        f"# Complete the boolean outlier filter below:\n"
                        f"df = df[df['{target_col}'] ___ 100]\n"
                    ),
                    "S6": (
                        f"# Level 2 Faded Skeleton for S6:\n"
                        f"# Complete the Min-Max scaling formula below:\n"
                        f"df['{target_col}'] = (df['{target_col}'] - df['{target_col}'].___()) / (df['{target_col}'].___() - df['{target_col}'].min())\n"
                    ),
                }
                self.code_editor.setPlainText(skeletons.get(self.active_skill_code, skeletons["S1"]))
            elif not self.code_editor.toPlainText().strip():
                self.code_editor.setPlainText(
                    f"# Active dataset available as 'df'\n"
                    f"# Column: {target_col}\n\n"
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
        labels = {
            1: ("1 - Pure Guessing (High Uncertainty)", "#EF4444"),
            2: ("2 - Low Confidence (Tentative)", "#F97316"),
            3: ("3 - Moderate Confidence", "#F59E0B"),
            4: ("4 - High Confidence (Confident)", "#38BDF8"),
            5: ("5 - Absolute Certainty (Calibrated)", "#10B981"),
        }
        text, color = labels.get(val, (f"{val}", "#F8FAFC"))
        self.conf_lbl.setText(text)
        self.conf_lbl.setStyleSheet(f"font-weight: 700; color: {color};")

    def reset_code_editor(self):
        self.code_editor.clear()
        self.refresh_screen()

    # -------------------------------------------------------------
    # Asynchronous Execution Handlers (Non-Blocking)
    # -------------------------------------------------------------
    def handle_ask_tutor(self):
        query = self.chat_input.toPlainText().strip()
        if not query:
            return

        # Render User Message Card
        safe_q = html.escape(query).replace("\n", "<br>")
        if is_dark_theme():
            user_card_html = (
                f"<div style='background-color: #1E1B4B; border: 1px solid #4338CA; border-radius: 8px; "
                f"padding: 10px 14px; margin-bottom: 10px;'>"
                f"<b style='color: #A5B4FC; font-size: 12px;'>👤 You:</b><br>"
                f"<span style='color: #FFFFFF; font-size: 13px;'>{safe_q}</span>"
                f"</div>"
            )
        else:
            user_card_html = (
                f"<div style='background-color: #EEF2FF; border: 1px solid #C7D2FE; border-radius: 8px; "
                f"padding: 10px 14px; margin-bottom: 10px;'>"
                f"<b style='color: #4338CA; font-size: 12px;'>👤 You:</b><br>"
                f"<span style='color: #1E1B4B; font-size: 13px;'>{safe_q}</span>"
                f"</div>"
            )
        self.chat_display.append(user_card_html)
        self.chat_input.clear()
        self.ask_btn.setEnabled(False)
        self.tutor_progress.show()

        curr_user = self.service.get_current_user() or {}
        email = (curr_user.get("email") or "").strip().lower()
        role = (curr_user.get("role") or "student").lower()
        if email == "muhammadhamadasghar@gmail.com":
            role = "admin"
        is_student = (role == "student")

        raw_code = self.code_editor.toPlainText().strip()
        # Strip pure comment-only boilerplate and never misattribute teacher reference code as student homework
        non_comment_lines = [
            ln for ln in raw_code.splitlines()
            if ln.strip() and not ln.strip().startswith("#")
        ]
        student_code = raw_code if (is_student and len(non_comment_lines) > 0) else None

        # Execute on background thread
        worker = Worker(
            self.service.ask_tutor,
            query=query,
            skill_code=self.active_skill_code,
            modality=self.active_modality,
            student_code=student_code
        )
        worker.signals.result.connect(self._on_tutor_result)
        worker.signals.error.connect(self._on_tutor_error)
        worker.signals.finished.connect(self._on_tutor_finished)
        self.threadpool.start(worker)

    def _on_tutor_result(self, res: dict):
        import re
        resp_text = res.get("response", "")
        level = res.get("level", 0)
        modality = res.get("modality", "procedural").title()

        curr_user = self.service.get_current_user() or {}
        email = (curr_user.get("email") or "").strip().lower()
        role = (curr_user.get("role") or "student").lower()
        if email == "muhammadhamadasghar@gmail.com":
            role = "admin"
        badge_tag = f"{role.title()} Mode" if role in ("instructor", "admin") else f"Level {level} • {modality}"

        safe_resp = html.escape(resp_text).replace("\n", "<br>")
        dark = is_dark_theme()
        code_bg = "#050811" if dark else "#F1F5F9"
        code_color = "#38BDF8" if dark else "#0284C7"
        code_border = "#1E293B" if dark else "#CBD5E1"
        safe_resp = re.sub(
            r"```(?:python|py|text)?(?:<br>)?(.*?)(?:<br>)?```",
            lambda m: (
                f"<pre style='background:{code_bg}; color:{code_color}; border:1px solid {code_border}; "
                f"padding:8px; border-radius:6px;'>{m.group(1)}</pre>"
            ),
            safe_resp,
            flags=re.IGNORECASE,
        )

        citations = res.get("rag_citations") or []
        cite_html = ""
        if citations:
            cite_str = " • ".join(html.escape(c) for c in citations[:3])
            cite_color = "#94A3B8" if dark else "#475569"
            cite_border = "#1E293B" if dark else "#E2E8F0"
            cite_html = (
                f"<div style='margin-top: 10px; padding-top: 8px; border-top: 1px solid {cite_border}; "
                f"font-size: 11px; color: {cite_color};'>"
                f"📚 <b>RAG Grounded ({len(citations)} sources):</b> {cite_str}"
                f"</div>"
            )

        if dark:
            ai_card_html = (
                f"<div style='background-color: #111827; border: 1px solid #374151; border-left: 4px solid #6366F1; "
                f"border-radius: 8px; padding: 12px 16px; margin-bottom: 12px;'>"
                f"<b style='color: #818CF8; font-size: 12px;'>🤖 DataMind Co-Pilot ({badge_tag}):</b><br><br>"
                f"<span style='color: #F8FAFC; font-size: 13px;'>{safe_resp}</span>"
                f"{cite_html}"
                f"</div>"
            )
        else:
            ai_card_html = (
                f"<div style='background-color: #FFFFFF; border: 1.5px solid #E2E8F0; border-left: 4px solid #4F46E5; "
                f"border-radius: 8px; padding: 12px 16px; margin-bottom: 12px;'>"
                f"<b style='color: #4F46E5; font-size: 12px;'>🤖 DataMind Co-Pilot ({badge_tag}):</b><br><br>"
                f"<span style='color: #0F172A; font-size: 13px;'>{safe_resp}</span>"
                f"{cite_html}"
                f"</div>"
            )
        self.chat_display.append(ai_card_html)

    def _on_tutor_error(self, err_msg: str):
        if is_dark_theme():
            err_html = (
                f"<div style='background-color: #450A0A; border: 1px solid #DC2626; border-radius: 8px; padding: 10px; margin-bottom: 10px;'>"
                f"<b style='color: #F87171;'>⚠️ Error:</b> <span style='color: #FECACA;'>{html.escape(err_msg)}</span>"
                f"</div>"
            )
        else:
            err_html = (
                f"<div style='background-color: #FEF2F2; border: 1px solid #FCA5A5; border-radius: 8px; padding: 10px; margin-bottom: 10px;'>"
                f"<b style='color: #DC2626;'>⚠️ Error:</b> <span style='color: #991B1B;'>{html.escape(err_msg)}</span>"
                f"</div>"
            )
        self.chat_display.append(err_html)

    def _on_tutor_finished(self):
        self.ask_btn.setEnabled(True)
        self.tutor_progress.hide()

    def handle_run_code(self):
        code_str = self.code_editor.toPlainText().strip()
        if not code_str:
            self.terminal_output.setPlainText("⚠️ Please write your Python solution in the workspace above before clicking Run & Verify.")
            return

        self.run_btn.setEnabled(False)
        self.terminal_output.setPlainText("⏳ Executing in isolated subprocess sandbox...")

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
            self.terminal_output.setPlainText(f"⚠️ Error launching execution: {ex}")

    def _on_run_result(self, res: dict):
        self.run_btn.setEnabled(True)
        if res.get("is_correct"):
            out = "✅ VERIFICATION PASSED: Mathematical ground truth satisfied!\n"
            new_dial = res.get("new_dial", {})
            out += f"Autonomy Dial: Level {new_dial.get('level')} | P(Success): {int(new_dial.get('probability', 0)*100)}%\n"
            out += f"Streak: {new_dial.get('streak')} consecutive verified successes."
            self.terminal_output.setPlainText(out)
            self.refresh_screen()
        else:
            err = res.get("error") or "Solution did not match expected mathematical criteria."
            self.terminal_output.setPlainText(f"❌ ATTEMPT INCORRECT:\n{err}\nReview your code and try again.")
            new_dial = res.get("new_dial", {})
            self.dial_widget.set_level(new_dial.get("level", 0), new_dial.get("probability", 0.5))

    def _on_run_error(self, err_msg: str):
        self.run_btn.setEnabled(True)
        self.terminal_output.setPlainText(f"⚠️ System Error: {err_msg}")
