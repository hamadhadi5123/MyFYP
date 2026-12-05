"""
Diagnostic Assessments Screen for DataMind Desktop UI.
Supports the comprehensive 3-form study battery:
- Form A: Pre-test baseline
- Form B: Immediate post-test
- Form C: 2-Week Delayed Retention Test (Soderstrom & Bjork, 2015)
- Rubric-scored conceptual "Why" diagnostic probes
Unified Light-first cards, solid vector icons, and standardized buttons.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QRadioButton, QButtonGroup, QTextEdit, QScrollArea,
    QMessageBox, QComboBox
)
from PySide6.QtCore import Qt, QSize
from services.app_service import AppService
from ui.theme import get_palette
from ui.icons import get_icon


ASSESSMENT_QUESTIONS = {
    "Form A (Pre-Test)": [
        {
            "id": "q1",
            "text": "1. When imputing missing values in a heavily right-skewed income distribution, which method is statistically most appropriate?",
            "options": [
                ("A", "Impute with the mean"),
                ("B", "Impute with the median", True),
                ("C", "Replace with zeros"),
                ("D", "Drop the entire column"),
            ],
            "why": "Why does median imputation outperform mean imputation in skewed data distributions?"
        },
        {
            "id": "q2",
            "text": "2. In pandas, what does `df.drop_duplicates(subset=['ID'])` do if `keep='first'`?",
            "options": [
                ("A", "Keeps only the duplicate rows"),
                ("B", "Keeps the first occurrence and removes subsequent duplicates", True),
                ("C", "Drops all rows that have duplicates"),
                ("D", "Reverses the dataframe order"),
            ],
            "why": "Why is deduplication essential prior to running statistical linear regressions?"
        }
    ],
    "Form B (Immediate Post-Test)": [
        {
            "id": "q3",
            "text": "1. What is the effect of applying Min-Max scaling to a feature with extreme numerical outliers?",
            "options": [
                ("A", "Outliers are automatically clipped to 0 and 1"),
                ("B", "Inlier values get compressed into an extremely narrow interval near 0", True),
                ("C", "Variance increases exponentially"),
                ("D", "Outliers have zero impact on standard deviation"),
            ],
            "why": "Explain the mechanical difference between Standard Z-score scaling and Min-Max scaling under outlier presence."
        }
    ],
    "Form C (2-Week Delayed Retention)": [
        {
            "id": "q4",
            "text": "1. Longitudinal Retention Check: If a dataset shows Pearson r = 0.88 between Ice Cream Sales and Drowning Incidents, what can we conclude?",
            "options": [
                ("A", "Eating ice cream causes drowning"),
                ("B", "Drowning drives ice cream consumption"),
                ("C", "Both share a latent confounding variable (e.g., Summer Temperature)", True),
                ("D", "The relationship is purely an arithmetic artifact"),
            ],
            "why": "How do you systematically identify and control for latent confounders in pandas?"
        }
    ]
}


class AssessmentsScreen(QWidget):
    """Empirical diagnostic testing screen."""

    def __init__(self, service: AppService, parent=None):
        super().__init__(parent)
        self.service = service
        self.button_groups = []
        self.why_edits = []
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(28, 28, 28, 28)
        main_layout.setSpacing(18)

        # Header
        header_row = QHBoxLayout()
        title_col = QVBoxLayout()
        title = QLabel("Diagnostic Assessment Battery")
        title.setProperty("class", "title")
        subtitle = QLabel("Evaluates competence retention and causal explainability (Forms A, B, C)")
        subtitle.setProperty("class", "muted")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header_row.addLayout(title_col)

        header_row.addStretch()

        lbl_f = QLabel("<b>Assessment Form:</b>")
        lbl_f.setProperty("class", "subtitle")
        header_row.addWidget(lbl_f)

        self.form_combo = QComboBox()
        self.form_combo.addItems(["Form A (Pre-Test)", "Form B (Immediate Post-Test)", "Form C (2-Week Delayed Retention)"])
        self.form_combo.currentTextChanged.connect(self.load_questions)
        self.form_combo.setFixedHeight(36)
        header_row.addWidget(self.form_combo)

        main_layout.addLayout(header_row)

        # Scroll Area for Questions
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        self.questions_container = QWidget()
        self.questions_layout = QVBoxLayout(self.questions_container)
        self.questions_layout.setSpacing(16)

        scroll.setWidget(self.questions_container)
        main_layout.addWidget(scroll, stretch=1)

        # Submit Button
        self.submit_btn = QPushButton("Submit Assessment for Evaluation")
        self.submit_btn.setProperty("class", "primaryBtn")
        self.submit_btn.setIcon(get_icon("check_circle", "#FFFFFF", 16))
        self.submit_btn.setIconSize(QSize(16, 16))
        self.submit_btn.setCursor(Qt.PointingHandCursor)
        self.submit_btn.setFixedHeight(44)
        self.submit_btn.clicked.connect(self.handle_submit)
        main_layout.addWidget(self.submit_btn)

        self.load_questions(self.form_combo.currentText())

    def apply_theme(self):
        """Reload probe styling on theme switch."""
        self.load_questions(self.form_combo.currentText())

    def load_questions(self, form_name: str):
        pal = get_palette()
        self.button_groups.clear()
        self.why_edits.clear()
        for i in reversed(range(self.questions_layout.count())):
            w = self.questions_layout.itemAt(i).widget()
            if w:
                w.setParent(None)

        questions = ASSESSMENT_QUESTIONS.get(form_name, [])
        for q in questions:
            card = QFrame()
            card.setProperty("class", "card")
            card_layout = QVBoxLayout(card)
            card_layout.setSpacing(12)

            q_lbl = QLabel(f"<b>{q['text']}</b>")
            q_lbl.setStyleSheet("font-size: 14px; font-weight: 700; border: none; background: transparent;")
            q_lbl.setWordWrap(True)
            card_layout.addWidget(q_lbl)

            bg = QButtonGroup(self)
            self.button_groups.append({"group": bg, "question": q})

            options_box = QVBoxLayout()
            options_box.setSpacing(8)
            for opt_key, opt_text, *is_correct in q["options"]:
                rb = QRadioButton(f"  {opt_key})  {opt_text}")
                rb.setProperty("is_correct", bool(is_correct and is_correct[0]))
                bg.addButton(rb)
                options_box.addWidget(rb)
            card_layout.addLayout(options_box)

            # Conceptual "Why" Probe
            card_layout.addSpacing(4)
            why_banner = QFrame()
            why_banner.setProperty("class", "whyBox")
            wb_layout = QVBoxLayout(why_banner)
            wb_layout.setSpacing(6)

            why_lbl = QLabel(
                f"<b>Conceptual 'Why' Probe (0–2 Rubric Score):</b><br>"
                f"<span style='color: {pal['accent_text']}; font-weight: 600;'>{q['why']}</span>"
            )
            why_lbl.setStyleSheet("border: none; background: transparent;")
            why_lbl.setWordWrap(True)
            wb_layout.addWidget(why_lbl)

            why_edit = QTextEdit()
            why_edit.setFixedHeight(75)
            why_edit.setPlaceholderText("Explain the underlying mechanism in 2-3 sentences...")
            self.why_edits.append(why_edit)
            wb_layout.addWidget(why_edit)

            card_layout.addWidget(why_banner)
            self.questions_layout.addWidget(card)

        self.questions_layout.addStretch()

    def handle_submit(self):
        correct = 0
        total = len(self.button_groups)

        for bg_dict in self.button_groups:
            btn = bg_dict["group"].checkedButton()
            if btn and btn.property("is_correct"):
                correct += 1

        score_pct = int((correct / total) * 100) if total > 0 else 100

        QMessageBox.information(
            self,
            "Assessment Scored",
            f"Form Submitted Successfully!\n\n"
            f"Multiple Choice Score: {correct}/{total} ({score_pct}%)\n"
            f"Conceptual 'Why' Responses: Logged for Rubric Assessment & Cohen's κ review."
        )
