"""
Dataset Management page for DataMind.
Handles CSV/Excel file upload, dataset listing, preview, and deletion.
"""

import os
import shutil
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QPushButton, QFileDialog, QScrollArea, QTableWidget,
    QTableWidgetItem, QHeaderView, QMessageBox, QSplitter
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

import pandas as pd

from core.session import get_session
from database.connection import get_db_connection
from database.dataset_repository import DatasetRepository
import config


class DatasetPage(QWidget):
    navigate_to = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_dataset_path: str = None
        self._build_ui()

    def _build_ui(self):
        main = QVBoxLayout(self)
        main.setContentsMargins(32, 28, 32, 28)
        main.setSpacing(20)

        # Header row
        header = QHBoxLayout()
        title = QLabel("📁  Dataset Management")
        title.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        title.setObjectName("heading")

        self._upload_btn = QPushButton("⬆️  Upload Dataset")
        self._upload_btn.setMinimumHeight(42)
        self._upload_btn.setMinimumWidth(180)
        self._upload_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._upload_btn.clicked.connect(self._on_upload)

        header.addWidget(title)
        header.addStretch()
        header.addWidget(self._upload_btn)
        main.addLayout(header)

        # Status label
        self._status_lbl = QLabel("")
        self._status_lbl.setObjectName("success_label")
        self._status_lbl.setWordWrap(True)
        main.addWidget(self._status_lbl)

        # Splitter: left = list, right = preview
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(2)

        # Left: Dataset list
        left_panel = QFrame()
        left_panel.setObjectName("card")
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        list_header = QWidget()
        lh_layout = QHBoxLayout(list_header)
        lh_layout.setContentsMargins(16, 14, 16, 10)
        list_title = QLabel("Your Datasets")
        list_title.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        list_title.setObjectName("subheading")
        lh_layout.addWidget(list_title)
        left_layout.addWidget(list_header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._ds_container = QWidget()
        self._ds_layout = QVBoxLayout(self._ds_container)
        self._ds_layout.setContentsMargins(12, 8, 12, 12)
        self._ds_layout.setSpacing(8)
        self._ds_layout.addStretch()
        scroll.setWidget(self._ds_container)
        left_layout.addWidget(scroll)
        left_panel.setMinimumWidth(280)
        left_panel.setMaximumWidth(340)

        # Right: Dataset preview
        right_panel = QFrame()
        right_panel.setObjectName("card")
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(16, 16, 16, 16)
        right_layout.setSpacing(12)

        preview_header = QHBoxLayout()
        self._preview_title = QLabel("Select a dataset to preview")
        self._preview_title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        self._preview_title.setObjectName("subheading")
        self._preview_info = QLabel("")
        self._preview_info.setObjectName("muted")
        preview_header.addWidget(self._preview_title)
        preview_header.addStretch()
        preview_header.addWidget(self._preview_info)
        right_layout.addLayout(preview_header)

        self._preview_table = QTableWidget()
        self._preview_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._preview_table.setAlternatingRowColors(True)
        self._preview_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self._preview_table.verticalHeader().setDefaultSectionSize(32)
        right_layout.addWidget(self._preview_table)

        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setStretchFactor(1, 1)

        main.addWidget(splitter)

    def refresh(self):
        """Reload the datasets list from the database."""
        session = get_session()
        if not session.is_authenticated:
            return

        self._status_lbl.setText("")
        self._clear_ds_list()

        conn = get_db_connection()
        try:
            repo = DatasetRepository(conn)
            datasets = repo.get_all_for_user(session.user_id)
        finally:
            conn.close()

        if not datasets:
            empty_lbl = QLabel("No datasets yet.\nUpload a CSV or Excel file to get started.")
            empty_lbl.setObjectName("muted")
            empty_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_lbl.setWordWrap(True)
            self._ds_layout.insertWidget(0, empty_lbl)
            return

        for ds in datasets:
            self._add_dataset_row(ds)

    def _add_dataset_row(self, ds: dict):
        """Create a clickable dataset row card."""
        row = QFrame()
        row.setObjectName("card")
        row.setCursor(Qt.CursorShape.PointingHandCursor)
        row_layout = QVBoxLayout(row)
        row_layout.setContentsMargins(14, 12, 14, 12)
        row_layout.setSpacing(4)

        name_lbl = QLabel(f"{'📊' if ds['file_type'] == 'csv' else '📗'}  {ds['name']}")
        name_lbl.setFont(QFont("Segoe UI", 12, QFont.Weight.DemiBold))

        info_lbl = QLabel(
            f"{ds['row_count']:,} rows · {ds['column_count']} columns · {ds['file_type'].upper()}"
        )
        info_lbl.setObjectName("muted")

        date_row = QHBoxLayout()
        date_lbl = QLabel(f"📅 {ds['uploaded_at'][:16]}")
        date_lbl.setObjectName("muted")

        del_btn = QPushButton("🗑")
        del_btn.setObjectName("secondary_btn")
        del_btn.setFixedSize(28, 28)
        del_btn.setToolTip("Delete dataset")
        del_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        del_btn.clicked.connect(lambda checked, d=ds: self._on_delete(d))

        date_row.addWidget(date_lbl)
        date_row.addStretch()
        date_row.addWidget(del_btn)

        row_layout.addWidget(name_lbl)
        row_layout.addWidget(info_lbl)
        row_layout.addLayout(date_row)

        # Click to preview
        row.mousePressEvent = lambda event, d=ds: self._on_preview(d)

        # Insert before the stretch
        self._ds_layout.insertWidget(self._ds_layout.count() - 1, row)

    def _on_upload(self):
        """Handle file selection and upload."""
        session = get_session()
        if not session.is_authenticated:
            return

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Dataset",
            "",
            "Data Files (*.csv *.xlsx *.xls);;CSV Files (*.csv);;Excel Files (*.xlsx *.xls)"
        )
        if not file_path:
            return

        path = Path(file_path)
        file_type = path.suffix.lower().lstrip(".")

        # Validate file type
        if file_type not in ("csv", "xlsx", "xls"):
            self._show_status("Unsupported file type. Please upload CSV or Excel files.", is_error=True)
            return

        # Validate file size
        file_size = path.stat().st_size
        if file_size > config.MAX_UPLOAD_SIZE_BYTES:
            self._show_status(
                f"File too large ({file_size / 1024 / 1024:.1f} MB). Maximum allowed is 50 MB.",
                is_error=True
            )
            return

        # Load to verify readability and get dimensions
        try:
            self._show_status("Reading file...", is_error=False)
            if file_type == "csv":
                df = pd.read_csv(file_path)
            else:
                df = pd.read_excel(file_path, engine="openpyxl")

            row_count = len(df)
            col_count = len(df.columns)
        except Exception as ex:
            self._show_status(f"Could not read file: {ex}", is_error=True)
            return

        # Save physical copy to uploads directory
        safe_name = f"user{session.user_id}_{path.name}"
        dest_path = config.UPLOADS_DIR / safe_name
        try:
            shutil.copy2(file_path, dest_path)
        except Exception as ex:
            self._show_status(f"File copy failed: {ex}", is_error=True)
            return

        # Save metadata to database
        dataset_name = path.stem.replace("_", " ").replace("-", " ").title()
        conn = get_db_connection()
        try:
            repo = DatasetRepository(conn)
            repo.create_dataset(
                user_id=session.user_id,
                name=dataset_name,
                original_filename=path.name,
                stored_path=str(dest_path),
                file_type=file_type,
                row_count=row_count,
                column_count=col_count
            )
        finally:
            conn.close()

        self._show_status(
            f"✅  '{dataset_name}' uploaded successfully! ({row_count:,} rows, {col_count} columns)",
            is_error=False
        )
        self.refresh()

        # Auto-preview the uploaded dataset
        conn = get_db_connection()
        try:
            repo = DatasetRepository(conn)
            datasets = repo.get_all_for_user(session.user_id)
            if datasets:
                self._preview_data(df, datasets[0]["name"])
        finally:
            conn.close()

    def _on_delete(self, ds: dict):
        """Delete a dataset after confirmation."""
        session = get_session()
        reply = QMessageBox.question(
            self,
            "Delete Dataset",
            f"Delete '{ds['name']}'?\n\nThis will remove the dataset and its metadata permanently.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        # Remove file from disk
        try:
            if os.path.exists(ds["stored_path"]):
                os.remove(ds["stored_path"])
        except Exception:
            pass

        conn = get_db_connection()
        try:
            repo = DatasetRepository(conn)
            repo.delete_dataset(ds["id"], session.user_id)
        finally:
            conn.close()

        self._show_status(f"Dataset '{ds['name']}' deleted.", is_error=False)
        self.refresh()
        self._preview_table.setRowCount(0)
        self._preview_table.setColumnCount(0)
        self._preview_title.setText("Select a dataset to preview")
        self._preview_info.setText("")

    def _on_preview(self, ds: dict):
        """Load dataset preview into the table widget."""
        try:
            file_type = ds["file_type"].lower()
            if file_type == "csv":
                df = pd.read_csv(ds["stored_path"])
            else:
                df = pd.read_excel(ds["stored_path"], engine="openpyxl")
            self._preview_data(df, ds["name"])
        except Exception as ex:
            self._preview_title.setText(f"Preview error: {ex}")

    def _preview_data(self, df: pd.DataFrame, name: str):
        """Populate the preview table with dataframe data."""
        self._preview_title.setText(f"Preview: {name}")
        self._preview_info.setText(
            f"{len(df):,} rows × {len(df.columns)} columns"
        )
        # Show first 200 rows for performance
        preview_df = df.head(200)

        self._preview_table.setRowCount(len(preview_df))
        self._preview_table.setColumnCount(len(preview_df.columns))
        self._preview_table.setHorizontalHeaderLabels([str(c) for c in preview_df.columns])

        for i, row in enumerate(preview_df.itertuples(index=False)):
            for j, val in enumerate(row):
                item = QTableWidgetItem(str(val) if str(val) != "nan" else "—")
                item.setToolTip(str(val))
                self._preview_table.setItem(i, j, item)

        self._preview_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self._preview_table.horizontalHeader().setStretchLastSection(True)

    def _clear_ds_list(self):
        while self._ds_layout.count() > 1:  # Keep the stretch
            child = self._ds_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

    def _show_status(self, message: str, is_error: bool = False):
        self._status_lbl.setObjectName("error_label" if is_error else "success_label")
        self._status_lbl.setText(message)
        self._status_lbl.style().unpolish(self._status_lbl)
        self._status_lbl.style().polish(self._status_lbl)
