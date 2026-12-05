"""
Adaptive Autonomy Controller for DataMind.
Coordinates per-user, per-skill autonomy policy, updates Beta-Binomial state,
logs attempts, manages hysteresis and cooldown, and logs audit events.
Theoretical Foundation: Wood, Bruner & Ross (1976) Scaffolding Theory.
"""

from typing import Dict, Any, Optional, List, Tuple
import sqlite3

from learner.probability import update_beta_binomial, calculate_probability
from learner.autonomy_policy import recommend_level_from_probability, get_policy
from learner.level_transition import LevelTransitionEngine
from learner.prediction_error import calculate_brier_error, calculate_confidence_error
from learner.difficulty_estimator import estimate_task_difficulty
from database.repositories import (
    LearnerStateRepository,
    AttemptRepository,
    AutonomyEventRepository
)
try:
    from config import FADING_ENABLED, CONTROL_FIXED_LEVEL
except ImportError:
    FADING_ENABLED = True
    CONTROL_FIXED_LEVEL = 1


class AutonomyController:
    def __init__(
        self,
        conn: sqlite3.Connection,
        fading_enabled: Optional[bool] = None,
        control_fixed_level: Optional[int] = None
    ):
        self.conn = conn
        self.state_repo = LearnerStateRepository(conn)
        self.attempt_repo = AttemptRepository(conn)
        self.event_repo = AutonomyEventRepository(conn)
        self.transition_engine = LevelTransitionEngine()
        self.fading_enabled = FADING_ENABLED if fading_enabled is None else fading_enabled
        self.control_fixed_level = CONTROL_FIXED_LEVEL if control_fixed_level is None else control_fixed_level

    def get_skill_state(self, user_id: int, skill_id: int) -> Dict[str, Any]:
        """Fetch current learner state for user and skill."""
        return self.state_repo.get_or_create(user_id, skill_id)

    def record_attempt(
        self,
        user_id: int,
        skill_id: int,
        actual_outcome: int,
        autonomy_level: int,
        task_id: Optional[int] = None,
        dataset_id: Optional[int] = None,
        student_confidence: int = 3,
        score: float = 1.0,
        time_taken: float = 0.0,
        assistance_count: int = 0,
        evidence_type: Optional[str] = None,
        task_difficulty: Optional[int] = None,
        fading_enabled: Optional[bool] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Record a student attempt, calculate prediction calibration errors,
        update Beta-Binomial parameters strictly on independent evidence,
        evaluate hysteresis on independent attempts, and log audit events.
        """
        # 1. Fetch current learner state
        state = self.state_repo.get_or_create(user_id, skill_id)
        current_alpha = float(state["alpha"])
        current_beta = float(state["beta"])
        current_level = int(state["current_level"])
        prev_prob = float(state["predicted_probability"])

        # 2. Determine Evidence Type (Attempt-First & Unaided Probe Protocol)
        if evidence_type is None:
            if kwargs.get("is_prediction", False) or kwargs.get("is_probe", False):
                evidence_type = "independent_attempt"
            elif autonomy_level in (0, 1):
                evidence_type = "solution_assisted_attempt"
            elif autonomy_level == 2 or assistance_count > 0:
                evidence_type = "hint_assisted_attempt"
            else:
                evidence_type = "independent_attempt"

        # 3. Determine Task Difficulty (1=Easy, 2=Medium, 3=Hard) & Evidence Weight
        if task_difficulty is None:
            task_difficulty = 2

        from learner.probability import DEFAULT_DECAY_LAMBDA
        decay = kwargs.get("decay_lambda", DEFAULT_DECAY_LAMBDA)

        # 4. Metacognitive & Calibration Calculations
        brier = calculate_brier_error(prev_prob, actual_outcome)
        conf_err = calculate_confidence_error(student_confidence, actual_outcome)

        # 5. Beta-Binomial Update with Recency Decay & Asymmetric Difficulty Weight
        is_independent = evidence_type in ("independent_attempt", "prediction_attempt", "unaided_probe")
        if is_independent:
            success = (actual_outcome == 1)
            new_alpha, new_beta, new_prob = update_beta_binomial(
                alpha=current_alpha,
                beta=current_beta,
                success=success,
                task_difficulty=task_difficulty,
                decay_lambda=decay
            )
        else:
            # Demonstration / assisted attempt: preserves state without artificial inflation
            new_alpha, new_beta, new_prob = current_alpha, current_beta, prev_prob

        # 6. Fetch history for independent evidence count & hysteresis
        all_attempts = self.attempt_repo.get_history_for_user(user_id, skill_id)
        independent_attempts = [
            a for a in all_attempts
            if a.get("evidence_type") in ("independent_attempt", "prediction_attempt", "unaided_probe")
        ]

        current_attempt_record = {
            "user_id": user_id,
            "skill_id": skill_id,
            "autonomy_level": autonomy_level,
            "actual_outcome": actual_outcome,
            "evidence_type": evidence_type,
            "student_confidence": student_confidence,
            "task_difficulty": task_difficulty
        }
        candidate_independent = (
            independent_attempts + [current_attempt_record]
            if is_independent else independent_attempts
        )

        # 7. Calculate recommended level from new empirical probability
        total_ev = len(candidate_independent)
        rec_level = recommend_level_from_probability(new_prob, total_attempts=total_ev)

        # 8. Evaluate level transition with hysteresis and cooldown
        # Robust attempt-ID tracking for sub-second database transactions
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT reason FROM autonomy_events WHERE user_id = ? AND skill_id = ? ORDER BY id DESC LIMIT 1",
            (user_id, skill_id)
        )
        ev_row = cursor.fetchone()
        last_event_att_id = None
        if ev_row and ev_row["reason"]:
            r = ev_row["reason"]
            if r.startswith("[att:"):
                try:
                    last_event_att_id = int(r.split("]")[0].replace("[att:", ""))
                except Exception:
                    pass

        if last_event_att_id is None:
            # No prior transition event: cooldown does not block initial promotion
            attempts_since_transition = 999
        else:
            cursor.execute(
                "SELECT COUNT(*) as cnt FROM attempts WHERE user_id = ? AND skill_id = ? AND id > ?",
                (user_id, skill_id, last_event_att_id)
            )
            cnt_row = cursor.fetchone()
            attempts_since_transition = (int(cnt_row["cnt"]) if cnt_row else 0) + 1

        # Check active fading condition (Treatment vs Control Group)
        effective_fading = self.fading_enabled if fading_enabled is None else fading_enabled

        if effective_fading:
            if not is_independent:
                next_level = current_level
                transition_reason = (
                    f"Assisted practice ({evidence_type}): Maintained Level {current_level} "
                    "without autonomy inflation (solve independently to advance)."
                )
                transition_allowed = False
            else:
                next_level, transition_reason, transition_allowed = self.transition_engine.evaluate_transition(
                    current_level=current_level,
                    recommended_level=rec_level,
                    independent_attempts=candidate_independent,
                    attempts_since_last_transition=attempts_since_transition
                )
        else:
            # Control Condition (Fading OFF): Keep level fixed at control_fixed_level (ChatGPT baseline)
            next_level = self.control_fixed_level
            transition_reason = f"Control Condition (Fading OFF): Autonomy locked at baseline Level {self.control_fixed_level}."
            transition_allowed = (next_level != current_level)

        # 8. Log attempt with calibration metrics
        attempt_id = self.attempt_repo.log_attempt(
            user_id=user_id,
            skill_id=skill_id,
            task_id=task_id,
            dataset_id=dataset_id,
            autonomy_level=autonomy_level,
            recommended_level=rec_level,
            predicted_probability=prev_prob,
            student_confidence=student_confidence,
            actual_outcome=actual_outcome,
            score=score,
            time_taken=time_taken,
            assistance_count=assistance_count,
            evidence_type=evidence_type,
            confidence_error=conf_err,
            brier_score=brier,
            task_difficulty=task_difficulty
        )

        # 9. Update learner state in database
        self.state_repo.update_state(
            user_id=user_id,
            skill_id=skill_id,
            alpha=new_alpha,
            beta=new_beta,
            prob=new_prob,
            recommended_level=rec_level,
            current_level=next_level
        )

        # 10. Audit event logging if level changed
        if next_level != current_level:
            self.event_repo.log_event(
                user_id=user_id,
                skill_id=skill_id,
                prev_lvl=current_level,
                new_lvl=next_level,
                reason=f"[att:{attempt_id}] {transition_reason}"
            )

        # Return structured decision per Day 3 requirements
        return {
            "attempt_id": attempt_id,
            "skill_id": skill_id,
            "previous_level": current_level,
            "recommended_level": rec_level,
            "selected_level": autonomy_level,
            "next_level": next_level,
            "probability": new_prob,
            "evidence_count": len(independent_attempts) + (1 if is_independent else 0),
            "decision_reason": transition_reason,
            "transition_allowed": transition_allowed,
            "level_changed": (next_level != current_level),
            "is_promoted": (next_level > current_level),
            "is_demoted": (next_level < current_level),
            "brier_score": brier,
            "confidence_error": conf_err
        }

    def manual_override_level(
        self,
        user_id: int,
        skill_id: int,
        selected_level: int,
        reason: str = "Student manual selection"
    ) -> None:
        """Allow learner to override active level while preserving recommendation."""
        state = self.state_repo.get_or_create(user_id, skill_id)
        prev_level = int(state["current_level"])
        if prev_level != selected_level:
            self.state_repo.set_current_level(user_id, skill_id, selected_level)
            self.event_repo.log_event(
                user_id=user_id,
                skill_id=skill_id,
                prev_lvl=prev_level,
                new_lvl=selected_level,
                reason=f"Manual Override: {reason}"
            )
