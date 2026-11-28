"""
Visualization page — embeds Matplotlib charts in PySide6.
Supports Bar, Histogram, Pie, Scatter, Box, and Correlation Heatmap.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QPushButton, QComboBox, QSizePolicy
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Qt5Agg')
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from core.session import get_session
from database.connection import get_db_connection
from database.dataset_repository import DatasetRepository


class MplCanvas(FigureCanvas):
    def __init__(self, width=8, height=5, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self._set_dark()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def _set_dark(self):
        self.fig.patch.set_facecolor('#1E293B')
        self.axes.set_facecolor('#0F172A')
        self.axes.tick_params(colors='#94A3B8')
        for spine in self.axes.spines.values():
            spine.set_edgecolor('#334155')

    def reset_colors(self):
        self._set_dark()


class VisualizationPage(QWidget):
    CHART_TYPES = ['Bar Chart', 'Histogram', 'Pie Chart', 'Scatter Plot', 'Box Plot', 'Correlation Heatmap']

    def __init__(self, parent=None):
        super().__init__(parent)
        self._datasets = []
        self._df = None
        self._build_ui()

    def _build_ui(self):
        main = QVBoxLayout(self)
        main.setContentsMargins(32, 28, 32, 28)
        main.setSpacing(16)

        title = QLabel('📈  Data Visualization')
        title.setFont(QFont('Segoe UI', 20, QFont.Weight.Bold))
        title.setObjectName('heading')
        main.addWidget(title)

        # Controls bar
        controls = QFrame()
        controls.setObjectName('card')
        ctrl_layout = QHBoxLayout(controls)
        ctrl_layout.setContentsMargins(16, 12, 16, 12)
        ctrl_layout.setSpacing(10)

        self._ds_combo = QComboBox()
        self._ds_combo.setMinimumHeight(36)
        self._ds_combo.setMinimumWidth(180)
        self._ds_combo.currentIndexChanged.connect(self._on_dataset_selected)

        self._chart_combo = QComboBox()
        self._chart_combo.addItems(self.CHART_TYPES)
        self._chart_combo.setMinimumHeight(36)
        self._chart_combo.currentIndexChanged.connect(self._update_axis_options)

        self._x_combo = QComboBox()
        self._x_combo.setMinimumHeight(36)
        self._x_combo.setMinimumWidth(130)

        self._y_combo = QComboBox()
        self._y_combo.setMinimumHeight(36)
        self._y_combo.setMinimumWidth(130)

        self._generate_btn = QPushButton('📊  Generate')
        self._generate_btn.setMinimumHeight(36)
        self._generate_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._generate_btn.clicked.connect(self._on_generate)

        self._export_btn = QPushButton('💾  Export')
        self._export_btn.setObjectName('secondary_btn')
        self._export_btn.setMinimumHeight(36)
        self._export_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._export_btn.clicked.connect(self._on_export)

        for label_text, widget in [
            ('Dataset:', self._ds_combo),
            ('Chart:', self._chart_combo),
            ('X-Axis:', self._x_combo),
            ('Y-Axis:', self._y_combo),
        ]:
            lbl = QLabel(label_text)
            lbl.setObjectName('muted')
            ctrl_layout.addWidget(lbl)
            ctrl_layout.addWidget(widget)

        ctrl_layout.addWidget(self._generate_btn)
        ctrl_layout.addWidget(self._export_btn)
        ctrl_layout.addStretch()
        main.addWidget(controls)

        # Chart canvas
        self._canvas = MplCanvas()
        chart_frame = QFrame()
        chart_frame.setObjectName('card')
        cf_layout = QVBoxLayout(chart_frame)
        cf_layout.setContentsMargins(12, 12, 12, 12)
        cf_layout.addWidget(self._canvas)
        main.addWidget(chart_frame, stretch=1)

        self._status_lbl = QLabel('Select a dataset and chart type, then click Generate.')
        self._status_lbl.setObjectName('muted')
        main.addWidget(self._status_lbl)

    def refresh(self):
        session = get_session()
        if not session.is_authenticated:
            return
        conn = get_db_connection()
        try:
            repo = DatasetRepository(conn)
            self._datasets = repo.get_all_for_user(session.user_id)
        finally:
            conn.close()

        self._ds_combo.clear()
        if self._datasets:
            for ds in self._datasets:
                self._ds_combo.addItem(ds['name'], ds['id'])
        else:
            self._ds_combo.addItem('No datasets — upload one first')

    def _on_dataset_selected(self, idx):
        if idx < 0 or not self._datasets:
            return
        try:
            ds = self._datasets[idx]
            if ds['file_type'] == 'csv':
                self._df = pd.read_csv(ds['stored_path'])
            else:
                self._df = pd.read_excel(ds['stored_path'], engine='openpyxl')
            self._update_axis_options()
        except Exception as ex:
            self._status_lbl.setText(f'Error loading: {ex}')
            self._df = None

    def _update_axis_options(self):
        if self._df is None:
            return
        all_cols = list(self._df.columns)
        num_cols = self._df.select_dtypes(include=[np.number]).columns.tolist()
        chart = self._chart_combo.currentText()

        self._x_combo.clear()
        self._y_combo.clear()

        if chart == 'Scatter Plot':
            self._x_combo.addItems(num_cols)
            self._y_combo.addItems(num_cols)
        elif chart in ('Histogram', 'Box Plot'):
            self._x_combo.addItems(num_cols)
        elif chart == 'Pie Chart':
            self._x_combo.addItems(all_cols)
        elif chart == 'Correlation Heatmap':
            self._x_combo.addItem('All numeric columns')
        else:
            self._x_combo.addItems(all_cols)
            self._y_combo.addItems(num_cols)

    def _on_generate(self):
        if self._df is None:
            self._status_lbl.setText('Please select a dataset first.')
            return

        chart = self._chart_combo.currentText()
        x_col = self._x_combo.currentText()
        y_col = self._y_combo.currentText()
        colors = ['#2563EB', '#14B8A6', '#F59E0B', '#EF4444', '#8B5CF6', '#10B981']

        ax = self._canvas.axes
        ax.clear()
        self._canvas.reset_colors()

        try:
            if chart == 'Bar Chart' and x_col and y_col:
                grp = self._df.groupby(x_col)[y_col].mean().head(15)
                ax.bar(range(len(grp)), grp.values, color=colors[:len(grp)], alpha=0.85)
                ax.set_xticks(range(len(grp)))
                ax.set_xticklabels([str(v)[:12] for v in grp.index], rotation=30, ha='right', fontsize=9, color='#94A3B8')
                ax.set_ylabel(y_col, color='#94A3B8')
                ax.set_title(f'Bar Chart: {y_col} by {x_col}', color='#F8FAFC', fontsize=12)

            elif chart == 'Histogram' and x_col:
                data = self._df[x_col].dropna()
                ax.hist(data, bins=30, color='#2563EB', alpha=0.8, edgecolor='#60A5FA')
                ax.set_xlabel(x_col, color='#94A3B8')
                ax.set_ylabel('Frequency', color='#94A3B8')
                ax.set_title(f'Histogram: {x_col}', color='#F8FAFC', fontsize=12)

            elif chart == 'Pie Chart' and x_col:
                vc = self._df[x_col].value_counts().head(8)
                ax.pie(vc.values, labels=[str(l)[:12] for l in vc.index],
                       autopct='%1.1f%%', colors=colors, textprops={'color': '#F8FAFC'})
                ax.set_title(f'Pie Chart: {x_col}', color='#F8FAFC', fontsize=12)

            elif chart == 'Scatter Plot' and x_col and y_col:
                ax.scatter(self._df[x_col], self._df[y_col], color='#2563EB', alpha=0.6, s=40)
                ax.set_xlabel(x_col, color='#94A3B8')
                ax.set_ylabel(y_col, color='#94A3B8')
                ax.set_title(f'Scatter: {x_col} vs {y_col}', color='#F8FAFC', fontsize=12)

            elif chart == 'Box Plot' and x_col:
                data = self._df[x_col].dropna()
                bp = ax.boxplot(data, patch_artist=True)
                bp['boxes'][0].set_facecolor('#2563EB')
                bp['boxes'][0].set_alpha(0.7)
                ax.set_title(f'Box Plot: {x_col}', color='#F8FAFC', fontsize=12)

            elif chart == 'Correlation Heatmap':
                num_df = self._df.select_dtypes(include=[np.number])
                if num_df.empty:
                    self._status_lbl.setText('No numeric columns for correlation heatmap.')
                    return
                corr = num_df.corr()
                im = ax.imshow(corr.values, cmap='coolwarm', aspect='auto', vmin=-1, vmax=1)
                ax.set_xticks(range(len(corr.columns)))
                ax.set_yticks(range(len(corr.columns)))
                ax.set_xticklabels([str(c)[:10] for c in corr.columns], rotation=45, ha='right', fontsize=8, color='#94A3B8')
                ax.set_yticklabels([str(c)[:10] for c in corr.columns], fontsize=8, color='#94A3B8')
                self._canvas.fig.colorbar(im, ax=ax)
                ax.set_title('Correlation Heatmap', color='#F8FAFC', fontsize=12)

            ax.tick_params(colors='#94A3B8')
            self._canvas.fig.tight_layout()
            self._canvas.draw()
            self._status_lbl.setText(f'{chart} generated successfully.')

        except Exception as ex:
            self._status_lbl.setText(f'Chart error: {ex}')

    def _on_export(self):
        from PySide6.QtWidgets import QFileDialog
        import config
        path, _ = QFileDialog.getSaveFileName(
            self, 'Export Chart', str(config.EXPORTS_DIR / 'chart.png'),
            'PNG Image (*.png);;PDF (*.pdf)'
        )
        if path:
            self._canvas.fig.savefig(path, bbox_inches='tight', dpi=150)
            self._status_lbl.setText(f'Exported: {path}')
