"""
Admin and Research Study Monitor Screen for DataMind Desktop UI.
Features:
- 2-Arm RCT Group Balance Monitor (Treatment vs Control)
- User & Role Management Panel (Provision Instructors / Promote / Demote)
- LLM Observability Audit Trace Inspector (llm_traces)
- Hybrid RAG Diagnostics & Benchmark Inspector
- 1-Click Anonymized CSV Research Data Export (IRB compliant)
Unified Light-first palette tokens + solid vector SVG icons.
"""

import secrets
import string
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QTableWidget, QTableWidgetItem, QFileDialog,
    QMessageBox, QHeaderView, QTabWidget, QDialog, QLineEdit,
    QComboBox, QTextEdit, QScrollArea
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QColor
from services.app_service import AppService
from services.trace import TraceLogger
from ui.theme import get_palette
from ui.icons import get_icon, get_pixmap


class RegisterInstructorDialog(QDialog):
    """Modal dialog allowing the System Admin to directly create a Teacher/Instructor account."""

    def __init__(self, service: AppService, parent=None):
        super().__init__(parent)
        self.service = service
        self.created_email = ""
        self.created_password = ""
        self.setWindowTitle("Register New Teacher (Instructor)")
        self.setFixedSize(460, 415)
        self._init_ui()

    def _init_ui(self):
        pal = get_palette()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        head_row = QHBoxLayout()
        head_row.setSpacing(10)
        head_ico = QLabel()
        head_ico.setFixedSize(22, 22)
        head_ico.setPixmap(get_pixmap("instructor", pal["primary"], 22))
        head_ico.setStyleSheet("border: none; background: transparent;")
        title = QLabel("Register Teacher / Instructor")
        title.setProperty("class", "sectionHeader")
        head_row.addWidget(head_ico)
        head_row.addWidget(title)
        head_row.addStretch()
        layout.addLayout(head_row)

        subtitle = QLabel("Directly provision a verified Faculty account. No self-signup or OTP needed.")
        subtitle.setWordWrap(True)
        subtitle.setProperty("class", "muted")
        layout.addWidget(subtitle)

        lbl_name = QLabel("Teacher Full Name:")
        lbl_name.setProperty("class", "subtitle")
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("e.g. Dr. Aftab Asghar")
        self.name_input.setFixedHeight(38)

        lbl_email = QLabel("Teacher Email:")
        lbl_email.setProperty("class", "subtitle")
        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("e.g. teacher@university.edu")
        self.email_input.setFixedHeight(38)

        lbl_pass = QLabel("Initial Password (min 8 chars, Upper + Lower + Digit):")
        lbl_pass.setProperty("class", "subtitle")
        pass_row = QHBoxLayout()
        pass_row.setSpacing(8)
        self.pass_input = QLineEdit()
        self.pass_input.setPlaceholderText("Enter or generate password")
        self.pass_input.setEchoMode(QLineEdit.Password)
        self.pass_input.setFixedHeight(38)
        pass_row.addWidget(self.pass_input, stretch=1)

        self.eye_btn = QPushButton()
        self.eye_btn.setProperty("class", "iconBtn")
        self.eye_btn.setFixedSize(38, 38)
        self.eye_btn.setIcon(get_icon("eye", pal["text_secondary"], 18))
        self.eye_btn.setIconSize(QSize(18, 18))
        self.eye_btn.setCursor(Qt.PointingHandCursor)
        self.eye_btn.clicked.connect(self._toggle_pass)
        pass_row.addWidget(self.eye_btn)

        self.gen_btn = QPushButton("Generate")
        self.gen_btn.setProperty("class", "secondaryBtn")
        self.gen_btn.setIcon(get_icon("key", pal["text_secondary"], 14))
        self.gen_btn.setIconSize(QSize(14, 14))
        self.gen_btn.setFixedHeight(38)
        self.gen_btn.setCursor(Qt.PointingHandCursor)
        self.gen_btn.clicked.connect(self._generate_password)
        pass_row.addWidget(self.gen_btn)

        self.status_lbl = QLabel("")
        self.status_lbl.setWordWrap(True)
        self.status_lbl.setStyleSheet(
            f"color: {pal['danger_text']}; font-size: 12px; font-weight: 600; background: transparent; border: none;"
        )
        self.status_lbl.hide()

        layout.addWidget(lbl_name)
        layout.addWidget(self.name_input)
        layout.addWidget(lbl_email)
        layout.addWidget(self.email_input)
        layout.addWidget(lbl_pass)
        layout.addLayout(pass_row)
        layout.addWidget(self.status_lbl)
        layout.addStretch()

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFixedHeight(40)
        cancel_btn.setProperty("class", "secondaryBtn")
        cancel_btn.setCursor(Qt.PointingHandCursor)
        cancel_btn.clicked.connect(self.reject)

        self.submit_btn = QPushButton("Register Instructor")
        self.submit_btn.setProperty("class", "primaryBtn")
        self.submit_btn.setIcon(get_icon("check_circle", "#FFFFFF", 15))
        self.submit_btn.setIconSize(QSize(15, 15))
        self.submit_btn.setFixedHeight(40)
        self.submit_btn.setCursor(Qt.PointingHandCursor)
        self.submit_btn.clicked.connect(self._handle_submit)

        btn_row.addWidget(cancel_btn, 1)
        btn_row.addWidget(self.submit_btn, 2)
        layout.addLayout(btn_row)

    def _toggle_pass(self):
        pal = get_palette()
        is_hidden = self.pass_input.echoMode() == QLineEdit.Password
        self.pass_input.setEchoMode(QLineEdit.Normal if is_hidden else QLineEdit.Password)
        self.eye_btn.setIcon(get_icon("eye_off" if is_hidden else "eye", pal["text_secondary"], 18))

    def _generate_password(self):
        pal = get_palette()
        upper = secrets.choice(string.ascii_uppercase)
        lower = secrets.choice(string.ascii_lowercase)
        digit = secrets.choice(string.digits)
        rest = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(7))
        chars = list(f"Dm{upper}{lower}{digit}{rest}")
        secrets.SystemRandom().shuffle(chars)
        pw = "".join(chars)
        self.pass_input.setText(pw)
        self.pass_input.setEchoMode(QLineEdit.Normal)
        self.eye_btn.setIcon(get_icon("eye_off", pal["text_secondary"], 18))

    def _handle_submit(self):
        name = self.name_input.text().strip()
        email = self.email_input.text().strip()
        password = self.pass_input.text()
        ok, msg, _ = self.service.register_instructor_by_admin(name, email, password)
        if ok:
            self.created_email = email
            self.created_password = password
            self.accept()
        else:
            self.status_lbl.setText(str(msg))
            self.status_lbl.show()


class AdminStudyScreen(QWidget):
    """Research RCT, User Management, and System Trace Panel."""

    TAB_ICONS = ["users", "cpu", "search"]

    def __init__(self, service: AppService, parent=None):
        super().__init__(parent)
        self.service = service
        self._arm_cards: list[QFrame] = []
        self.init_ui()
        self.apply_theme()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(16)

        # Header
        header_row = QHBoxLayout()
        title_col = QVBoxLayout()
        title = QLabel("Admin & Research Study Panel")
        title.setProperty("class", "title")
        subtitle = QLabel("User Role Management, Randomized Controlled Trial (RCT) & Telemetry Inspector")
        subtitle.setProperty("class", "muted")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header_row.addLayout(title_col)

        header_row.addStretch()

        self.export_btn = QPushButton("Export Anonymized Research CSV")
        self.export_btn.setProperty("class", "primaryBtn")
        self.export_btn.setIconSize(QSize(15, 15))
        self.export_btn.setFixedHeight(38)
        self.export_btn.setCursor(Qt.PointingHandCursor)
        self.export_btn.clicked.connect(self.handle_export)
        header_row.addWidget(self.export_btn)

        main_layout.addLayout(header_row)

        # RCT Balance Cards
        rct_row = QHBoxLayout()
        rct_row.setSpacing(14)

        self.card_treat = self._create_arm_card(
            "Treatment Arm (Adaptive Fading)",
            "Participants: 0",
            "Autonomy Dial L0–L4 active. Target: High Unaided Retention."
        )
        self.card_ctrl = self._create_arm_card(
            "Control Arm (Fixed Level 1)",
            "Participants: 0",
            "Fixed L1 scaffolding (ChatGPT baseline). Measures deskilling."
        )

        rct_row.addWidget(self.card_treat)
        rct_row.addWidget(self.card_ctrl)
        main_layout.addLayout(rct_row)

        # Tabs: Users & Teachers, LLM Audit Traces, RAG Diagnostics
        self.tabs = QTabWidget()
        self.tabs.setObjectName("adminTabs")
        self.tabs.setIconSize(QSize(15, 15))
        self.tabs.tabBar().setExpanding(False)
        self.tabs.setUsesScrollButtons(True)

        # Tab 1: User & Role Management
        user_tab = QWidget()
        ut_layout = QVBoxLayout(user_tab)
        ut_layout.setContentsMargins(16, 16, 16, 16)
        ut_layout.setSpacing(10)

        ut_header = QHBoxLayout()
        ut_lbl = QLabel("<b>Faculty Provisioning & User Role Delegation:</b> (Register Teachers or Promote/Demote users)")
        ut_lbl.setStyleSheet("border: none; background: transparent;")
        ut_header.addWidget(ut_lbl)
        ut_header.addStretch()

        self.register_teacher_btn = QPushButton("Register New Teacher")
        self.register_teacher_btn.setProperty("class", "primaryBtn")
        self.register_teacher_btn.setIconSize(QSize(15, 15))
        self.register_teacher_btn.setFixedHeight(36)
        self.register_teacher_btn.setCursor(Qt.PointingHandCursor)
        self.register_teacher_btn.clicked.connect(self.handle_open_register_teacher)
        ut_header.addWidget(self.register_teacher_btn)

        self.refresh_users_btn = QPushButton("Refresh Users")
        self.refresh_users_btn.setProperty("class", "secondaryBtn")
        self.refresh_users_btn.setIconSize(QSize(14, 14))
        self.refresh_users_btn.setFixedHeight(36)
        self.refresh_users_btn.setCursor(Qt.PointingHandCursor)
        self.refresh_users_btn.clicked.connect(self.refresh_users_table)
        ut_header.addWidget(self.refresh_users_btn)
        ut_layout.addLayout(ut_header)

        self.user_table = QTableWidget()
        self.user_table.setColumnCount(6)
        self.user_table.setHorizontalHeaderLabels([
            "ID", "Full Name", "Email", "Study Arm", "Role", "Role Action"
        ])
        self.user_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.user_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.user_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.user_table.verticalHeader().setDefaultAlignment(Qt.AlignCenter)
        self.user_table.verticalHeader().setDefaultSectionSize(42)
        self.user_table.verticalHeader().setMinimumSectionSize(36)
        ut_layout.addWidget(self.user_table)

        self.tabs.addTab(user_tab, "Users && Teachers")

        # Tab 2: LLM Observability Traces
        traces_tab = QWidget()
        tc_layout = QVBoxLayout(traces_tab)
        tc_layout.setContentsMargins(16, 16, 16, 16)
        tc_layout.setSpacing(10)

        tc_header = QHBoxLayout()
        tc_lbl = QLabel("<b>Recent LLM Observability & Leak Detection Traces:</b>")
        tc_lbl.setStyleSheet("border: none; background: transparent;")
        tc_header.addWidget(tc_lbl)
        tc_header.addStretch()

        self.refresh_traces_btn = QPushButton("Refresh Traces")
        self.refresh_traces_btn.setProperty("class", "secondaryBtn")
        self.refresh_traces_btn.setIconSize(QSize(14, 14))
        self.refresh_traces_btn.setFixedHeight(36)
        self.refresh_traces_btn.setCursor(Qt.PointingHandCursor)
        self.refresh_traces_btn.clicked.connect(self.refresh_traces_table)
        tc_header.addWidget(self.refresh_traces_btn)
        tc_layout.addLayout(tc_header)

        self.trace_table = QTableWidget()
        self.trace_table.setColumnCount(7)
        self.trace_table.setHorizontalHeaderLabels([
            "ID", "Time", "Level", "Model", "Prompt Hash", "Latency (ms)", "Leak Detected"
        ])
        self.trace_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.trace_table.verticalHeader().setDefaultAlignment(Qt.AlignCenter)
        self.trace_table.verticalHeader().setDefaultSectionSize(32)
        self.trace_table.verticalHeader().setMinimumSectionSize(28)
        tc_layout.addWidget(self.trace_table)

        self.tabs.addTab(traces_tab, "LLM Traces")

        # Tab 3: Hybrid RAG Diagnostics & Benchmark
        tab_rag_scroll = QScrollArea()
        tab_rag_scroll.setObjectName("adminRagScrollArea")
        tab_rag_scroll.setWidgetResizable(True)
        tab_rag_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        tab_rag_scroll.setFrameShape(QFrame.NoFrame)
        tab_rag_scroll.setStyleSheet("QScrollArea#adminRagScrollArea { background: transparent; border: none; }")

        tab_rag = QWidget()
        tab_rag.setObjectName("adminRagScrollBody")
        tab_rag.setStyleSheet("QWidget#adminRagScrollBody { background: transparent; }")
        rag_layout = QVBoxLayout(tab_rag)
        rag_layout.setContentsMargins(12, 12, 12, 12)
        rag_layout.setSpacing(12)

        rag_stats_card = QFrame()
        rag_stats_card.setProperty("class", "skillCardBox")
        rs_layout = QHBoxLayout(rag_stats_card)
        rs_layout.setContentsMargins(14, 10, 14, 10)
        rs_layout.setSpacing(10)

        self.rag_icon_lbl = QLabel()
        self.rag_icon_lbl.setFixedSize(16, 16)
        self.rag_icon_lbl.setStyleSheet("border: none; background: transparent;")
        rs_layout.addWidget(self.rag_icon_lbl)

        self.rag_stats_lbl = QLabel("Hybrid RAG Index: Loading...")
        self.rag_stats_lbl.setWordWrap(True)
        self.rag_stats_lbl.setMinimumWidth(120)
        self.rag_stats_lbl.setStyleSheet("font-weight: 700; font-size: 12px; border: none; background: transparent;")
        rs_layout.addWidget(self.rag_stats_lbl, stretch=1)

        self.rag_bench_btn = QPushButton("Run Benchmark")
        self.rag_bench_btn.setProperty("class", "secondaryBtn")
        self.rag_bench_btn.setIconSize(QSize(15, 15))
        self.rag_bench_btn.setFixedHeight(36)
        self.rag_bench_btn.setFixedWidth(165)
        self.rag_bench_btn.setToolTip("Evaluate Hybrid RAG Hit@3, MRR, and Skill Alignment Precision across S1-S6")
        self.rag_bench_btn.setCursor(Qt.PointingHandCursor)
        self.rag_bench_btn.clicked.connect(self.handle_run_rag_benchmark)
        rs_layout.addWidget(self.rag_bench_btn)
        rag_layout.addWidget(rag_stats_card)

        test_card = QFrame()
        test_card.setProperty("class", "skillCardBox")
        test_row = QHBoxLayout(test_card)
        test_row.setContentsMargins(14, 10, 14, 10)
        test_row.setSpacing(8)

        test_lbl = QLabel("<b>Test RAG:</b>")
        test_lbl.setStyleSheet("border: none; background: transparent;")
        test_row.addWidget(test_lbl)

        self.rag_query_input = QLineEdit()
        self.rag_query_input.setPlaceholderText("Ask any query (e.g. 'why median over mean' or 'duplicate leakage')...")
        self.rag_query_input.setFixedHeight(38)
        test_row.addWidget(self.rag_query_input, stretch=1)

        self.rag_test_skill = QComboBox()
        self.rag_test_skill.addItems(["S1", "S2", "S3", "S4", "S5", "S6"])
        self.rag_test_skill.setFixedSize(90, 38)
        test_row.addWidget(self.rag_test_skill)

        self.rag_search_btn = QPushButton("Search RAG")
        self.rag_search_btn.setProperty("class", "primaryBtn")
        self.rag_search_btn.setIconSize(QSize(15, 15))
        self.rag_search_btn.setFixedHeight(38)
        self.rag_search_btn.setFixedWidth(145)
        self.rag_search_btn.setCursor(Qt.PointingHandCursor)
        self.rag_search_btn.clicked.connect(self.handle_test_rag_retrieval)
        test_row.addWidget(self.rag_search_btn)
        rag_layout.addWidget(test_card)

        rag_split_row = QHBoxLayout()
        rag_split_row.setSpacing(12)

        self.rag_docs_table = QTableWidget()
        self.rag_docs_table.setColumnCount(4)
        self.rag_docs_table.setHorizontalHeaderLabels(["Document Title", "Type", "Skill", "Chunks"])
        self.rag_docs_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.rag_docs_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.rag_docs_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.rag_docs_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.rag_docs_table.verticalHeader().setDefaultSectionSize(34)
        self.rag_docs_table.setAlternatingRowColors(True)
        self.rag_docs_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.rag_docs_table.setMinimumHeight(210)
        rag_split_row.addWidget(self.rag_docs_table, stretch=1)

        self.rag_output_view = QTextEdit()
        self.rag_output_view.setReadOnly(True)
        self.rag_output_view.setMinimumHeight(210)
        self.rag_output_view.setStyleSheet("font-size: 12px; padding: 12px;")
        self.rag_output_view.setPlaceholderText("Click 'Search RAG' or 'Run Benchmark' to inspect BM25, Dense Cosine, and RRF scores...")
        rag_split_row.addWidget(self.rag_output_view, stretch=1)

        rag_layout.addLayout(rag_split_row, stretch=1)
        tab_rag_scroll.setWidget(tab_rag)
        self.refresh_rag_view()
        self.tabs.addTab(tab_rag_scroll, "RAG Diagnostics")

        main_layout.addWidget(self.tabs, stretch=1)

    def _create_arm_card(self, title: str, count_str: str, desc: str) -> QFrame:
        card = QFrame()
        card.setProperty("class", "card")
        cl = QVBoxLayout(card)
        cl.setSpacing(4)

        t_lbl = QLabel(f"<b>{title}</b>")
        t_lbl.setStyleSheet("border: none; background: transparent;")
        c_lbl = QLabel(count_str)
        d_lbl = QLabel(desc)
        d_lbl.setProperty("class", "muted")
        d_lbl.setWordWrap(True)

        cl.addWidget(t_lbl)
        cl.addWidget(c_lbl)
        cl.addWidget(d_lbl)
        card.count_label = c_lbl
        self._arm_cards.append(card)
        return card

    def apply_theme(self):
        """Sync buttons, arm cards, tab icons, and table role colors on Light/Dark switch."""
        pal = get_palette()
        self.export_btn.setIcon(get_icon("download", "#FFFFFF", 15))
        self.register_teacher_btn.setIcon(get_icon("plus", "#FFFFFF", 15))
        self.refresh_users_btn.setIcon(get_icon("refresh", pal["text_secondary"], 14))
        self.refresh_traces_btn.setIcon(get_icon("refresh", pal["text_secondary"], 14))
        self.rag_icon_lbl.setPixmap(get_pixmap("cpu", pal["primary"], 16))
        self.rag_bench_btn.setIcon(get_icon("play", pal["text_secondary"], 15))
        self.rag_search_btn.setIcon(get_icon("search", "#FFFFFF", 15))

        for card in self._arm_cards:
            card.count_label.setStyleSheet(
                f"font-size: 18px; font-weight: 800; color: {pal['primary']}; border: none; background: transparent;"
            )

        for idx, icon_name in enumerate(self.TAB_ICONS):
            self.tabs.setTabIcon(idx, get_icon(icon_name, pal["text_secondary"], 15))

        self.refresh_users_table()

    def refresh_screen(self):
        """Update RCT statistics, user list, audit traces, and RAG diagnostics."""
        self.refresh_study_analytics()
        self.refresh_users_table()
        self.refresh_traces_table()
        self.refresh_rag_view()

    def refresh_study_analytics(self):
        try:
            stats = self.service.get_study_analytics()
            treat_n = stats.get("treatment_users", 0)
            ctrl_n = stats.get("control_users", 0)
            self.card_treat.count_label.setText(f"Participants: {treat_n}")
            self.card_ctrl.count_label.setText(f"Participants: {ctrl_n}")
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning("Error refreshing study analytics: %s", e)

    def refresh_users_table(self):
        """Populate users table and enable role promotion/demotion with theme-safe contrast."""
        pal = get_palette()
        try:
            users = self.service.get_all_users()
            self.user_table.setRowCount(len(users))

            for row_idx, u in enumerate(users):
                u_id = u.get("id", 0)
                name = str(u.get("full_name", ""))
                email = str(u.get("email", "")).lower()
                arm = str(u.get("study_arm", "treatment")).title()
                role = str(u.get("role", "student")).lower()

                self.user_table.setItem(row_idx, 0, QTableWidgetItem(str(u_id)))
                self.user_table.setItem(row_idx, 1, QTableWidgetItem(name))
                self.user_table.setItem(row_idx, 2, QTableWidgetItem(email))
                self.user_table.setItem(row_idx, 3, QTableWidgetItem(arm))

                role_item = QTableWidgetItem()
                if email == "muhammadhamadasghar@gmail.com":
                    role_item.setText("Admin (Superadmin)")
                    role_item.setForeground(QColor(pal["warning_text"]))
                elif role == "instructor":
                    role_item.setText("Instructor (Faculty)")
                    role_item.setForeground(QColor(pal["accent_text"]))
                else:
                    role_item.setText("Student")
                    role_item.setForeground(QColor(pal["text_secondary"]))
                self.user_table.setItem(row_idx, 4, role_item)

                if email == "muhammadhamadasghar@gmail.com":
                    badge = QWidget()
                    b_lay = QHBoxLayout(badge)
                    b_lay.setContentsMargins(6, 2, 6, 2)
                    b_lay.setSpacing(5)
                    b_lay.addStretch()
                    c_ico = QLabel()
                    c_ico.setFixedSize(14, 14)
                    c_ico.setPixmap(get_pixmap("crown", pal["warning"], 14))
                    c_ico.setStyleSheet("border: none; background: transparent;")
                    lbl = QLabel("Superadmin")
                    lbl.setStyleSheet(f"color: {pal['warning_text']}; font-weight: 700; font-size: 12px; border: none; background: transparent;")
                    b_lay.addWidget(c_ico)
                    b_lay.addWidget(lbl)
                    b_lay.addStretch()
                    self.user_table.setCellWidget(row_idx, 5, badge)
                elif role == "instructor":
                    btn = QPushButton("Demote to Student")
                    btn.setProperty("class", "subtleDangerBtn")
                    btn.setCursor(Qt.PointingHandCursor)
                    btn.clicked.connect(lambda _, uid=u_id, u_name=name: self.handle_role_change(uid, u_name, "student"))
                    self.user_table.setCellWidget(row_idx, 5, btn)
                else:
                    btn = QPushButton("Promote to Instructor")
                    btn.setProperty("class", "subtleInfoBtn")
                    btn.setCursor(Qt.PointingHandCursor)
                    btn.clicked.connect(lambda _, uid=u_id, u_name=name: self.handle_role_change(uid, u_name, "instructor"))
                    self.user_table.setCellWidget(row_idx, 5, btn)

        except Exception as e:
            import logging
            logging.getLogger(__name__).warning("Error refreshing users table: %s", e)

    def handle_role_change(self, user_id: int, user_name: str, new_role: str):
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Confirm Role Change")
        msg_box.setText(f"Are you sure you want to change the role of '{user_name}' to {new_role.upper()}?")
        msg_box.setIcon(QMessageBox.Question)

        yes_btn = msg_box.addButton("Yes", QMessageBox.YesRole)
        yes_btn.setProperty("class", "primaryBtn")
        no_btn = msg_box.addButton("No", QMessageBox.NoRole)
        no_btn.setProperty("class", "secondaryBtn")
        yes_btn.setCursor(Qt.PointingHandCursor)
        no_btn.setCursor(Qt.PointingHandCursor)

        msg_box.exec()
        if msg_box.clickedButton() == yes_btn:
            ok, msg = self.service.update_user_role(user_id, new_role)
            if ok:
                QMessageBox.information(self, "Success", msg)
                self.refresh_users_table()
            else:
                QMessageBox.warning(self, "Error", msg)

    def handle_open_register_teacher(self):
        dlg = RegisterInstructorDialog(self.service, parent=self)
        if dlg.exec() == QDialog.Accepted:
            self.refresh_users_table()
            QMessageBox.information(
                self,
                "Instructor Registered",
                f"Teacher account created successfully!\n\n"
                f"Email: {dlg.created_email}\n"
                f"Password: {dlg.created_password}\n\n"
                f"The teacher can now sign in directly using these credentials."
            )

    def refresh_traces_table(self):
        try:
            traces = TraceLogger.get_recent_traces(limit=25)
            self.trace_table.setRowCount(len(traces))

            for row_idx, tr in enumerate(traces):
                self.trace_table.setItem(row_idx, 0, QTableWidgetItem(str(tr.get("id", ""))))
                self.trace_table.setItem(row_idx, 1, QTableWidgetItem(str(tr.get("created_at", ""))[:19]))
                self.trace_table.setItem(row_idx, 2, QTableWidgetItem(f"L{tr.get('level', 0)}"))
                self.trace_table.setItem(row_idx, 3, QTableWidgetItem(str(tr.get("model", ""))))
                self.trace_table.setItem(row_idx, 4, QTableWidgetItem(str(tr.get("prompt_hash", ""))))
                self.trace_table.setItem(row_idx, 5, QTableWidgetItem(f"{tr.get('latency_ms', 0)} ms"))

                leak = tr.get("leak_detected", 0)
                leak_item = QTableWidgetItem("CLEAN" if leak == 0 else "LEAK REDACTED")
                self.trace_table.setItem(row_idx, 6, leak_item)
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning("Error refreshing admin study screen traces: %s", e)

    def handle_export(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Anonymized Research CSV", "datamind_rct_study_export.csv", "CSV Files (*.csv)"
        )
        if file_path:
            ok = self.service.export_anonymized_study_csv(file_path)
            if ok:
                QMessageBox.information(
                    self,
                    "Export Successful",
                    f"De-identified RCT dataset saved to:\n{file_path}\nReady for ANCOVA & Cohen's d analysis!"
                )
            else:
                QMessageBox.warning(self, "Export Failed", "No study records available to export.")

    def refresh_rag_view(self):
        """Refresh indexed RAG documents, chunk count, and vector dimension telemetry."""
        try:
            stats = self.service.get_rag_stats()
            self.rag_stats_lbl.setText(
                f"{stats.get('retriever_mode', 'Hybrid RAG')}  •  "
                f"Docs: {stats.get('total_documents', 0)}  •  "
                f"Chunks: {stats.get('total_chunks', 0)}  •  "
                f"Vector Dim: {stats.get('vector_dimension', 0)}"
            )
            docs = stats.get("documents", [])
            self.rag_docs_table.setRowCount(len(docs))
            for r_idx, d in enumerate(docs):
                self.rag_docs_table.setItem(r_idx, 0, QTableWidgetItem(str(d.get("title", ""))))
                self.rag_docs_table.setItem(r_idx, 1, QTableWidgetItem(str(d.get("source_type", ""))))
                self.rag_docs_table.setItem(r_idx, 2, QTableWidgetItem(str(d.get("skill_code", "GENERAL"))))
                self.rag_docs_table.setItem(r_idx, 3, QTableWidgetItem(str(d.get("chunk_count", 0))))
        except Exception as ex:
            import logging
            logging.getLogger(__name__).warning("Error refreshing Admin RAG view: %s", ex)

    def handle_test_rag_retrieval(self):
        """Run live hybrid retrieval and inspect BM25, Dense SVD, and RRF scores."""
        query = self.rag_query_input.text().strip()
        if not query:
            return
        skill = self.rag_test_skill.currentText()
        res = self.service.retrieve_rag_context(query=query, skill_code=skill, top_k=5)
        md_lines = [
            f"### Hybrid RAG Retrieval Results (`{skill}`)",
            f"**Expanded Query:** `{res.expanded_query}`",
            f"**Metrics:** Vector Dim = `{res.metrics.get('vector_dim')}` | "
            f"Indexed = `{res.metrics.get('total_indexed_chunks')}` | "
            f"Live Dataset Chunks = `{res.metrics.get('live_dataset_chunks')}` | "
            f"Skill Match = `{int(res.metrics.get('skill_alignment_ratio', 0) * 100)}%`\n---",
        ]
        for idx, ch in enumerate(res.chunks, 1):
            md_lines.append(
                f"**#{idx} — {ch.get('title')}** (`{ch.get('source_type')}` • Skill `{ch.get('skill_code')}`)\n"
                f"- **Scores:** RRF = `{ch.get('rrf_score')}` | BM25 = `{ch.get('bm25_score')}` | Dense Cosine = `{ch.get('dense_score')}`\n"
                f"- **Excerpt:** {ch.get('content', '')[:320]}\n"
            )
        self.rag_output_view.setMarkdown("\n".join(md_lines))

    def handle_run_rag_benchmark(self):
        """Evaluate RAG Hit@3, MRR, and Skill Precision across S1-S6."""
        report = self.service.evaluate_rag_benchmark(top_k=3)
        md_lines = [
            "### Hybrid RAG Benchmark Evaluation (S1–S6)",
            f"- **Queries Tested:** `{report.get('total_queries')}` (English + Roman Urdu)",
            f"- **Hit Rate @ 3:** **`{report.get('hit_rate_at_k')}%`**",
            f"- **Mean Reciprocal Rank (MRR):** **`{report.get('mrr')}`**",
            f"- **Top-1 Skill Alignment Precision:** **`{report.get('top1_skill_precision')}%`**\n---",
        ]
        for item in report.get("details", []):
            badge = "[PASS]" if item.get("hit") else "[MISS]"
            md_lines.append(
                f"- **{badge}** **[{item.get('expected_skill')}]** `{item.get('query')}` -> "
                f"Rank: `{item.get('rank')}` (`{item.get('top_source')}`)"
            )
        self.rag_output_view.setMarkdown("\n".join(md_lines))
