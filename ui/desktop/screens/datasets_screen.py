"""
Dataset Manager and Tabular Viewer Screen for Outgrow Desktop UI.
Features:
- Native CSV file upload & registration
- Custom Pandas QAbstractTableModel for performant desktop table rendering
- High-contrast gridlines and header styling
- Live profiling summary (dimensions, missing rates, column types)
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QTableView, QFileDialog, QMessageBox, QListWidget,
    QListWidgetItem, QSplitter, QHeaderView
)
from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex
import pandas as pd
from services.app_service import AppService
from ui.theme import is_dark_theme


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
            val = self._data.iloc[index.row(), index.column()]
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

    def __init__(self, service: AppService, parent=None):
        super().__init__(parent)
        self.service = service
        self.init_ui()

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

        self.upload_btn = QPushButton("📁  Upload CSV Dataset")
        self.upload_btn.setProperty("class", "primaryBtn")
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
        lbl_list = QLabel("Registered Datasets:")
        lbl_list.setProperty("class", "sectionHeader")
        left_layout.addWidget(lbl_list)

        self.dataset_list = QListWidget()
        self.dataset_list.itemClicked.connect(self.on_dataset_selected)
        left_layout.addWidget(self.dataset_list)

        load_sample_btn = QPushButton("Load Default Sample")
        load_sample_btn.setProperty("class", "secondaryBtn")
        load_sample_btn.clicked.connect(self.load_sample)
        left_layout.addWidget(load_sample_btn)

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
        self.stats_lbl.setStyleSheet("font-weight: 600; font-size: 13px;")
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

    def refresh_screen(self):
        """Populate dataset list and table preview."""
        self.dataset_list.clear()
        datasets = self.service.list_user_datasets()
        for d in datasets:
            item = QListWidgetItem(f"📄 {d['name']} ({d['row_count']} rows, {d['column_count']} cols)")
            item.setData(Qt.UserRole, d["id"])
            self.dataset_list.addItem(item)

        df, meta = self.service.get_active_dataset()
        if df is not None:
            self.display_dataframe(df, meta.get("name", "Active Dataset") if meta else "Active")

    def display_dataframe(self, df: pd.DataFrame, name: str):
        model = PandasTableModel(df)
        self.table_view.setModel(model)
        missing_count = int(df.isna().sum().sum())
        mem_kb = round(df.memory_usage().sum() / 1024, 1)
        dark = is_dark_theme()
        name_color = "#818CF8" if dark else "#4F46E5"
        val_color = "#FFFFFF" if dark else "#0F172A"
        warn_color = "#F59E0B" if dark else "#D97706"
        info_color = "#38BDF8" if dark else "#0284C7"
        self.stats_lbl.setText(
            f"Active: <b style='color:{name_color};'>{name}</b>  •  "
            f"<b style='color:{val_color};'>{df.shape[0]}</b> rows × <b style='color:{val_color};'>{df.shape[1]}</b> cols  •  "
            f"Missing: <b style='color:{warn_color};'>{missing_count}</b>  •  "
            f"Memory: <b style='color:{info_color};'>{mem_kb} KB</b>"
        )

    def handle_upload(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Open CSV Dataset", "", "CSV Files (*.csv)")
        if file_path:
            ok, msg, dataset_id = self.service.upload_dataset(file_path)
            if ok:
                QMessageBox.information(self, "Upload Complete", msg)
                self.refresh_screen()
            else:
                QMessageBox.warning(self, "Upload Failed", msg)

    def load_sample(self):
        df, meta = self.service.get_active_dataset()
        self.display_dataframe(df, meta.get("name", "Sample Dataset"))

    def on_dataset_selected(self, item: QListWidgetItem):
        dataset_id = item.data(Qt.UserRole)
        if dataset_id:
            ok = self.service.set_active_dataset_by_id(dataset_id)
            if ok:
                df, meta = self.service.get_active_dataset()
                if df is not None:
                    self.display_dataframe(df, meta.get("name", "Active Dataset") if meta else "Active")
