"""
Faculty and Instructor Portal Screen for DataMind Desktop UI.
Provides cohort-level learning analytics, at-risk student monitoring,
class-wide S1-S6 skill mastery, and diagnostic question bank rubric inspection.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QGridLayout, QTableWidget, QTableWidgetItem,
    QTabWidget, QHeaderView, QScrollArea, QProgressBar, QComboBox,
    QTextEdit
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from services.app_service import AppService
from ui.pages.assessments import QUESTION_BANK, get_questions_for_phase


class InstructorScreen(QWidget):
    """Executive Faculty Portal for Student Cohort Supervision."""

    def __init__(self, service: AppService, parent=None):
        super().__init__(parent)
        self.service = service
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(28, 28, 28, 28)
        main_layout.setSpacing(18)

        # -------------------------------------------------------------
        # Header Row
        # -------------------------------------------------------------
        header_row = QHBoxLayout()
        title_col = QVBoxLayout()
        title_col.setSpacing(4)

        title = QLabel("👨‍🏫 Faculty & Instructor Portal")
        title.setProperty("class", "title")
        title.setStyleSheet("font-size: 20px; font-weight: 800;")

        subtitle = QLabel("Cohort Analytics, At-Risk Student Detection & Question Bank Rubrics")
        subtitle.setProperty("class", "muted")
        subtitle.setStyleSheet("font-size: 13px;")

        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header_row.addLayout(title_col)

        header_row.addStretch()

        self.refresh_btn = QPushButton("🔄 Refresh Cohort")
        self.refresh_btn.setProperty("class", "secondaryBtn")
        self.refresh_btn.setFixedHeight(36)
        self.refresh_btn.setCursor(Qt.PointingHandCursor)
        self.refresh_btn.clicked.connect(self.refresh_screen)
        header_row.addWidget(self.refresh_btn)

        main_layout.addLayout(header_row)

        # -------------------------------------------------------------
        # 4 Top KPI Summary Cards
        # -------------------------------------------------------------
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(14)

        self.card_students = self._create_kpi_card("👥 Enrolled Students", "0", "Registered learner accounts", "#38BDF8")
        self.card_at_risk = self._create_kpi_card("⚠️ At-Risk Students", "0", "Success rate < 50% or inactive", "#EF4444")
        self.card_competence = self._create_kpi_card("🎯 Class Avg. Competence", "0.0%", "Across data science tasks", "#10B981")
        self.card_level = self._create_kpi_card("🎛️ Avg. Autonomy Level", "Level 0", "Scaffolding dependence dial", "#8B5CF6")

        kpi_row.addWidget(self.card_students)
        kpi_row.addWidget(self.card_at_risk)
        kpi_row.addWidget(self.card_competence)
        kpi_row.addWidget(self.card_level)
        main_layout.addLayout(kpi_row)

        # -------------------------------------------------------------
        # Multi-Tab Analytics Container
        # -------------------------------------------------------------
        self.tabs = QTabWidget()

        # Tab 1: Student Roster & At-Risk Status
        tab_roster = QWidget()
        r_layout = QVBoxLayout(tab_roster)
        r_layout.setContentsMargins(16, 16, 16, 16)
        r_layout.setSpacing(12)

        roster_info = QLabel("<b>Student Learning Progress & At-Risk Telemetry:</b> (Real-time attempt outcomes and autonomy dial states)")
        roster_info.setProperty("class", "sectionHeader")
        roster_info.setStyleSheet("font-size: 12px; margin-bottom: 2px;")
        r_layout.addWidget(roster_info)

        self.roster_table = QTableWidget()
        self.roster_table.setColumnCount(7)
        self.roster_table.setHorizontalHeaderLabels([
            "ID", "Student Name", "Email Address", "Total Attempts", "Success Rate", "Avg. Autonomy", "Pedagogical Status"
        ])
        self.roster_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.roster_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.roster_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.roster_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        r_layout.addWidget(self.roster_table)
        self.tabs.addTab(tab_roster, "👥 Student Cohort Roster")

        # Tab 2: Class-Wide Skill Mastery (S1-S6)
        tab_skills_scroll = QScrollArea()
        tab_skills_scroll.setWidgetResizable(True)
        tab_skills_scroll.setFrameShape(QFrame.NoFrame)
        tab_skills_scroll.setStyleSheet("background: transparent; border: none;")

        tab_skills = QWidget()
        tab_skills.setStyleSheet("background: transparent;")
        sk_layout = QVBoxLayout(tab_skills)
        sk_layout.setContentsMargins(16, 16, 16, 16)
        sk_layout.setSpacing(14)

        sk_info = QLabel("<b>Class-Wide Performance Across Core Curricula Skills (S1 – S6):</b>")
        sk_info.setProperty("class", "sectionHeader")
        sk_info.setStyleSheet("font-size: 13px; font-weight: 700;")
        sk_layout.addWidget(sk_info)

        self.skills_grid = QGridLayout()
        self.skills_grid.setSpacing(14)
        sk_layout.addLayout(self.skills_grid)
        sk_layout.addStretch()

        tab_skills_scroll.setWidget(tab_skills)
        self.tabs.addTab(tab_skills_scroll, "📊 Class Skill Mastery (S1–S6)")

        # Tab 3: Question Bank & Rubric Inspector
        tab_qb = QWidget()
        qb_layout = QVBoxLayout(tab_qb)
        qb_layout.setContentsMargins(16, 16, 16, 16)
        qb_layout.setSpacing(12)

        ctrl_row = QHBoxLayout()
        ctrl_row.addWidget(QLabel("<b>Select Diagnostic Form:</b>"))
        self.form_combo = QComboBox()
        self.form_combo.addItems([
            "Pre-Test (Baseline Diagnostic - Form A)",
            "Post-Test (Immediate Post-Intervention - Form B)",
            "Delayed Retention Test (2-Weeks Post-Intervention - Form C)"
        ])
        self.form_combo.setFixedWidth(400)
        self.form_combo.currentIndexChanged.connect(self.refresh_question_bank_view)
        ctrl_row.addWidget(self.form_combo)
        ctrl_row.addStretch()
        qb_layout.addLayout(ctrl_row)

        self.qb_scroll = QScrollArea()
        self.qb_scroll.setWidgetResizable(True)
        self.qb_scroll.setFrameShape(QFrame.NoFrame)
        self.qb_content = QWidget()
        self.qb_scroll_layout = QVBoxLayout(self.qb_content)
        self.qb_scroll_layout.setSpacing(12)
        self.qb_scroll.setWidget(self.qb_content)
        qb_layout.addWidget(self.qb_scroll)

        self.tabs.addTab(tab_qb, "📝 Question Bank & Rubrics")

        # Tab 4: Curriculum & Pedagogical Explanations (S1–S6)
        tab_curr = QWidget()
        curr_layout = QVBoxLayout(tab_curr)
        curr_layout.setContentsMargins(16, 16, 16, 16)
        curr_layout.setSpacing(12)

        curr_ctrl_row = QHBoxLayout()
        curr_ctrl_row.addWidget(QLabel("<b>Target Curriculum Skill:</b>"))
        self.curr_skill_combo = QComboBox()
        self.curr_skill_combo.addItems([
            "S1: Missing Values Identification & Imputation",
            "S2: Deduplication & Data Integrity",
            "S3: Datatype Standardization & Parsing",
            "S4: GroupBy Aggregation & Segment Analysis",
            "S5: Outlier Detection & Threshold Filtering",
            "S6: Min-Max Feature Normalization & Scaling"
        ])
        self.curr_skill_combo.setFixedWidth(420)
        self.curr_skill_combo.currentIndexChanged.connect(self.refresh_curriculum_view)
        curr_ctrl_row.addWidget(self.curr_skill_combo)
        curr_ctrl_row.addStretch()
        curr_layout.addLayout(curr_ctrl_row)

        curr_info = QLabel("📖 <i>Review the 5 cognitive perspectives presented to learners across algorithmic, mathematical, analogical, visual, and causal modalities.</i>")
        curr_info.setProperty("class", "muted")
        curr_info.setStyleSheet("font-size: 12px; margin-bottom: 4px;")
        curr_layout.addWidget(curr_info)

        # Inner Tab Widget for the 5 Cognitive Perspectives
        self.modality_tabs = QTabWidget()
        self.mod_views = {}
        modalities = [
            ("procedural", "⚙️ Procedural (Code & Logic)"),
            ("formulaic", "📐 Formulaic (Mathematical)"),
            ("analogical", "💡 Analogical (Real-World Metaphor)"),
            ("visual", "👁️ Visual (Tabular Structures)"),
            ("causal", "🎯 Causal (Domain Consequence)")
        ]
        for mod_key, mod_title in modalities:
            mod_page = QWidget()
            mp_layout = QVBoxLayout(mod_page)
            mp_layout.setContentsMargins(12, 12, 12, 12)
            txt_edit = QTextEdit()
            txt_edit.setReadOnly(True)
            txt_edit.setStyleSheet("font-size: 13px; line-height: 1.5; padding: 10px;")
            mp_layout.addWidget(txt_edit)
            self.mod_views[mod_key] = txt_edit
            self.modality_tabs.addTab(mod_page, mod_title)

        curr_layout.addWidget(self.modality_tabs, stretch=1)
        self.refresh_curriculum_view()
        self.tabs.addTab(tab_curr, "📚 Curriculum & Explanations (S1–S6)")

        main_layout.addWidget(self.tabs, stretch=1)

    def _create_kpi_card(self, title: str, value: str, subtext: str, accent_color: str) -> QFrame:
        card = QFrame()
        card.setProperty("class", "kpiCard")
        card.setStyleSheet(f"border-left: 4px solid {accent_color};")
        layout = QVBoxLayout(card)
        layout.setSpacing(4)

        t_lbl = QLabel(title)
        t_lbl.setProperty("class", "kpiTitle")

        v_lbl = QLabel(value)
        v_lbl.setProperty("class", "kpiVal")
        card.val_label = v_lbl

        sub_lbl = QLabel(subtext)
        sub_lbl.setProperty("class", "kpiSub")

        layout.addWidget(t_lbl)
        layout.addWidget(v_lbl)
        layout.addWidget(sub_lbl)
        return card

    def refresh_screen(self):
        """Fetch real-time cohort telemetry from AppService and populate all tabs."""
        try:
            analytics = self.service.get_instructor_cohort_analytics()
            
            # Update KPI Cards
            self.card_students.val_label.setText(str(analytics.get("total_students", 0)))
            self.card_at_risk.val_label.setText(str(analytics.get("at_risk_count", 0)))
            self.card_competence.val_label.setText(f"{analytics.get('class_avg_competence', 0.0)}%")
            self.card_level.val_label.setText(f"Level {analytics.get('class_avg_level', 0.0)}")

            # Update Student Roster Table
            roster = analytics.get("student_roster", [])
            self.roster_table.setRowCount(len(roster))

            for row, s in enumerate(roster):
                self.roster_table.setItem(row, 0, QTableWidgetItem(str(s["id"])))
                self.roster_table.setItem(row, 1, QTableWidgetItem(s["name"]))
                self.roster_table.setItem(row, 2, QTableWidgetItem(s["email"]))
                self.roster_table.setItem(row, 3, QTableWidgetItem(f"{s['total_attempts']} attempts"))
                self.roster_table.setItem(row, 4, QTableWidgetItem(f"{s['success_rate']}%"))
                self.roster_table.setItem(row, 5, QTableWidgetItem(f"Level {s['avg_level']}"))

                status_item = QTableWidgetItem("⚠️ At-Risk" if s["is_at_risk"] else "✓ On Track")
                if s["is_at_risk"]:
                    status_item.setForeground(QColor("#EF4444"))
                else:
                    status_item.setForeground(QColor("#10B981"))
                self.roster_table.setItem(row, 6, status_item)

            # Update Skills Grid
            self._render_skills_grid(analytics.get("skills_breakdown", []))

            # Update Question Bank View
            self.refresh_question_bank_view()

            # Update Curriculum & Explanations View
            self.refresh_curriculum_view()

        except Exception as ex:
            import logging
            logging.getLogger(__name__).warning("Error refreshing instructor screen: %s", ex)

    def _render_skills_grid(self, skills: list):
        # Clear existing items in grid
        for i in reversed(range(self.skills_grid.count())):
            widget = self.skills_grid.itemAt(i).widget()
            if widget:
                widget.setParent(None)

        for idx, sk in enumerate(skills):
            row = idx // 2
            col = idx % 2

            box = QFrame()
            box.setProperty("class", "skillCardBox")
            box.setMinimumHeight(96)
            b_layout = QVBoxLayout(box)
            b_layout.setContentsMargins(16, 14, 16, 14)
            b_layout.setSpacing(10)

            h_row = QHBoxLayout()
            h_code = QLabel(f"<b>{sk['code']}:</b> {sk['name']}")
            h_code.setProperty("class", "skillCode")
            h_score = QLabel(f"<b>{sk['success_rate']}%</b>")
            h_score.setProperty("class", "skillScore")
            h_row.addWidget(h_code)
            h_row.addStretch()
            h_row.addWidget(h_score)
            b_layout.addLayout(h_row)

            pbar = QProgressBar()
            pbar.setProperty("class", "skillProgress")
            pbar.setValue(int(sk['success_rate']))
            pbar.setFixedHeight(8)
            pbar.setTextVisible(False)
            b_layout.addWidget(pbar)

            meta_lbl = QLabel(f"Class Attempts: {sk['total_attempts']}  •  Average Assistance Dial: Level {sk['avg_level']}")
            meta_lbl.setProperty("class", "skillMeta")
            b_layout.addWidget(meta_lbl)

            self.skills_grid.addWidget(box, row, col)

    def refresh_question_bank_view(self):
        """Render diagnostic assessment questions and rubric criteria for selected phase."""
        for i in reversed(range(self.qb_scroll_layout.count())):
            widget = self.qb_scroll_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)

        phase_name = self.form_combo.currentText()
        questions = get_questions_for_phase(phase_name)

        for q in questions:
            card = QFrame()
            card.setProperty("class", "qbCard")
            c_layout = QVBoxLayout(card)
            c_layout.setSpacing(8)

            q_title = QLabel(f"<b>[{q.get('skill_code', 'SKILL')}] Item ID: {q.get('id', 'Q')}</b>")
            q_title.setProperty("class", "qbTitle")
            c_layout.addWidget(q_title)

            prompt_text = q.get("question") or q.get("scenario") or "Assessment Question Prompt"
            q_prompt = QLabel(prompt_text)
            q_prompt.setWordWrap(True)
            q_prompt.setProperty("class", "qbPrompt")
            c_layout.addWidget(q_prompt)

            # Options
            for o_idx, opt in enumerate(q.get("options", [])):
                is_correct = (o_idx == q.get("correct_index", 0))
                opt_lbl = QLabel(f"{'✓' if is_correct else '•'} {opt}")
                opt_lbl.setProperty("class", "qbOptionCorrect" if is_correct else "qbOption")
                c_layout.addWidget(opt_lbl)

            # Rationale & Rubric Box
            rubric_box = QFrame()
            rubric_box.setProperty("class", "rubricBox")
            r_layout = QVBoxLayout(rubric_box)
            r_layout.setSpacing(4)

            r_title = QLabel("<b>Pedagogical Rationale & Diagnostic Rubric:</b>")
            r_title.setProperty("class", "rubricTitle")
            r_layout.addWidget(r_title)

            r_body = QLabel(q.get("rationale", "Standard isomorphic evaluation rationale."))
            r_body.setWordWrap(True)
            r_body.setProperty("class", "rubricBody")
            r_layout.addWidget(r_body)

            c_layout.addWidget(rubric_box)
            self.qb_scroll_layout.addWidget(card)

        self.qb_scroll_layout.addStretch()

    def refresh_curriculum_view(self):
        """Fetch and display the 5 cognitive modality explanations for the selected skill."""
        try:
            skill_text = self.curr_skill_combo.currentText()
            skill_code = skill_text.split(":")[0].strip() if ":" in skill_text else "S1"
            deck_data = self.service.get_explanation_deck(skill_code)
            cards = deck_data.get("deck", {})
            for mod_key, txt_edit in self.mod_views.items():
                content = cards.get(mod_key, "No explanation available.")
                txt_edit.setMarkdown(content)
        except Exception as ex:
            import logging
            logging.getLogger(__name__).warning("Error refreshing curriculum view: %s", ex)
