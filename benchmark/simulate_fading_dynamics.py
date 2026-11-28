"""
Monte Carlo Fading Dynamics & Reachability Simulator for DataMind.
Executes 1,000 simulated student trajectories per profile (Weak, Average, Fast)
to empirically determine:
1. Mean attempts to reach Level 2, Level 3, and Level 4 under asymmetric weighting and decay.
2. Level 4 reachability rate.
3. Hysteresis flapping rate (% of level transitions reversed within <= 2 attempts).
4. Residence distribution (% attempts spent at each Autonomy Level).
"""

import random
from typing import Dict, Any, List
import sqlite3

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database.initialization import init_database
from learner.autonomy_controller import AutonomyController
from learner.simulated_learners import WeakLearner, AverageLearner, FastLearner


def run_monte_carlo_trial(
    learner_profile_cls,
    num_runs: int = 1000,
    tasks_per_run: int = 25,
    random_seed: int = 42
) -> Dict[str, Any]:
    random.seed(random_seed)

    reached_l2_counts = []
    reached_l3_counts = []
    reached_l4_counts = []

    level_time_spent = {0: 0, 1: 0, 2: 0, 3: 0, 4: 0}
    total_transitions = 0
    flapping_reversals = 0

    for run_idx in range(num_runs):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        init_database(conn)

        user_id = 1000 + run_idx
        with conn:
            conn.execute(
                "INSERT INTO users (id, full_name, email, password_hash, password_salt) VALUES (?, ?, ?, 'h', 's')",
                (user_id, f"Sim {user_id}", f"sim{user_id}@test.edu")
            )

        controller = AutonomyController(conn, fading_enabled=True)
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM skills WHERE skill_code = 'S1'")
        skill_id = cursor.fetchone()["id"]

        bot = learner_profile_cls()
        rng = random.Random(random_seed + run_idx)

        first_l2_at = None
        first_l3_at = None
        first_l4_at = None

        history_levels = []
        transition_indices = []

        for task_num in range(1, tasks_per_run + 1):
            state = controller.get_skill_state(user_id, skill_id)
            current_lvl = int(state["current_level"])
            level_time_spent[current_lvl] += 1
            history_levels.append(current_lvl)

            # Sample task difficulty: 25% Tier 1, 50% Tier 2, 25% Tier 3
            diff_roll = random.random()
            if diff_roll < 0.25:
                difficulty = 1
            elif diff_roll < 0.75:
                difficulty = 2
            else:
                difficulty = 3

            # Bot decides outcome via simulate_step
            step_data = bot.simulate_step(current_lvl, rng)
            outcome = step_data["actual_outcome"]
            ev_type = step_data["evidence_type"]

            # If at Level 0 or 1, and unassisted, counts as prediction
            is_pred = (current_lvl in (0, 1)) and (step_data["assistance_count"] == 0)

            res = controller.record_attempt(
                user_id=user_id,
                skill_id=skill_id,
                actual_outcome=outcome,
                autonomy_level=current_lvl,
                is_prediction=is_pred,
                task_difficulty=difficulty,
                assistance_count=step_data["assistance_count"],
                student_confidence=step_data["confidence"],
                evidence_type="prediction_attempt" if is_pred else ev_type
            )

            new_lvl = res["next_level"]
            if res["level_changed"]:
                total_transitions += 1
                transition_indices.append((task_num, current_lvl, new_lvl))

                # Check flapping: did this reverse a recent transition (within 2 steps)?
                if len(transition_indices) >= 2:
                    prev_step, prev_from, prev_to = transition_indices[-2]
                    if (task_num - prev_step <= 2) and (new_lvl == prev_from):
                        flapping_reversals += 1

            if new_lvl >= 2 and first_l2_at is None:
                first_l2_at = task_num
            if new_lvl >= 3 and first_l3_at is None:
                first_l3_at = task_num
            if new_lvl >= 4 and first_l4_at is None:
                first_l4_at = task_num

        if first_l2_at is not None:
            reached_l2_counts.append(first_l2_at)
        if first_l3_at is not None:
            reached_l3_counts.append(first_l3_at)
        if first_l4_at is not None:
            reached_l4_counts.append(first_l4_at)

        conn.close()

    total_task_slots = num_runs * tasks_per_run
    residence_pct = {lvl: round((count / total_task_slots) * 100, 1) for lvl, count in level_time_spent.items()}
    flapping_rate = round((flapping_reversals / total_transitions * 100), 2) if total_transitions > 0 else 0.0

    return {
        "profile": learner_profile_cls.__name__,
        "num_runs": num_runs,
        "tasks_per_run": tasks_per_run,
        "l2_reach_rate": round(len(reached_l2_counts) / num_runs * 100, 1),
        "l2_avg_attempts": round(sum(reached_l2_counts) / len(reached_l2_counts), 2) if reached_l2_counts else None,
        "l3_reach_rate": round(len(reached_l3_counts) / num_runs * 100, 1),
        "l3_avg_attempts": round(sum(reached_l3_counts) / len(reached_l3_counts), 2) if reached_l3_counts else None,
        "l4_reach_rate": round(len(reached_l4_counts) / num_runs * 100, 1),
        "l4_avg_attempts": round(sum(reached_l4_counts) / len(reached_l4_counts), 2) if reached_l4_counts else None,
        "flapping_rate_pct": flapping_rate,
        "total_transitions": total_transitions,
        "flapping_reversals": flapping_reversals,
        "residence_pct": residence_pct
    }


def run_full_simulation_suite():
    print("=" * 75)
    print("  DataMind: Monte Carlo Fading Dynamics Simulation (N=1,000 runs per profile)")
    print("=" * 75)

    results = []
    for cls in [WeakLearner, AverageLearner, FastLearner]:
        print(f"\nSimulating {cls.__name__} (1,000 runs, 25 tasks each)...")
        res = run_monte_carlo_trial(cls, num_runs=1000, tasks_per_run=25)
        results.append(res)
        print(f"  Level 2 Reach Rate: {res['l2_reach_rate']}% (Avg {res['l2_avg_attempts']} attempts)")
        print(f"  Level 3 Reach Rate: {res['l3_reach_rate']}% (Avg {res['l3_avg_attempts']} attempts)")
        print(f"  Level 4 Reach Rate: {res['l4_reach_rate']}% (Avg {res['l4_avg_attempts']} attempts)")
        print(f"  Flapping Rate: {res['flapping_rate_pct']}% ({res['flapping_reversals']}/{res['total_transitions']} reversals)")
        print(f"  Residence Distribution: {res['residence_pct']}")

    print("\n" + "=" * 75)
    print("SIMULATION SUMMARY TABLE FOR THESIS & VIVA DEFENSE")
    print("=" * 75)
    print(f"{'Profile':<16} | {'L2 Rate (Att)':<14} | {'L3 Rate (Att)':<14} | {'L4 Rate (Att)':<14} | {'Flapping %':<10}")
    print("-" * 75)
    for r in results:
        l2_str = f"{r['l2_reach_rate']}% ({r['l2_avg_attempts'] or '-'})"
        l3_str = f"{r['l3_reach_rate']}% ({r['l3_avg_attempts'] or '-'})"
        l4_str = f"{r['l4_reach_rate']}% ({r['l4_avg_attempts'] or '-'})"
        print(f"{r['profile']:<16} | {l2_str:<14} | {l3_str:<14} | {l4_str:<14} | {r['flapping_rate_pct']:<10}%")
    print("=" * 75)


if __name__ == "__main__":
    run_full_simulation_suite()
