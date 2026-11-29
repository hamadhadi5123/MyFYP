"""
Explanation Deck Screen for Outgrow Desktop UI (Part B).
Implements the Multi-Perspective Cognitive Modalities Deck:
- Primary Modality selected via Thompson Sampling Multi-Armed Bandit
- Full 5-perspective deck: Procedural, Formulaic, Analogical, Visual, Causal
- Interactive Thumbs Up/Down Bandit feedback with Bayesian decay (gamma = 0.90)
- High-contrast card layouts.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QTabWidget, QTextEdit, QComboBox, QScrollArea,
    QMessageBox
)
from PySide6.QtCore import Qt, Signal
from services.app_service import AppService, SKILL_MAP
from learner.explanation_bandit import MODALITIES
from ui.theme import is_dark_theme


class ExplanationDeckScreen(QWidget):
    """5-Modality Cognitive Explanation Deck."""

    launchProbeRequested = Signal(str, str)

    def __init__(self, service: AppService, parent=None):
        super().__init__(parent)
        self.service = service
        self.active_skill_code = "S1"
        self.current_deck_data = {}
        self.init_ui()
        self.refresh_screen()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(28, 28, 28, 28)
        main_layout.setSpacing(18)

        # Top Header & Skill Selector
        header_row = QHBoxLayout()
        title_col = QVBoxLayout()
        title = QLabel("Adaptive Explanation Deck")
        title.setProperty("class", "title")
        subtitle = QLabel("Multi-Modal Cognitive Representations (Bandit Thompson Sampling)")
        subtitle.setProperty("class", "muted")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header_row.addLayout(title_col)

        header_row.addStretch()

        lbl_s = QLabel("<b>Target Skill:</b>")
        lbl_s.setProperty("class", "subtitle")
        header_row.addWidget(lbl_s)

        self.skill_combo = QComboBox()
        for sc, info in SKILL_MAP.items():
            self.skill_combo.addItem(f"{sc}: {info['name']}", sc)
        self.skill_combo.currentIndexChanged.connect(self.on_skill_changed)
        self.skill_combo.setFixedHeight(36)
        header_row.addWidget(self.skill_combo)

        main_layout.addLayout(header_row)

        # Bandit Recommendation Banner Card
        self.banner_card = QFrame()
        self.banner_card.setProperty("class", "card")
        banner_layout = QHBoxLayout(self.banner_card)
        banner_layout.setContentsMargins(16, 14, 16, 14)

        self.banner_lbl = QLabel("🎯 <b>Bandit Recommendation:</b> Computing optimal modality...")
        self.banner_lbl.setStyleSheet("font-size: 13px; font-weight: 600;")
        banner_layout.addWidget(self.banner_lbl)

        banner_layout.addStretch()

        self.practice_btn = QPushButton("Test Transfer in Co-Pilot →")
        self.practice_btn.setProperty("class", "primaryBtn")
        self.practice_btn.setFixedHeight(38)
        self.practice_btn.clicked.connect(self.handle_test_transfer)
        banner_layout.addWidget(self.practice_btn)

        main_layout.addWidget(self.banner_card)

        # 5 Modalities Tab Deck
        self.deck_tabs = QTabWidget()

        self.tab_procedural = self._create_card_tab("procedural")
        self.tab_formulaic = self._create_card_tab("formulaic")
        self.tab_analogical = self._create_card_tab("analogical")
        self.tab_visual = self._create_card_tab("visual")
        self.tab_causal = self._create_card_tab("causal")

        self.deck_tabs.addTab(self.tab_procedural["widget"], "  ⚙️ Procedural  ")
        self.deck_tabs.addTab(self.tab_formulaic["widget"], "  📐 Formulaic  ")
        self.deck_tabs.addTab(self.tab_analogical["widget"], "  💡 Analogical  ")
        self.deck_tabs.addTab(self.tab_visual["widget"], "  📊 Visual / Tabular  ")
        self.deck_tabs.addTab(self.tab_causal["widget"], "  🔬 Causal Mechanics  ")

        main_layout.addWidget(self.deck_tabs, stretch=1)

    def _create_card_tab(self, modality: str) -> dict:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(14)
        layout.setContentsMargins(16, 16, 16, 16)

        text_view = QTextEdit()
        text_view.setReadOnly(True)
        text_view.setStyleSheet("font-size: 14px; line-height: 1.5; padding: 12px;")
        layout.addWidget(text_view, stretch=1)

        # Feedback Bar Card
        fb_card = QFrame()
        fb_card.setProperty("class", "subCard")
        fb_row = QHBoxLayout(fb_card)
        fb_lbl = QLabel("Did this perspective help your mental model?")
        fb_lbl.setStyleSheet("font-weight: 600;")
        fb_row.addWidget(fb_lbl)

        fb_row.addStretch()

        up_btn = QPushButton("👍  Helpful (Reward +1)")
        up_btn.setFixedHeight(42)
        up_btn.setCursor(Qt.PointingHandCursor)
        up_btn.setStyleSheet(
            "QPushButton {"
            "   background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #059669, stop:1 #10B981); "
            "   color: #FFFFFF; font-size: 13px; font-weight: 700; border-radius: 8px; "
            "   border: 1.5px solid #34D399; padding: 0 20px; text-align: center;"
            "}"
            "QPushButton:hover {"
            "   background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #047857, stop:1 #059669); "
            "   border-color: #6EE7B7;"
            "}"
            "QPushButton:pressed { background-color: #065F46; }"
        )
        up_btn.clicked.connect(lambda _, m=modality: self.handle_feedback(m, True))
        fb_row.addWidget(up_btn)

        down_btn = QPushButton("👎  Confusing (Penalize -1)")
        down_btn.setFixedHeight(42)
        down_btn.setCursor(Qt.PointingHandCursor)
        if is_dark_theme():
            down_btn.setStyleSheet(
                "QPushButton {"
                "   background-color: #1A2642; color: #F1F5F9; font-size: 13px; font-weight: 700; "
                "   border-radius: 8px; border: 1.5px solid #334155; padding: 0 20px; text-align: center;"
                "}"
                "QPushButton:hover {"
                "   background-color: #24355C; color: #FFFFFF; border-color: #F87171;"
                "}"
                "QPushButton:pressed { background-color: #0F172A; }"
            )
        else:
            down_btn.setStyleSheet(
                "QPushButton {"
                "   background-color: #F1F5F9; color: #0F172A; font-size: 13px; font-weight: 700; "
                "   border-radius: 8px; border: 1.5px solid #CBD5E1; padding: 0 20px; text-align: center;"
                "}"
                "QPushButton:hover {"
                "   background-color: #FEE2E2; color: #DC2626; border-color: #FCA5A5;"
                "}"
                "QPushButton:pressed { background-color: #FECACA; }"
            )
        down_btn.clicked.connect(lambda _, m=modality: self.handle_feedback(m, False))
        fb_row.addWidget(down_btn)

        layout.addWidget(fb_card)

        return {"widget": widget, "text_view": text_view, "modality": modality}

    def refresh_screen(self):
        """Fetch adaptive deck from AppService."""
        deck_data = self.service.get_explanation_deck(self.active_skill_code)
        self.current_deck_data = deck_data

        prim = deck_data.get("primary_modality", "procedural")
        probs = deck_data.get("modality_distribution", {})
        prim_prob = int(probs.get(prim, {}).get("expected_probability", 0.5) * 100)

        self.banner_lbl.setText(
            f"🎯 <b>Thompson Sampling Recommendation:</b> <span style='color:#818CF8;'><b>{prim.upper()}</b></span> "
            f"(P = {prim_prob}% based on past transfer successes)."
        )

        cards = deck_data.get("deck", {})
        self.tab_procedural["text_view"].setMarkdown(cards.get("procedural", ""))
        self.tab_formulaic["text_view"].setMarkdown(cards.get("formulaic", ""))
        self.tab_analogical["text_view"].setMarkdown(cards.get("analogical", ""))
        self.tab_visual["text_view"].setMarkdown(cards.get("visual", ""))
        self.tab_causal["text_view"].setMarkdown(cards.get("causal", ""))

        # Auto-switch to recommended tab
        mod_indices = {"procedural": 0, "formulaic": 1, "analogical": 2, "visual": 3, "causal": 4}
        if prim in mod_indices:
            self.deck_tabs.setCurrentIndex(mod_indices[prim])

    def on_skill_changed(self, idx):
        self.active_skill_code = self.skill_combo.currentData()
        self.refresh_screen()

    def handle_feedback(self, modality: str, helpful: bool):
        user = self.service.get_current_user()
        user_id = user["id"] if user else 1
        from learner.explanation_bandit import ExplanationBandit
        ExplanationBandit.update_reward(
            user_id=user_id,
            skill_code=self.active_skill_code,
            modality=modality,
            success=helpful
        )
        QMessageBox.information(
            self,
            "Bandit Feedback Logged",
            f"Bandit state updated for '{modality.title()}'. Prior decay (gamma=0.90) and posterior recomputed."
        )
        self.refresh_screen()

    def handle_test_transfer(self):
        curr_idx = self.deck_tabs.currentIndex()
        mod_list = ["procedural", "formulaic", "analogical", "visual", "causal"]
        chosen_mod = mod_list[curr_idx]
        self.launchProbeRequested.emit(self.active_skill_code, chosen_mod)
