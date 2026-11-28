"""
Data Analysis page for DataMind.
Computes missing values, duplicates, and descriptive statistics using Pandas.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QPushButton, QComboBox, QScrollArea, QTableWidget,
    QTableWidgetItem, QHeaderView, QSizePolicy
)
from PySide6.QtCore import Qt, QThread
from PySide6.QtCore import Signal as pyqtSignal
from PySide6.QtGui import QFont

import pandas as pd
import numpy as np

from core.session import get_session
from database.connection import get_db_connection
from database.dataset_repository import DatasetRepository


class AnalysisWorker(QThread):
    analysis_complete = pyqtSignal(dict)
    analysis_error = pyqtSignal(str)

    def __init__(self, file_path: str, file_type: str):
        super().__init__()
        self.file_path = file_path
        self.file_type = file_type

    def run(self):
        try:
            if self.file_type == 'csv':
                df = pd.read_csv(self.file_path)
            else:
                df = pd.read_excel(self.file_path, engine='openpyxl')

            results = {}
            results['shape'] = df.shape
            results['columns'] = list(df.columns)
            results['dtypes'] = df.dtypes.astype(str).to_dict()
            results['missing'] = df.isnull().sum().to_dict()
            results['missing_pct'] = (df.isnull().sum() / len(df) * 100).round(2).to_dict()
            results['duplicates'] = int(df.duplicated().sum())
            results['memory_mb'] = round(df.memory_usage(deep=True).sum() / 1024 / 1024, 3)

            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            if numeric_cols:
                desc = df[numeric_cols].describe().round(4)
                results['describe'] = desc.to_dict()
                results['numeric_cols'] = numeric_cols
            else:
                results['describe'] = {}
                results['numeric_cols'] = []

            self.analysis_complete.emit(results)
        except Exception as ex:
            self.analysis_error.emit(str(ex))


class AnalysisPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._worker = None
        self._datasets = []
        self._build_ui()

    def _build_ui(self):
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        main = QVBoxLayout(container)
        main.setContentsMargins(32, 28, 32, 28)
        main.setSpacing(20)

        # Header
        header = QHBoxLayout()
        title = QLabel('🔬  Data Analysis')
        title.setFont(QFont('Segoe UI', 20, QFont.Weight.Bold))
        title.setObjectName('heading')
        header.addWidget(title)
        header.addStretch()
        main.addLayout(header)

        # Dataset selector row
        select_card = QFrame()
        select_card.setObjectName('card')
        select_layout = QHBoxLayout(select_card)
        select_layout.setContentsMargins(16, 14, 16, 14)

        select_lbl = QLabel('Select Dataset:')
        select_lbl.setFont(QFont('Segoe UI', 12, QFont.Weight.DemiBold))
        self._dataset_combo = QComboBox()
        self._dataset_combo.setMinimumWidth(280)
        self._dataset_combo.setMinimumHeight(38)

        self._run_btn = QPushButton('▶  Run Analysis')
        self._run_btn.setMinimumHeight(38)
        self._run_btn.setMinimumWidth(150)
        self._run_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._run_btn.clicked.connect(self._on_run_analysis)

        self._status_lbl = QLabel('')
        self._status_lbl.setObjectName('muted')

        select_layout.addWidget(select_lbl)
        select_layout.addWidget(self._dataset_combo)
        select_layout.addSpacing(12)
        select_layout.addWidget(self._run_btn)
        select_layout.addSpacing(12)
        select_layout.addWidget(self._status_lbl)
        select_layout.addStretch()
        main.addWidget(select_card)

        # Overview cards row
        self._overview_row = QHBoxLayout()
        self._overview_row.setSpacing(16)
        main.addLayout(self._overview_row)

        # Missing values table
        missing_frame = QFrame()
        missing_frame.setObjectName('card')
        missing_layout = QVBoxLayout(missing_frame)
        missing_layout.setContentsMargins(16, 14, 16, 14)
        missing_lbl = QLabel('Missing Values per Column')
        missing_lbl.setFont(QFont('Segoe UI', 13, QFont.Weight.Bold))
        missing_lbl.setObjectName('subheading')
        self._missing_table = QTableWidget()
        self._missing_table.setColumnCount(3)
        self._missing_table.setHorizontalHeaderLabels(['Column', 'Missing Count', 'Missing %'])
        self._missing_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._missing_table.setMinimumHeight(180)
        self._missing_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        missing_layout.addWidget(missing_lbl)
        missing_layout.addWidget(self._missing_table)

        # Descriptive statistics table
        desc_frame = QFrame()
        desc_frame.setObjectName('card')
        desc_layout = QVBoxLayout(desc_frame)
        desc_layout.setContentsMargins(16, 14, 16, 14)
        desc_lbl = QLabel('Descriptive Statistics (Numeric Columns)')
        desc_lbl.setFont(QFont('Segoe UI', 13, QFont.Weight.Bold))
        desc_lbl.setObjectName('subheading')
        self._desc_table = QTableWidget()
        self._desc_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._desc_table.setMinimumHeight(220)
        desc_layout.addWidget(desc_lbl)
        desc_layout.addWidget(self._desc_table)

        main.addWidget(missing_frame)
        main.addWidget(desc_frame)
        main.addStretch()

        scroll.setWidget(container)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def refresh(self):
        session = get_session()
        if not session.is_authenticated:
            return
        self._load_datasets()

    def _load_datasets(self):
        session = get_session()
        conn = get_db_connection()
        try:
            repo = DatasetRepository(conn)
            self._datasets = repo.get_all_for_user(session.user_id)
        finally:
            conn.close()

        self._dataset_combo.clear()
        if not self._datasets:
            self._dataset_combo.addItem('No datasets available — upload one first')
            self._run_btn.setEnabled(False)
        else:
            self._run_btn.setEnabled(True)
            for ds in self._datasets:
                self._dataset_combo.addItem(f"{ds['name']} ({ds['row_count']:,} rows)", ds['id'])

    def _on_run_analysis(self):
        idx = self._dataset_combo.currentIndex()
        if idx < 0 or not self._datasets:
            return
        ds = self._datasets[idx]
        self._status_lbl.setText('Running analysis...')
        self._run_btn.setEnabled(False)

        self._worker = AnalysisWorker(ds['stored_path'], ds['file_type'])
        self._worker.analysis_complete.connect(self._on_analysis_done)
        self._worker.analysis_error.connect(self._on_analysis_error)
        self._worker.start()

    def _on_analysis_done(self, results: dict):
        self._run_btn.setEnabled(True)
        rows, cols = results['shape']
        self._status_lbl.setText(
            f"Analysis complete — {rows:,} rows, {cols} columns, {results['duplicates']} duplicates"
        )

        # Overview cards
        self._clear_layout(self._overview_row)
        cards = [
            ('📐', 'Rows', f"{rows:,}", '#2563EB'),
            ('📋', 'Columns', str(cols), '#14B8A6'),
            ('❓', 'Missing Cells', str(sum(results['missing'].values())), '#F59E0B'),
            ('🔁', 'Duplicates', str(results['duplicates']), '#EF4444'),
            ('💾', 'Memory (MB)', str(results['memory_mb']), '#8B5CF6'),
        ]
        for icon, lbl, val, color in cards:
            card = QFrame()
            card.setObjectName('card')
            cl = QVBoxLayout(card)
            cl.setContentsMargins(16, 12, 16, 12)
            icon_l = QLabel(f'{icon}  {lbl}')
            icon_l.setObjectName('muted')
            val_l = QLabel(val)
            val_l.setStyleSheet(f'color: {color}; font-size: 22px; font-weight: 700; background: transparent;')
            cl.addWidget(icon_l)
            cl.addWidget(val_l)
            self._overview_row.addWidget(card)

        # Missing values table
        missing = results['missing']
        pct = results['missing_pct']
        self._missing_table.setRowCount(len(missing))
        for r, col in enumerate(missing):
            self._missing_table.setItem(r, 0, QTableWidgetItem(str(col)))
            self._missing_table.setItem(r, 1, QTableWidgetItem(str(missing[col])))
            self._missing_table.setItem(r, 2, QTableWidgetItem(f"{pct[col]}%"))

        # Descriptive stats table
        if results['describe']:
            desc = results['describe']
            stat_rows = ['count', 'mean', 'std', 'min', '25%', '50%', '75%', 'max']
            num_cols = results['numeric_cols']
            self._desc_table.setRowCount(len(stat_rows))
            self._desc_table.setColumnCount(len(num_cols))
            self._desc_table.setHorizontalHeaderLabels(num_cols)
            self._desc_table.setVerticalHeaderLabels(stat_rows)
            for c, col in enumerate(num_cols):
                for r, stat in enumerate(stat_rows):
                    val = desc.get(col, {}).get(stat, '')
                    cell_text = str(round(val, 4)) if isinstance(val, float) else str(val)
                    self._desc_table.setItem(r, c, QTableWidgetItem(cell_text))
            self._desc_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        else:
            self._desc_table.setRowCount(1)
            self._desc_table.setColumnCount(1)
            self._desc_table.setItem(0, 0, QTableWidgetItem('No numeric columns found in this dataset.'))

    def _on_analysis_error(self, error: str):
        self._run_btn.setEnabled(True)
        self._status_lbl.setText(f'Error: {error}')

    def _clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
