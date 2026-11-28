"""
Simulated Learners Engine for DataMind Scaffolding Validation.
Provides synthetic student personas (Weak, Average, Fast) to empirically
verify Autonomy Dial dynamics, anti-flapping hysteresis, and fading convergence
prior to human subject randomized controlled trials.
"""

from typing import Dict, Any, List, Optional
import random
import sqlite3

from learner.autonomy_controller import AutonomyController


class SimulatedPersona:
    """Represents a parameterized synthetic student profile."""
    def __init__(
        self,
        name: str,
        competence: float,
        slip_probability: float = 0.05,
        guess_probability: float = 0.05,
        hint_seeking_tendency: float = 0.20
    ):
        self.name = name
        self.competence = max(0.0, min(1.0, competence))
        self.slip_probability = slip_probability
        self.guess_probability = guess_probability
        self.hint_seeking_tendency = hint_seeking_tendency

    def simulate_step(self, current_level: int, rng: random.Random) -> Dict[str, Any]:
        """
        Simulate a student attempt on a task at current autonomy level.
        Returns:
            {
                "actual_outcome": 0 or 1,
                "evidence_type": "independent_attempt" or "hint_assisted_attempt",
                "assistance_count": int,
                "confidence": int (1 to 5),
                "time_taken": float
            }
        """
        # Determine if learner requests a hint based on autonomy level and competence
        needs_hint = (rng.random() < self.hint_seeking_tendency) and (current_level >= 2)
        assistance_count = 1 if needs_hint else 0
        evidence_type = "hint_assisted_attempt" if needs_hint else "independent_attempt"

        # True capability determination
        true_mastery = rng.random() < self.competence

        if true_mastery:
            # Slipped despite knowing
            outcome = 0 if rng.random() < self.slip_probability else 1
        else:
            # Guessed correctly despite not knowing
            outcome = 1 if rng.random() < self.guess_probability else 0

        # Confidence correlates with competence and perceived success
        if outcome == 1:
            confidence = min(5, max(3, int(self.competence * 5) + 1))
        else:
            confidence = max(1, min(3, int(self.competence * 3)))

        time_taken = round(30.0 + (1.0 - self.competence) * 60.0 + rng.uniform(-5.0, 10.0), 2)

        return {
            "actual_outcome": outcome,
            "evidence_type": evidence_type,
            "assistance_count": assistance_count,
            "confidence": confidence,
            "time_taken": max(10.0, time_taken)
        }


class WeakLearner(SimulatedPersona):
    """Low-mastery student: struggles with data concepts, frequent failures, relies on demonstrations."""
    def __init__(self, name: str = "Weak Learner (Synthetic)"):
        super().__init__(
            name=name,
            competence=0.20,
            slip_probability=0.15,
            guess_probability=0.10,
            hint_seeking_tendency=0.60
        )


class AverageLearner(SimulatedPersona):
    """Moderate-mastery student: grasps basic concepts, learns with hints, occasional typos."""
    def __init__(self, name: str = "Average Learner (Synthetic)"):
        super().__init__(
            name=name,
            competence=0.60,
            slip_probability=0.10,
            guess_probability=0.08,
            hint_seeking_tendency=0.30
        )


class FastLearner(SimulatedPersona):
    """High-mastery student: quickly grasps methods, operates independently, steady success."""
    def __init__(self, name: str = "Fast Learner (Synthetic)"):
        super().__init__(
            name=name,
            competence=0.92,
            slip_probability=0.04,
            guess_probability=0.02,
            hint_seeking_tendency=0.05
        )


def run_learner_simulation(
    persona: SimulatedPersona,
    controller: AutonomyController,
    user_id: int,
    skill_id: int,
    steps: int = 12,
    seed: int = 42,
    fading_enabled: Optional[bool] = None
) -> List[Dict[str, Any]]:
    """
    Execute a multi-step problem-solving trajectory for a simulated persona.
    Logs each step and tracks level progression dynamics.
    """
    rng = random.Random(seed)
    trajectory = []

    for step in range(1, steps + 1):
        # Fetch current state
        state = controller.get_skill_state(user_id, skill_id)
        current_lvl = int(state["current_level"])

        # Persona acts
        action = persona.simulate_step(current_lvl, rng)

        # Controller records attempt and evaluates progression
        decision = controller.record_attempt(
            user_id=user_id,
            skill_id=skill_id,
            actual_outcome=action["actual_outcome"],
            autonomy_level=current_lvl,
            student_confidence=action["confidence"],
            time_taken=action["time_taken"],
            assistance_count=action["assistance_count"],
            evidence_type=action["evidence_type"],
            fading_enabled=fading_enabled
        )

        trajectory.append({
            "step": step,
            "persona": persona.name,
            "outcome": action["actual_outcome"],
            "evidence_type": action["evidence_type"],
            "autonomy_level_before": current_lvl,
            "autonomy_level_after": decision["next_level"],
            "probability": decision["probability"],
            "decision_reason": decision["decision_reason"],
            "level_changed": decision["level_changed"]
        })

    return trajectory
