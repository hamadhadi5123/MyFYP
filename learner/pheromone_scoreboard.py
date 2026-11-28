"""
Stigmergic Pheromone Scoreboard for DataMind (Approach B).
Repurposes Swarm Intelligence principles for pedagogical convergence:
Tracks which explanation modalities (Procedural, Formulaic, Analogical, Visual, Causal)
click for each student's unique cognitive profile.

Mathematical Basis:
Ant Colony Optimization (Dorigo et al., 1996) + Stigmergy (Grassé, 1959)
- Trail Initialization: tau_0 = 1.0
- Evaporation: tau_m <- (1 - rho) * tau_m
- Reinforcement Deposit: tau_m <- tau_m + delta_tau (on selection & verified task success)
- Cognitive Distribution: P(m | u) = softmax(tau_m / T)
"""

import math
import sqlite3
from typing import Dict, Any, List, Optional, Tuple

from database.repositories import ExplanationFeedbackRepository

MODALITIES = [
    "procedural",
    "formulaic",
    "analogical",
    "visual",
    "causal"
]

MODALITY_METADATA = {
    "procedural": {
        "name": "Procedural",
        "icon": "🔄",
        "description": "Step-by-step algorithms, recipes, and executable workflow pipelines.",
        "badge_color": "#2563EB",
        "learning_style": "Algorithmic / Sequential"
    },
    "formulaic": {
        "name": "Formulaic",
        "icon": "📐",
        "description": "Rigorous mathematical formulations, loss functions, and statistical equations.",
        "badge_color": "#7C3AED",
        "learning_style": "Mathematical / Formal"
    },
    "analogical": {
        "name": "Analogical",
        "icon": "💡",
        "description": "Real-world intuitions, conceptual metaphors, and everyday analogies.",
        "badge_color": "#D97706",
        "learning_style": "Metaphorical / Intuitive"
    },
    "visual": {
        "name": "Visual / Spatial",
        "icon": "📊",
        "description": "Distribution curves, ASCII/geometric charts, and spatial representations.",
        "badge_color": "#059669",
        "learning_style": "Visual / Geometric"
    },
    "causal": {
        "name": "Causal / Teleological",
        "icon": "🎯",
        "description": "First-principles reasoning, downstream consequences, and mechanism-level 'why'.",
        "badge_color": "#DC2626",
        "learning_style": "Mechanistic / First-Principles"
    }
}

DEFAULT_PHEROMONE = 1.0
DEFAULT_EVAPORATION_RATE = 0.05  # rho = 5% decay per update
SELECTION_DEPOSIT = 0.50         # delta_tau for choosing an explanation
SUCCESS_DEPOSIT = 1.50           # delta_tau when learner subsequently succeeds
FEEDBACK_CLICK_DEPOSIT = 1.00    # delta_tau when student marks "This clicked!"
DEFAULT_TEMPERATURE = 0.80       # Softmax temperature


class PheromoneScoreboard:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.repo = ExplanationFeedbackRepository(conn)

    def initialize_user(self, user_id: int) -> None:
        """Initialize uniform pheromone trails across all five modalities."""
        for mod in MODALITIES:
            self.repo.get_or_create_pheromone_score(user_id, mod, DEFAULT_PHEROMONE)

    def get_pheromone_vector(self, user_id: int) -> Dict[str, float]:
        """Fetch current raw pheromone intensities tau for all modalities."""
        self.initialize_user(user_id)
        scores = self.repo.get_all_pheromone_scores(user_id)
        return {mod: round(scores.get(mod, DEFAULT_PHEROMONE), 4) for mod in MODALITIES}

    def get_cognitive_style_distribution(
        self,
        user_id: int,
        temperature: float = DEFAULT_TEMPERATURE
    ) -> Dict[str, float]:
        """
        Compute softmax probability distribution over explanation modalities:
        P(m | u) = exp(tau_m / T) / sum(exp(tau_j / T))
        """
        raw_taus = self.get_pheromone_vector(user_id)
        scaled = {mod: tau / temperature for mod, tau in raw_taus.items()}
        max_s = max(scaled.values())  # Numerical stability
        exp_vals = {mod: math.exp(val - max_s) for mod, val in scaled.items()}
        total_exp = sum(exp_vals.values())
        return {mod: round(val / total_exp, 4) for mod, val in exp_vals.items()}

    def get_cognitive_profile(self, user_id: int) -> Dict[str, Any]:
        """
        Assembles comprehensive cognitive profile telemetry:
        - raw pheromones
        - softmax probability distribution
        - dominant modality
        - cognitive convergence entropy
        """
        distribution = self.get_cognitive_style_distribution(user_id)
        raw_taus = self.get_pheromone_vector(user_id)
        dominant_modality = max(distribution, key=distribution.get)

        # Calculate Shannon Entropy: H = -sum(p * ln(p))
        entropy = 0.0
        for p in distribution.values():
            if p > 0:
                entropy -= p * math.log(p)

        max_entropy = math.log(len(MODALITIES))  # ln(5) = 1.6094
        convergence_score = round(1.0 - (entropy / max_entropy), 4)  # 0 = agnostic, 1 = fully converged

        return {
            "user_id": user_id,
            "raw_pheromones": raw_taus,
            "distribution": distribution,
            "dominant_modality": dominant_modality,
            "dominant_metadata": MODALITY_METADATA[dominant_modality],
            "entropy": round(entropy, 4),
            "convergence_score": convergence_score,
            "is_converged": convergence_score >= 0.35
        }

    def record_selection(
        self,
        user_id: int,
        skill_id: int,
        modality: str,
        explanation_id: Optional[str] = None
    ) -> int:
        """
        Record that student inspected/selected this explanation modality.
        Applies slight evaporation to competitors and deposits selection reinforcement.
        """
        if modality not in MODALITIES:
            raise ValueError(f"Unknown modality '{modality}'. Must be one of {MODALITIES}")

        self.initialize_user(user_id)

        # 1. Evaporate all modalities slightly
        for mod in MODALITIES:
            self.repo.update_pheromone_score(
                user_id=user_id,
                modality=mod,
                delta_score=0.0,
                evaporate_factor=(1.0 - DEFAULT_EVAPORATION_RATE)
            )

        # 2. Deposit selection reward
        self.repo.update_pheromone_score(
            user_id=user_id,
            modality=modality,
            delta_score=SELECTION_DEPOSIT,
            increment_selection=True
        )

        # 3. Log event
        return self.repo.record_feedback(
            user_id=user_id,
            skill_id=skill_id,
            explanation_type=modality,
            explanation_id=explanation_id,
            selected=1,
            subsequent_success=None
        )

    def record_success_reinforcement(
        self,
        user_id: int,
        modality: str,
        feedback_id: Optional[int] = None
    ) -> float:
        """
        Pheromone Deposit Rule: When student succeeds at a subsequent task,
        reinforce the modality trail that was used.
        """
        if modality not in MODALITIES:
            raise ValueError(f"Unknown modality '{modality}'")

        new_tau = self.repo.update_pheromone_score(
            user_id=user_id,
            modality=modality,
            delta_score=SUCCESS_DEPOSIT,
            increment_success=True
        )

        if feedback_id:
            self.repo.update_subsequent_success(feedback_id, 1)

        return new_tau

    def record_feedback_clicked(
        self,
        user_id: int,
        skill_id: int,
        modality: str
    ) -> float:
        """
        Explicit Student Endorsement ('💡 This clicked for me!'):
        Direct positive reinforcement on that cognitive trail.
        """
        if modality not in MODALITIES:
            raise ValueError(f"Unknown modality '{modality}'")

        self.record_selection(user_id, skill_id, modality)
        return self.repo.update_pheromone_score(
            user_id=user_id,
            modality=modality,
            delta_score=FEEDBACK_CLICK_DEPOSIT,
            increment_success=True
        )

    def get_top_recommended_style(self, user_id: int) -> str:
        """Returns the single explanation modality that clicks most for this student."""
        dist = self.get_cognitive_style_distribution(user_id)
        return max(dist, key=dist.get)
