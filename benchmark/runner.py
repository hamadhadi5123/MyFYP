"""
Benchmark Suite Runner for DataMind.
Executes automated correctness benchmarks across all 40 verified tasks,
measuring execution success rate, numerical precision, and latency.
"""

from typing import Dict, Any, List, Optional
import time

from benchmark.tasks.benchmark_tasks import get_all_benchmark_tasks
from benchmark.reference_solutions.solutions import execute_reference_solution
from benchmark.evaluator import BenchmarkEvaluator


class BenchmarkRunner:
    def __init__(self):
        self.evaluator = BenchmarkEvaluator()

    def run_all(self, custom_solver: Optional[Any] = None) -> Dict[str, Any]:
        """
        Execute full benchmark suite against verified tasks.
        Uses custom_solver function(task) if provided, otherwise executes reference solutions.
        """
        tasks = get_all_benchmark_tasks()
        results = []
        total_time = 0.0

        for task in tasks:
            t_id = task["id"]
            start_t = time.perf_counter()

            try:
                if custom_solver:
                    cand_out = custom_solver(task)
                else:
                    cand_out = execute_reference_solution(t_id)
                dur = time.perf_counter() - start_t
                total_time += dur

                passed, score, msg = self.evaluator.evaluate_result(task, cand_out)
                results.append({
                    "task_id": t_id,
                    "skill_code": task["skill_code"],
                    "difficulty": task["difficulty"],
                    "title": task["title"],
                    "passed": passed,
                    "score": score,
                    "latency_ms": round(dur * 1000, 2),
                    "message": msg
                })
            except Exception as ex:
                dur = time.perf_counter() - start_t
                total_time += dur
                results.append({
                    "task_id": t_id,
                    "skill_code": task["skill_code"],
                    "difficulty": task["difficulty"],
                    "title": task["title"],
                    "passed": False,
                    "score": 0.0,
                    "latency_ms": round(dur * 1000, 2),
                    "message": f"Execution Error: {str(ex)}"
                })

        total_tasks = len(results)
        passed_count = sum(1 for r in results if r["passed"])
        success_rate = round((passed_count / total_tasks * 100.0), 2) if total_tasks > 0 else 0.0

        # Skill Breakdown
        skill_breakdown = {}
        for r in results:
            sk = r["skill_code"]
            if sk not in skill_breakdown:
                skill_breakdown[sk] = {"total": 0, "passed": 0}
            skill_breakdown[sk]["total"] += 1
            if r["passed"]:
                skill_breakdown[sk]["passed"] += 1

        for sk in skill_breakdown:
            tot = skill_breakdown[sk]["total"]
            pas = skill_breakdown[sk]["passed"]
            skill_breakdown[sk]["accuracy"] = round((pas / tot) * 100.0, 1)

        # Difficulty Breakdown
        diff_breakdown = {1: {"total": 0, "passed": 0}, 2: {"total": 0, "passed": 0}, 3: {"total": 0, "passed": 0}}
        for r in results:
            d = r["difficulty"]
            if d in diff_breakdown:
                diff_breakdown[d]["total"] += 1
                if r["passed"]:
                    diff_breakdown[d]["passed"] += 1

        for d in diff_breakdown:
            tot = diff_breakdown[d]["total"]
            pas = diff_breakdown[d]["passed"]
            diff_breakdown[d]["accuracy"] = round((pas / tot) * 100.0, 1) if tot > 0 else 0.0

        return {
            "total_tasks": total_tasks,
            "passed_tasks": passed_count,
            "failed_tasks": total_tasks - passed_count,
            "success_rate": success_rate,
            "total_duration_seconds": round(total_time, 3),
            "average_latency_ms": round((total_time / total_tasks) * 1000, 2) if total_tasks > 0 else 0.0,
            "skill_breakdown": skill_breakdown,
            "difficulty_breakdown": diff_breakdown,
            "detailed_results": results
        }
