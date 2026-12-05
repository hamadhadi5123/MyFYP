"""
Faculty and Instructor Portal Screen for DataMind Desktop UI.
Provides cohort-level learning analytics, at-risk student monitoring,
class-wide S1-S6 skill mastery, diagnostic question bank rubrics,
and course material / lecture note upload.
Light-first consistent colors + solid vector icons.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QGridLayout, QTableWidget, QTableWidgetItem,
    QTabWidget, QHeaderView, QScrollArea, QProgressBar, QComboBox,
    QLineEdit, QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QColor
from services.app_service import AppService
from ui.pages.assessments import get_questions_for_phase
from ui.theme import get_palette
from ui.icons import get_icon, get_pixmap


class InstructorScreen(QWidget):
    """Executive Faculty Portal for Student Cohort Supervision."""

    TAB_ICONS = ["users", "progress", "assessments", "book"]

    def __init__(self, service: AppService, parent=None):
        super().__init__(parent)
        self.service = service
        self._kpi_icons: list[tuple[QLabel, str, str]] = []
        self.init_ui()
        self.apply_theme()

    def init_ui(self):
        pal = get_palette()
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(28, 28, 28, 28)
        main_layout.setSpacing(18)

        # -------------------------------------------------------------
        # Header Row
        # -------------------------------------------------------------
        header_row = QHBoxLayout()
        header_row.setSpacing(12)

        self.portal_icon_lbl = QLabel()
        self.portal_icon_lbl.setFixedSize(26, 26)
        self.portal_icon_lbl.setStyleSheet("border: none; background: transparent;")
        header_row.addWidget(self.portal_icon_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(3)
        title = QLabel("Faculty & Instructor Portal")
        title.setProperty("class", "title")
        subtitle = QLabel("Cohort Analytics, At-Risk Student Detection & Question Bank Rubrics")
        subtitle.setProperty("class", "muted")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header_row.addLayout(title_col)

        header_row.addStretch()

        self.refresh_btn = QPushButton("Refresh Cohort")
        self.refresh_btn.setProperty("class", "secondaryBtn")
        self.refresh_btn.setIconSize(QSize(15, 15))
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

        self.card_students = self._create_kpi_card("users", "Enrolled Students", "0", "Registered learner accounts", pal["primary"])
        self.card_at_risk = self._create_kpi_card("alert", "At-Risk Students", "0", "Success rate < 50% or inactive", pal["danger"])
        self.card_competence = self._create_kpi_card("target", "Class Avg. Competence", "0.0%", "Across data science tasks", pal["success"])
        self.card_level = self._create_kpi_card("gauge", "Avg. Autonomy Level", "Level 0", "Scaffolding dependence dial", pal["warning"])

        kpi_row.addWidget(self.card_students)
        kpi_row.addWidget(self.card_at_risk)
        kpi_row.addWidget(self.card_competence)
        kpi_row.addWidget(self.card_level)
        main_layout.addLayout(kpi_row)

        # -------------------------------------------------------------
        # Multi-Tab Analytics Container
        # -------------------------------------------------------------
        self.tabs = QTabWidget()
        self.tabs.setObjectName("facultyTabs")
        self.tabs.setIconSize(QSize(15, 15))
        self.tabs.tabBar().setExpanding(False)
        self.tabs.setUsesScrollButtons(True)

        # Tab 1: Student Roster & At-Risk Status
        tab_roster = QWidget()
        r_layout = QVBoxLayout(tab_roster)
        r_layout.setContentsMargins(16, 16, 16, 16)
        r_layout.setSpacing(12)

        roster_info = QLabel("<b>Student Learning Progress & At-Risk Telemetry:</b> (Real-time attempt outcomes and autonomy dial states)")
        roster_info.setProperty("class", "sectionHeader")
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
        self.tabs.addTab(tab_roster, "Cohort")

        # Tab 2: Class-Wide Skill Mastery (S1-S6)
        tab_skills_scroll = QScrollArea()
        tab_skills_scroll.setObjectName("skillsScrollArea")
        tab_skills_scroll.setWidgetResizable(True)
        tab_skills_scroll.setFrameShape(QFrame.NoFrame)
        tab_skills_scroll.setStyleSheet("QScrollArea#skillsScrollArea { background: transparent; border: none; }")

        tab_skills = QWidget()
        tab_skills.setObjectName("skillsScrollBody")
        tab_skills.setStyleSheet("QWidget#skillsScrollBody { background: transparent; }")
        sk_layout = QVBoxLayout(tab_skills)
        sk_layout.setContentsMargins(16, 16, 16, 16)
        sk_layout.setSpacing(14)

        sk_info = QLabel("<b>Class-Wide Performance Across Core Curricula Skills (S1 – S6):</b>")
        sk_info.setProperty("class", "sectionHeader")
        sk_layout.addWidget(sk_info)

        self.skills_grid = QGridLayout()
        self.skills_grid.setSpacing(14)
        sk_layout.addLayout(self.skills_grid)
        sk_layout.addStretch()

        tab_skills_scroll.setWidget(tab_skills)
        self.tabs.addTab(tab_skills_scroll, "Mastery")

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

        self.tabs.addTab(tab_qb, "Questions")

        # Tab 4: Course Material & Lecture Note Upload
        tab_mat_scroll = QScrollArea()
        tab_mat_scroll.setObjectName("materialsScrollArea")
        tab_mat_scroll.setWidgetResizable(True)
        tab_mat_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        tab_mat_scroll.setFrameShape(QFrame.NoFrame)
        tab_mat_scroll.setStyleSheet("QScrollArea#materialsScrollArea { background: transparent; border: none; }")

        tab_mat = QWidget()
        tab_mat.setObjectName("materialsScrollBody")
        tab_mat.setStyleSheet("QWidget#materialsScrollBody { background: transparent; }")
        mat_layout = QVBoxLayout(tab_mat)
        mat_layout.setContentsMargins(12, 12, 12, 12)
        mat_layout.setSpacing(12)

        mat_info_card = QFrame()
        mat_info_card.setProperty("class", "skillCardBox")
        mi_layout = QHBoxLayout(mat_info_card)
        mi_layout.setContentsMargins(14, 12, 14, 12)
        mi_layout.setSpacing(10)

        self.mat_icon_lbl = QLabel()
        self.mat_icon_lbl.setFixedSize(16, 16)
        self.mat_icon_lbl.setStyleSheet("border: none; background: transparent;")
        mi_layout.addWidget(self.mat_icon_lbl)

        self.mat_stats_lbl = QLabel("Course Knowledge Materials: Loading...")
        self.mat_stats_lbl.setWordWrap(True)
        self.mat_stats_lbl.setMinimumWidth(120)
        self.mat_stats_lbl.setStyleSheet("font-weight: 700; font-size: 13px; border: none; background: transparent;")
        mi_layout.addWidget(self.mat_stats_lbl, stretch=1)
        mat_layout.addWidget(mat_info_card)

        mat_upload_card = QFrame()
        mat_upload_card.setProperty("class", "skillCardBox")
        mu_layout = QVBoxLayout(mat_upload_card)
        mu_layout.setContentsMargins(14, 12, 14, 12)
        mu_layout.setSpacing(10)

        mu_top = QHBoxLayout()
        mu_top.setSpacing(8)
        mu_heading = QLabel("<b>Add Course Material:</b>")
        mu_heading.setStyleSheet("border: none; background: transparent;")
        mu_top.addWidget(mu_heading)
        mu_top.addStretch()

        skill_tag_lbl = QLabel("Skill:")
        skill_tag_lbl.setStyleSheet("border: none; background: transparent; font-weight: 600;")
        mu_top.addWidget(skill_tag_lbl)

        self.mat_skill_combo = QComboBox()
        self.mat_skill_combo.addItems(["GENERAL", "S1", "S2", "S3", "S4", "S5", "S6"])
        self.mat_skill_combo.setFixedSize(115, 36)
        mu_top.addWidget(self.mat_skill_combo)

        self.mat_upload_btn = QPushButton("Upload File")
        self.mat_upload_btn.setProperty("class", "secondaryBtn")
        self.mat_upload_btn.setIconSize(QSize(15, 15))
        self.mat_upload_btn.setFixedHeight(36)
        self.mat_upload_btn.setFixedWidth(145)
        self.mat_upload_btn.setToolTip("Upload .md, .txt, .csv, or .json course handouts for your class")
        self.mat_upload_btn.setCursor(Qt.PointingHandCursor)
        self.mat_upload_btn.clicked.connect(self.handle_upload_material_file)
        mu_top.addWidget(self.mat_upload_btn)
        mu_layout.addLayout(mu_top)

        note_row = QHBoxLayout()
        note_row.setSpacing(8)
        self.mat_note_title = QLineEdit()
        self.mat_note_title.setPlaceholderText("Title (e.g. Week 3 Policy)")
        self.mat_note_title.setFixedHeight(38)
        note_row.addWidget(self.mat_note_title, stretch=2)

        self.mat_note_body = QLineEdit()
        self.mat_note_body.setPlaceholderText("Paste lecture rule, hint, or grading policy...")
        self.mat_note_body.setFixedHeight(38)
        note_row.addWidget(self.mat_note_body, stretch=4)

        self.mat_add_btn = QPushButton("Add Note")
        self.mat_add_btn.setProperty("class", "primaryBtn")
        self.mat_add_btn.setIconSize(QSize(15, 15))
        self.mat_add_btn.setFixedHeight(38)
        self.mat_add_btn.setFixedWidth(145)
        self.mat_add_btn.setCursor(Qt.PointingHandCursor)
        self.mat_add_btn.clicked.connect(self.handle_ingest_material_note)
        note_row.addWidget(self.mat_add_btn)
        mu_layout.addLayout(note_row)

        self.mat_status_lbl = QLabel("")
        self.mat_status_lbl.setWordWrap(True)
        self.mat_status_lbl.hide()
        mu_layout.addWidget(self.mat_status_lbl)

        mat_layout.addWidget(mat_upload_card)

        self.mat_docs_table = QTableWidget()
        self.mat_docs_table.setColumnCount(4)
        self.mat_docs_table.setHorizontalHeaderLabels(["Material Title", "Source", "Skill", "Sections"])
        self.mat_docs_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.mat_docs_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.mat_docs_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.mat_docs_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.mat_docs_table.verticalHeader().setDefaultSectionSize(34)
        self.mat_docs_table.setAlternatingRowColors(True)
        self.mat_docs_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.mat_docs_table.setMinimumHeight(250)
        mat_layout.addWidget(self.mat_docs_table, stretch=1)

        tab_mat_scroll.setWidget(tab_mat)
        self.refresh_materials_view()
        self.tabs.addTab(tab_mat_scroll, "Course Material")

        main_layout.addWidget(self.tabs, stretch=1)

    def _create_kpi_card(self, icon_name: str, title: str, value: str, subtext: str, accent_color: str) -> QFrame:
        card = QFrame()
        card.setObjectName("kpiStripeCard")
        card.setProperty("class", "kpiCard")
        card.setStyleSheet(f"QFrame#kpiStripeCard {{ border-left: 4px solid {accent_color}; }}")
        layout = QVBoxLayout(card)
        layout.setSpacing(4)

        head_row = QHBoxLayout()
        head_row.setSpacing(6)
        icon_lbl = QLabel()
        icon_lbl.setFixedSize(15, 15)
        icon_lbl.setPixmap(get_pixmap(icon_name, accent_color, 15))
        icon_lbl.setStyleSheet("border: none; background: transparent;")
        self._kpi_icons.append((icon_lbl, icon_name, accent_color))

        t_lbl = QLabel(title)
        t_lbl.setProperty("class", "kpiTitle")
        head_row.addWidget(icon_lbl)
        head_row.addWidget(t_lbl)
        head_row.addStretch()

        v_lbl = QLabel(value)
        v_lbl.setProperty("class", "kpiVal")
        card.val_label = v_lbl

        sub_lbl = QLabel(subtext)
        sub_lbl.setProperty("class", "kpiSub")

        layout.addLayout(head_row)
        layout.addWidget(v_lbl)
        layout.addWidget(sub_lbl)
        return card

    def apply_theme(self):
        """Sync portal icons and status tinting on Light/Dark toggle."""
        pal = get_palette()
        self.portal_icon_lbl.setPixmap(get_pixmap("instructor", pal["primary"], 24))
        self.refresh_btn.setIcon(get_icon("refresh", pal["text_secondary"], 15))
        self.mat_icon_lbl.setPixmap(get_pixmap("book", pal["primary"], 16))
        self.mat_upload_btn.setIcon(get_icon("upload", pal["text_secondary"], 15))
        self.mat_add_btn.setIcon(get_icon("plus", "#FFFFFF", 15))
        self.mat_status_lbl.setStyleSheet(
            f"color: {pal['success_text']}; font-size: 12px; font-weight: 600; border: none; background: transparent;"
        )
        for idx, icon_name in enumerate(self.TAB_ICONS):
            self.tabs.setTabIcon(idx, get_icon(icon_name, pal["text_secondary"], 15))

    def refresh_screen(self):
        """Fetch real-time cohort telemetry from AppService and populate all tabs."""
        pal = get_palette()
        try:
            analytics = self.service.get_instructor_cohort_analytics()

            self.card_students.val_label.setText(str(analytics.get("total_students", 0)))
            self.card_at_risk.val_label.setText(str(analytics.get("at_risk_count", 0)))
            self.card_competence.val_label.setText(f"{analytics.get('class_avg_competence', 0.0)}%")
            self.card_level.val_label.setText(f"Level {analytics.get('class_avg_level', 0.0)}")

            roster = analytics.get("student_roster", [])
            self.roster_table.setRowCount(len(roster))

            risk_icon = get_icon("alert", pal["danger_text"], 14)
            ok_icon = get_icon("check_circle", pal["success_text"], 14)

            for row, s in enumerate(roster):
                self.roster_table.setItem(row, 0, QTableWidgetItem(str(s["id"])))
                self.roster_table.setItem(row, 1, QTableWidgetItem(s["name"]))
                self.roster_table.setItem(row, 2, QTableWidgetItem(s["email"]))
                self.roster_table.setItem(row, 3, QTableWidgetItem(f"{s['total_attempts']} attempts"))
                self.roster_table.setItem(row, 4, QTableWidgetItem(f"{s['success_rate']}%"))
                self.roster_table.setItem(row, 5, QTableWidgetItem(f"Level {s['avg_level']}"))

                status_item = QTableWidgetItem("At-Risk" if s["is_at_risk"] else "On Track")
                if s["is_at_risk"]:
                    status_item.setIcon(risk_icon)
                    status_item.setForeground(QColor(pal["danger_text"]))
                else:
                    status_item.setIcon(ok_icon)
                    status_item.setForeground(QColor(pal["success_text"]))
                self.roster_table.setItem(row, 6, status_item)

            self._render_skills_grid(analytics.get("skills_breakdown", []))
            self.refresh_question_bank_view()
            self.refresh_materials_view()

        except Exception as ex:
            import logging
            logging.getLogger(__name__).warning("Error refreshing instructor screen: %s", ex)

    def _render_skills_grid(self, skills: list):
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

            for o_idx, opt in enumerate(q.get("options", [])):
                is_correct = (o_idx == q.get("correct_index", 0))
                prefix = "[Correct]" if is_correct else "-"
                opt_lbl = QLabel(f"{prefix} {opt}")
                opt_lbl.setProperty("class", "qbOptionCorrect" if is_correct else "qbOption")
                c_layout.addWidget(opt_lbl)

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

    def refresh_materials_view(self):
        """Refresh indexed course materials and lecture notes for Faculty."""
        try:
            stats = self.service.get_rag_stats()
            self.mat_stats_lbl.setText(
                f"Active Class Knowledge Base: {stats.get('total_documents', 0)} Document(s)  •  "
                f"{stats.get('total_chunks', 0)} Indexed Course Sections (Used automatically by Student Co-Pilot)"
            )
            docs = stats.get("documents", [])
            self.mat_docs_table.setRowCount(len(docs))
            for r_idx, d in enumerate(docs):
                self.mat_docs_table.setItem(r_idx, 0, QTableWidgetItem(str(d.get("title", ""))))
                self.mat_docs_table.setItem(r_idx, 1, QTableWidgetItem(str(d.get("source_type", ""))))
                self.mat_docs_table.setItem(r_idx, 2, QTableWidgetItem(str(d.get("skill_code", "GENERAL"))))
                self.mat_docs_table.setItem(r_idx, 3, QTableWidgetItem(str(d.get("chunk_count", 0))))
        except Exception as ex:
            import logging
            logging.getLogger(__name__).warning("Error refreshing course materials view: %s", ex)

    def handle_upload_material_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Course Document",
            "",
            "Course Files (*.md *.txt *.csv *.json);;All Files (*)"
        )
        if not path:
            return
        skill_code = self.mat_skill_combo.currentText()
        res = self.service.ingest_rag_file(path, skill_code=skill_code)
        if res.get("success"):
            self.refresh_materials_view()
            self.mat_status_lbl.setText(
                f"Uploaded '{res.get('title')}' ({res.get('chunk_count')} section(s)) for {skill_code}."
            )
            self.mat_status_lbl.show()
            QMessageBox.information(
                self,
                "Course Material Added",
                f"Uploaded '{res.get('title')}' ({res.get('chunk_count')} section(s)) for {skill_code}."
            )
        else:
            QMessageBox.warning(self, "Upload Error", str(res.get("error", "Failed to add file.")))

    def handle_ingest_material_note(self):
        title = self.mat_note_title.text().strip() or "Instructor Note"
        body = self.mat_note_body.text().strip()
        if not body:
            return
        skill_code = self.mat_skill_combo.currentText()
        res = self.service.ingest_rag_text(title=title, text=body, skill_code=skill_code)
        if res.get("success"):
            self.mat_note_title.clear()
            self.mat_note_body.clear()
            self.refresh_materials_view()
            self.mat_status_lbl.setText(
                f"Added course note '{title}' ({res.get('chunk_count')} section(s)) for {skill_code}."
            )
            self.mat_status_lbl.show()
        else:
            QMessageBox.warning(self, "Error", str(res.get("error", "Failed to add course note.")))
