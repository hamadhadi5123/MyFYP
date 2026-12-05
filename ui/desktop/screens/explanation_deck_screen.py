"""
Explanation Deck Screen for DataMind Desktop UI.
Implements the Multi-Perspective Cognitive Modalities Deck:
- Primary Modality selected via Thompson Sampling Multi-Armed Bandit
- Full 5-perspective deck: Procedural, Formulaic, Analogical, Visual, Causal
- Interactive Helpful/Confusing Bandit feedback with Bayesian decay (gamma = 0.90)
Unified Light-first palette tokens and solid vector icons.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QTabWidget, QTextEdit, QComboBox, QMessageBox
)
from PySide6.QtCore import Qt, Signal, QSize
from services.app_service import AppService, SKILL_MAP
from ui.theme import get_palette
from ui.icons import get_icon, get_pixmap


class ExplanationDeckScreen(QWidget):
    """5-Modality Cognitive Explanation Deck."""

    launchProbeRequested = Signal(str, str)

    TAB_DEFS = [
        ("procedural", "settings", "Procedural"),
        ("formulaic", "formula", "Formulaic"),
        ("analogical", "deck", "Analogical"),
        ("visual", "progress", "Visual / Tabular"),
        ("causal", "flask", "Causal Mechanics"),
    ]

    def __init__(self, service: AppService, parent=None):
        super().__init__(parent)
        self.service = service
        self.active_skill_code = "S1"
        self.current_deck_data: dict = {}
        self._tab_views: list[dict] = []
        self.init_ui()
        self.apply_theme()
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
        banner_layout.setSpacing(10)

        self.banner_icon_lbl = QLabel()
        self.banner_icon_lbl.setFixedSize(18, 18)
        self.banner_icon_lbl.setStyleSheet("border: none; background: transparent;")
        banner_layout.addWidget(self.banner_icon_lbl)

        self.banner_lbl = QLabel("<b>Bandit Recommendation:</b> Computing optimal modality...")
        self.banner_lbl.setStyleSheet("font-size: 13px; font-weight: 600; border: none; background: transparent;")
        banner_layout.addWidget(self.banner_lbl)

        banner_layout.addStretch()

        self.practice_btn = QPushButton("Test Transfer in Co-Pilot")
        self.practice_btn.setProperty("class", "primaryBtn")
        self.practice_btn.setIconSize(QSize(15, 15))
        self.practice_btn.setCursor(Qt.PointingHandCursor)
        self.practice_btn.setFixedHeight(38)
        self.practice_btn.clicked.connect(self.handle_test_transfer)
        banner_layout.addWidget(self.practice_btn)

        main_layout.addWidget(self.banner_card)

        # 5 Modalities Tab Deck
        self.deck_tabs = QTabWidget()
        self.deck_tabs.setIconSize(QSize(15, 15))

        self.tab_procedural = self._create_card_tab("procedural")
        self.tab_formulaic = self._create_card_tab("formulaic")
        self.tab_analogical = self._create_card_tab("analogical")
        self.tab_visual = self._create_card_tab("visual")
        self.tab_causal = self._create_card_tab("causal")

        tabs = [self.tab_procedural, self.tab_formulaic, self.tab_analogical, self.tab_visual, self.tab_causal]
        for tab_dict, (_, _, title_txt) in zip(tabs, self.TAB_DEFS):
            self.deck_tabs.addTab(tab_dict["widget"], title_txt)

        main_layout.addWidget(self.deck_tabs, stretch=1)

    def _create_card_tab(self, modality: str) -> dict:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(14)
        layout.setContentsMargins(16, 16, 16, 16)

        text_view = QTextEdit()
        text_view.setReadOnly(True)
        text_view.setStyleSheet("font-size: 14px; padding: 12px;")
        layout.addWidget(text_view, stretch=1)

        # Feedback Bar Card
        fb_card = QFrame()
        fb_card.setProperty("class", "subCard")
        fb_row = QHBoxLayout(fb_card)
        fb_row.setSpacing(10)
        fb_lbl = QLabel("Did this perspective help your mental model?")
        fb_lbl.setProperty("class", "subtitle")
        fb_row.addWidget(fb_lbl)

        fb_row.addStretch()

        up_btn = QPushButton("Helpful (Reward +1)")
        up_btn.setProperty("class", "successBtn")
        up_btn.setIconSize(QSize(15, 15))
        up_btn.setFixedHeight(38)
        up_btn.setCursor(Qt.PointingHandCursor)
        up_btn.clicked.connect(lambda _, m=modality: self.handle_feedback(m, True))
        fb_row.addWidget(up_btn)

        down_btn = QPushButton("Confusing (Penalize -1)")
        down_btn.setProperty("class", "subtleDangerBtn")
        down_btn.setIconSize(QSize(15, 15))
        down_btn.setFixedHeight(38)
        down_btn.setCursor(Qt.PointingHandCursor)
        down_btn.clicked.connect(lambda _, m=modality: self.handle_feedback(m, False))
        fb_row.addWidget(down_btn)

        layout.addWidget(fb_card)

        entry = {
            "widget": widget,
            "text_view": text_view,
            "modality": modality,
            "fb_card": fb_card,
            "up_btn": up_btn,
            "down_btn": down_btn,
        }
        self._tab_views.append(entry)
        return entry

    def apply_theme(self):
        """Sync banner, tab icons, and feedback buttons to active theme."""
        pal = get_palette()
        self.banner_icon_lbl.setPixmap(get_pixmap("target", pal["primary"], 18))
        self.practice_btn.setIcon(get_icon("arrow_right", "#FFFFFF", 15))

        for idx, (_, icon_name, _) in enumerate(self.TAB_DEFS):
            self.deck_tabs.setTabIcon(idx, get_icon(icon_name, pal["text_secondary"], 15))

        for entry in self._tab_views:
            entry["up_btn"].setIcon(get_icon("thumb_up", "#FFFFFF", 15))
            entry["down_btn"].setIcon(get_icon("thumb_down", pal["danger_text"], 15))

        if self.current_deck_data:
            self._update_banner_text()

    def _update_banner_text(self):
        pal = get_palette()
        user = self.service.get_current_user() or {}
        is_educator = self.service._get_effective_role(user) in ("instructor", "admin")
        if is_educator:
            self.banner_lbl.setText(
                "<b>Faculty Teaching Reference:</b> Inspecting 5 cognitive representations across core curriculum topics (S1-S6)."
            )
            return
        prim = self.current_deck_data.get("primary_modality", "procedural")
        probs = self.current_deck_data.get("modality_distribution", {})
        prim_prob = int(probs.get(prim, {}).get("expected_probability", 0.5) * 100)
        self.banner_lbl.setText(
            f"<b>Thompson Sampling Recommendation:</b> "
            f"<span style='color:{pal['accent_text']};'><b>{prim.upper()}</b></span> "
            f"(P = {prim_prob}% based on past transfer successes)."
        )

    def refresh_screen(self):
        """Fetch adaptive deck from AppService and apply role-based view controls."""
        user = self.service.get_current_user() or {}
        is_educator = self.service._get_effective_role(user) in ("instructor", "admin")
        self.practice_btn.setVisible(not is_educator)
        for entry in self._tab_views:
            entry["fb_card"].setVisible(not is_educator)

        deck_data = self.service.get_explanation_deck(self.active_skill_code)
        self.current_deck_data = deck_data
        self._update_banner_text()

        prim = deck_data.get("primary_modality", "procedural")
        cards = deck_data.get("deck", {})
        self.tab_procedural["text_view"].setMarkdown(cards.get("procedural", ""))
        self.tab_formulaic["text_view"].setMarkdown(cards.get("formulaic", ""))
        self.tab_analogical["text_view"].setMarkdown(cards.get("analogical", ""))
        self.tab_visual["text_view"].setMarkdown(cards.get("visual", ""))
        self.tab_causal["text_view"].setMarkdown(cards.get("causal", ""))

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
