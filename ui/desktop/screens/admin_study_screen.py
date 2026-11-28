"""
Admin and Research Study Monitor Screen for Outgrow Desktop UI (Phase 6 & Phase 7).
Features:
- 2-Arm RCT Group Balance Monitor (Treatment vs Control)
- LLM Observability Audit Trace Inspector (llm_traces)
- 1-Click Anonymized CSV Research Data Export (IRB compliant)
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QTableWidget, QTableWidgetItem, QFileDialog,
    QMessageBox, QHeaderView
)
from PySide6.QtCore import Qt
from services.app_service import AppService
from services.trace import TraceLogger


class AdminStudyScreen(QWidget):
    """Research RCT and System Trace Panel."""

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
        title = QLabel("Research Study Panel & Audit Traces")
        title.setProperty("class", "title")
        subtitle = QLabel("Between-Subject Randomized Controlled Trial (RCT) & Telemetry Inspector")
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

        # Section: Audit Traces
        traces_card = QFrame()
        traces_card.setProperty("class", "card")
        tc_layout = QVBoxLayout(traces_card)
        tc_layout.setSpacing(8)

        tc_header = QHBoxLayout()
        tc_header.addWidget(QLabel("<b>Recent LLM Observability & Leak Detection Traces:</b>"))
        tc_header.addStretch()

        refresh_traces_btn = QPushButton("Refresh Traces")
        refresh_traces_btn.setProperty("class", "secondaryBtn")
        refresh_traces_btn.clicked.connect(self.refresh_screen)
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
        tc_layout.addWidget(self.trace_table, stretch=1)

        main_layout.addWidget(traces_card, stretch=1)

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
        """Update RCT statistics and audit trace log table."""
        try:
            stats = self.service.get_study_analytics()
            treat_n = stats.get("treatment_users", 0)
            ctrl_n = stats.get("control_users", 0)

            self.card_treat.count_label.setText(f"Participants: {treat_n}")
            self.card_ctrl.count_label.setText(f"Participants: {ctrl_n}")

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
            logging.getLogger(__name__).warning("Error refreshing admin study screen: %s", e)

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
