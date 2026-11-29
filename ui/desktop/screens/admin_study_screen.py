"""
Admin and Research Study Monitor Screen for Outgrow Desktop UI (Phase 6 & Phase 7).
Features:
- 2-Arm RCT Group Balance Monitor (Treatment vs Control)
- User & Role Management Panel (Promote to Instructor / Demote to Student)
- LLM Observability Audit Trace Inspector (llm_traces)
- 1-Click Anonymized CSV Research Data Export (IRB compliant)
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QTableWidget, QTableWidgetItem, QFileDialog,
    QMessageBox, QHeaderView, QTabWidget
)
from PySide6.QtCore import Qt
from services.app_service import AppService
from services.trace import TraceLogger
from ui.theme import is_dark_theme


class AdminStudyScreen(QWidget):
    """Research RCT, User Management, and System Trace Panel."""

    def __init__(self, service: AppService, parent=None):
        super().__init__(parent)
        self.service = service
        self.init_ui()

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

        self.export_btn = QPushButton("📊 Export Anonymized Research CSV")
        self.export_btn.setProperty("class", "primaryBtn")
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

        # Tabs for User Management vs LLM Observability Traces
        self.tabs = QTabWidget()

        # Tab 1: User & Role Management
        user_tab = QWidget()
        ut_layout = QVBoxLayout(user_tab)
        ut_layout.setContentsMargins(16, 16, 16, 16)
        ut_layout.setSpacing(10)

        ut_header = QHBoxLayout()
        ut_header.addWidget(QLabel("<b>Registered Users & Role Delegation:</b> (Promote / Demote Instructors)"))
        ut_header.addStretch()

        refresh_users_btn = QPushButton("Refresh Users")
        refresh_users_btn.setProperty("class", "secondaryBtn")
        refresh_users_btn.clicked.connect(self.refresh_users_table)
        ut_header.addWidget(refresh_users_btn)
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
        self.user_table.verticalHeader().setDefaultSectionSize(40)
        self.user_table.verticalHeader().setMinimumSectionSize(36)
        ut_layout.addWidget(self.user_table)

        self.tabs.addTab(user_tab, "👥 User & Role Management")

        # Tab 2: LLM Observability Traces
        traces_tab = QWidget()
        tc_layout = QVBoxLayout(traces_tab)
        tc_layout.setContentsMargins(16, 16, 16, 16)
        tc_layout.setSpacing(10)

        tc_header = QHBoxLayout()
        tc_header.addWidget(QLabel("<b>Recent LLM Observability & Leak Detection Traces:</b>"))
        tc_header.addStretch()

        refresh_traces_btn = QPushButton("Refresh Traces")
        refresh_traces_btn.setProperty("class", "secondaryBtn")
        refresh_traces_btn.clicked.connect(self.refresh_traces_table)
        tc_header.addWidget(refresh_traces_btn)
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

        self.tabs.addTab(traces_tab, "📊 LLM Observability Traces")

        main_layout.addWidget(self.tabs, stretch=1)

    def _create_arm_card(self, title: str, count_str: str, desc: str) -> QFrame:
        card = QFrame()
        card.setProperty("class", "card")
        cl = QVBoxLayout(card)
        cl.setSpacing(4)

        t_lbl = QLabel(f"<b>{title}</b>")
        c_lbl = QLabel(count_str)
        c_lbl.setStyleSheet("font-size: 18px; font-weight: 700; color: #6366F1;")
        d_lbl = QLabel(desc)
        d_lbl.setProperty("class", "muted")
        d_lbl.setWordWrap(True)

        cl.addWidget(t_lbl)
        cl.addWidget(c_lbl)
        cl.addWidget(d_lbl)
        card.count_label = c_lbl
        return card

    def refresh_screen(self):
        """Update RCT statistics, user list, and audit trace log table."""
        self.refresh_study_analytics()
        self.refresh_users_table()
        self.refresh_traces_table()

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
        """Populate users table and enable role promotion/demotion."""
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

                # Role display item
                role_item = QTableWidgetItem()
                if email == "muhammadhamadasghar@gmail.com":
                    role_item.setText("Admin (Superadmin)")
                    role_item.setForeground(Qt.yellow)
                elif role == "instructor":
                    role_item.setText("Instructor (Faculty)")
                    role_item.setForeground(Qt.cyan)
                else:
                    role_item.setText("Student")
                    role_item.setForeground(Qt.lightGray)
                self.user_table.setItem(row_idx, 4, role_item)

                # Action Button
                if email == "muhammadhamadasghar@gmail.com":
                    lbl = QLabel("👑 Superadmin")
                    lbl.setAlignment(Qt.AlignCenter)
                    lbl.setStyleSheet("color: #F59E0B; font-weight: 700;")
                    self.user_table.setCellWidget(row_idx, 5, lbl)
                elif role == "instructor":
                    btn = QPushButton("⬇️ Demote to Student")
                    btn.setStyleSheet("background-color: #334155; color: #F87171; border-radius: 4px; padding: 4px 10px; font-weight: 600; font-size: 11px;")
                    btn.setCursor(Qt.PointingHandCursor)
                    btn.clicked.connect(lambda _, uid=u_id, u_name=name: self.handle_role_change(uid, u_name, "student"))
                    self.user_table.setCellWidget(row_idx, 5, btn)
                else:
                    btn = QPushButton("⬆️ Promote to Instructor")
                    btn.setStyleSheet("background-color: #1E3A8A; color: #60A5FA; border-radius: 4px; padding: 4px 10px; font-weight: 600; font-size: 11px;")
                    btn.setCursor(Qt.PointingHandCursor)
                    btn.clicked.connect(lambda _, uid=u_id, u_name=name: self.handle_role_change(uid, u_name, "instructor"))
                    self.user_table.setCellWidget(row_idx, 5, btn)

        except Exception as e:
            import logging
            logging.getLogger(__name__).warning("Error refreshing users table: %s", e)

    def handle_role_change(self, user_id: int, user_name: str, new_role: str):
        msgBox = QMessageBox(self)
        msgBox.setWindowTitle("Confirm Role Change")
        msgBox.setText(f"Are you sure you want to change the role of '{user_name}' to {new_role.upper()}?")
        msgBox.setIcon(QMessageBox.Question)
        
        # High-Contrast Executive Buttons
        yes_btn = msgBox.addButton("Yes", QMessageBox.YesRole)
        no_btn = msgBox.addButton("No", QMessageBox.NoRole)
        
        dark = is_dark_theme()
        yes_btn.setStyleSheet(
            "QPushButton {"
            "   background-color: #4F46E5; color: #FFFFFF; font-weight: 800; font-size: 13px; "
            "   border-radius: 6px; border: 1.5px solid #818CF8; min-width: 80px; min-height: 28px; padding: 4px 16px;"
            "}"
            "QPushButton:hover { background-color: #4338CA; border-color: #A5B4FC; }"
            "QPushButton:pressed { background-color: #3730A3; }"
        )
        if dark:
            no_btn.setStyleSheet(
                "QPushButton {"
                "   background-color: #1E293B; color: #F8FAFC; font-weight: 700; font-size: 13px; "
                "   border-radius: 6px; border: 1.5px solid #475569; min-width: 80px; min-height: 28px; padding: 4px 16px;"
                "}"
                "QPushButton:hover { background-color: #334155; color: #FFFFFF; }"
                "QPushButton:pressed { background-color: #0F172A; }"
            )
        else:
            no_btn.setStyleSheet(
                "QPushButton {"
                "   background-color: #F1F5F9; color: #0F172A; font-weight: 700; font-size: 13px; "
                "   border-radius: 6px; border: 1.5px solid #CBD5E1; min-width: 80px; min-height: 28px; padding: 4px 16px;"
                "}"
                "QPushButton:hover { background-color: #E2E8F0; color: #0F172A; border-color: #94A3B8; }"
                "QPushButton:pressed { background-color: #CBD5E1; }"
            )
        yes_btn.setCursor(Qt.PointingHandCursor)
        no_btn.setCursor(Qt.PointingHandCursor)
        
        msgBox.exec()
        if msgBox.clickedButton() == yes_btn:
            ok, msg = self.service.update_user_role(user_id, new_role)
            if ok:
                QMessageBox.information(self, "Success", msg)
                self.refresh_users_table()
            else:
                QMessageBox.warning(self, "Error", msg)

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
