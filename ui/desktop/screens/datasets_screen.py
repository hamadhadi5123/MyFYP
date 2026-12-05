"""
Dataset Manager and Tabular Viewer Screen for DataMind Desktop UI.
Features:
- Native CSV file upload & registration
- Custom Pandas QAbstractTableModel for performant desktop table rendering
- High-contrast gridlines and header styling
- Live profiling summary (dimensions, missing rates, column types)
"""

from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QTableView, QFileDialog, QMessageBox, QListWidget,
    QListWidgetItem, QSplitter, QHeaderView
)
from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex, QSize, Signal
import pandas as pd
from services.app_service import AppService
from ui.theme import get_palette
from ui.icons import get_icon


class PandasTableModel(QAbstractTableModel):
    """Performant Qt table model backed by a Pandas DataFrame."""

    def __init__(self, data: pd.DataFrame):
        super().__init__()
        self._data = data

    def rowCount(self, parent=QModelIndex()):
        return len(self._data)

    def columnCount(self, parent=QModelIndex()):
        return self._data.shape[1] if not self._data.empty else 0

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        if role == Qt.DisplayRole:
            val = self._data.iat[index.row(), index.column()]
            if pd.isna(val):
                return "NaN"
            return str(val)
        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole:
            if orientation == Qt.Horizontal:
                return str(self._data.columns[section])
            if orientation == Qt.Vertical:
                idx_val = self._data.index[section]
                if isinstance(idx_val, (int, float)) or (isinstance(idx_val, str) and idx_val.isdigit()):
                    return str(int(idx_val) + 1)
                return str(idx_val)
        elif role == Qt.TextAlignmentRole:
            if orientation == Qt.Vertical:
                return int(Qt.AlignCenter)
            return int(Qt.AlignLeft | Qt.AlignVCenter)
        return None


class DatasetsScreen(QWidget):
    """Dataset manager and tabular explorer."""

    openCopilotRequested = Signal()

    def __init__(self, service: AppService, parent=None):
        super().__init__(parent)
        self.service = service
        self._last_df: pd.DataFrame | None = None
        self._last_name: str = ""
        self.init_ui()
        self.apply_theme()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(28, 28, 28, 28)
        main_layout.setSpacing(18)

        # Header Row
        header_row = QHBoxLayout()
        title_col = QVBoxLayout()
        title = QLabel("Dataset Management & Data Profiler")
        title.setProperty("class", "title")
        subtitle = QLabel("Upload and inspect clean or messy data science datasets")
        subtitle.setProperty("class", "muted")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header_row.addLayout(title_col)

        header_row.addStretch()

        self.upload_btn = QPushButton("Upload CSV / Excel")
        self.upload_btn.setProperty("class", "primaryBtn")
        self.upload_btn.setIconSize(QSize(16, 16))
        self.upload_btn.setCursor(Qt.PointingHandCursor)
        self.upload_btn.setFixedHeight(40)
        self.upload_btn.clicked.connect(self.handle_upload)
        header_row.addWidget(self.upload_btn)

        main_layout.addLayout(header_row)

        # Splitter: Left dataset list, Right table & stats
        splitter = QSplitter(Qt.Horizontal)

        # Left list Card
        left_card = QFrame()
        left_card.setProperty("class", "card")
        left_layout = QVBoxLayout(left_card)
        left_layout.setSpacing(12)
        self.lbl_list = QLabel("Registered Datasets:")
        self.lbl_list.setProperty("class", "sectionHeader")
        left_layout.addWidget(self.lbl_list)

        self.dataset_list = QListWidget()
        self.dataset_list.setIconSize(QSize(15, 15))
        self.dataset_list.itemClicked.connect(self.on_dataset_selected)
        left_layout.addWidget(self.dataset_list)

        self.apply_skills_btn = QPushButton("Apply S1-S6 Skills in Co-Pilot")
        self.apply_skills_btn.setProperty("class", "successBtn")
        self.apply_skills_btn.setIconSize(QSize(15, 15))
        self.apply_skills_btn.setCursor(Qt.PointingHandCursor)
        self.apply_skills_btn.setFixedHeight(36)
        self.apply_skills_btn.clicked.connect(self.openCopilotRequested.emit)
        left_layout.addWidget(self.apply_skills_btn)

        self.load_sample_btn = QPushButton("Switch to Practice Sample")
        self.load_sample_btn.setProperty("class", "secondaryBtn")
        self.load_sample_btn.setIconSize(QSize(15, 15))
        self.load_sample_btn.setCursor(Qt.PointingHandCursor)
        self.load_sample_btn.setFixedHeight(36)
        self.load_sample_btn.clicked.connect(self.load_sample)
        left_layout.addWidget(self.load_sample_btn)

        splitter.addWidget(left_card)

        # Right container Card
        right_card = QFrame()
        right_card.setProperty("class", "card")
        right_layout = QVBoxLayout(right_card)
        right_layout.setSpacing(12)

        # Stats banner Card
        stats_banner = QFrame()
        stats_banner.setProperty("class", "subCard")
        sb_layout = QHBoxLayout(stats_banner)
        self.stats_lbl = QLabel("Active Dataset: None")
        self.stats_lbl.setStyleSheet("font-weight: 600; font-size: 13px; border: none; background: transparent;")
        sb_layout.addWidget(self.stats_lbl)
        right_layout.addWidget(stats_banner)

        # Table View
        self.table_view = QTableView()
        self.table_view.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.table_view.verticalHeader().setDefaultAlignment(Qt.AlignCenter)
        self.table_view.verticalHeader().setDefaultSectionSize(32)
        self.table_view.verticalHeader().setMinimumSectionSize(28)
        self.table_view.setAlternatingRowColors(True)
        right_layout.addWidget(self.table_view, stretch=1)

        splitter.addWidget(right_card)
        splitter.setSizes([280, 720])

        main_layout.addWidget(splitter)

    def apply_theme(self):
        """Sync button and list icons with active Light/Dark palette."""
        pal = get_palette()
        self.upload_btn.setIcon(get_icon("upload", "#FFFFFF", 16))
        self.apply_skills_btn.setIcon(get_icon("play", "#FFFFFF", 15))
        self.load_sample_btn.setIcon(get_icon("refresh", pal["text_secondary"], 15))
        file_icon = get_icon("file", pal["primary"], 15)
        for idx in range(self.dataset_list.count()):
            self.dataset_list.item(idx).setIcon(file_icon)
        if self._last_df is not None:
            self._update_stats_banner(self._last_df, self._last_name)

    def refresh_screen(self):
        """Populate dataset list and table preview enforcing role-based visibility."""
        pal = get_palette()
        file_icon = get_icon("file", pal["primary"], 15)
        user = self.service.get_current_user() or {}
        role = self.service._get_effective_role(user)
        is_educator = role in ("instructor", "admin")

        self.lbl_list.setText("Student & Class Datasets:" if is_educator else "My Uploaded Datasets:")
        self.apply_skills_btn.setText(
            "Inspect Dataset in Faculty Co-Pilot" if is_educator else "Apply S1-S6 Skills in Co-Pilot"
        )

        self.dataset_list.clear()
        datasets = self.service.list_user_datasets()
        df, meta = self.service.get_active_dataset()
        active_id = (meta or {}).get("id")
        for d in datasets:
            ds_name = d.get("name") or d.get("original_filename") or "Dataset"
            owner_tag = ""
            if is_educator:
                owner_lbl = d.get("owner_name") or d.get("owner_email") or f"User #{d.get('user_id', '?')}"
                owner_tag = f" — Student: {owner_lbl}"
            item = QListWidgetItem(file_icon, f"{ds_name} ({d['row_count']:,} rows, {d['column_count']} cols){owner_tag}")
            item.setData(Qt.UserRole, d["id"])
            self.dataset_list.addItem(item)
            if active_id is not None and d["id"] == active_id:
                self.dataset_list.setCurrentItem(item)

        if df is not None:
            self.display_dataframe(df, meta.get("name", "Active Dataset") if meta else "Active")

    def _update_stats_banner(self, df: pd.DataFrame, name: str):
        pal = get_palette()
        missing_count = int(df.isna().sum().sum())
        mem_kb = round(df.memory_usage().sum() / 1024, 1)
        user = self.service.get_current_user() or {}
        is_educator = self.service._get_effective_role(user) in ("instructor", "admin")
        if self.service.has_active_uploaded_dataset():
            mode_tag = "Student Dataset (Faculty Review)" if is_educator else "Uploaded Dataset (S1-S6 Active)"
        else:
            mode_tag = "Default Sample"
        self.stats_lbl.setText(
            f"Active ({mode_tag}): <b style='color:{pal['accent_text']};'>{name}</b>  •  "
            f"<b style='color:{pal['text']};'>{df.shape[0]:,}</b> rows × "
            f"<b style='color:{pal['text']};'>{df.shape[1]}</b> cols  •  "
            f"Missing: <b style='color:{pal['warning_text']};'>{missing_count:,}</b>  •  "
            f"Memory: <b style='color:{pal['primary']};'>{mem_kb} KB</b>"
        )

    def display_dataframe(self, df: pd.DataFrame, name: str):
        self._last_df = df
        self._last_name = name
        model = PandasTableModel(df)
        self.table_view.setModel(model)
        self._update_stats_banner(df, name)

    def handle_upload(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open CSV or Excel Dataset",
            "",
            "Data Files (*.csv *.xlsx *.xls);;CSV Files (*.csv);;Excel Files (*.xlsx *.xls)",
        )
        if file_path:
            QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                ok, msg, _ = self.service.upload_dataset(file_path)
            finally:
                QApplication.restoreOverrideCursor()
            if ok:
                QMessageBox.information(self, "Upload Complete", f"{msg}\nAll S1-S6 Co-Pilot skills are now bound to this dataset.")
                self.refresh_screen()
            else:
                QMessageBox.warning(self, "Upload Failed", msg)

    def load_sample(self):
        self.service.clear_active_uploaded_dataset()
        self.refresh_screen()

    def reset_session_view(self):
        """Clear dataset list and table view on user sign-out."""
        self.dataset_list.clear()
        self.table_view.setModel(None)
        self._last_df = None
        self._last_name = ""
        self.stats_lbl.setText("Active Dataset: None")

    def on_dataset_selected(self, item: QListWidgetItem):
        dataset_id = item.data(Qt.UserRole)
        if dataset_id:
            ok = self.service.set_active_dataset_by_id(dataset_id)
            if ok:
                df, meta = self.service.get_active_dataset()
                if df is not None:
                    self.display_dataframe(df, meta.get("name", "Active Dataset") if meta else "Active")
