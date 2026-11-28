"""
Unit Tests for Benchmark Suite and Evaluation Engine.
Tests:
- Benchmark tasks coverage (40 verified tasks across S1–S6)
- Evaluator precision and tolerance
- Benchmark runner execution accuracy
- Report generation
"""

import pytest
from benchmark.tasks.benchmark_tasks import get_all_benchmark_tasks, get_tasks_by_skill
from benchmark.evaluator import BenchmarkEvaluator
from benchmark.runner import BenchmarkRunner
from benchmark.report_generator import BenchmarkReportGenerator


def test_benchmark_task_count_and_skills():
    tasks = get_all_benchmark_tasks()
    assert len(tasks) >= 30, f"Expected at least 30 benchmark tasks, found {len(tasks)}"

    skills = {t["skill_code"] for t in tasks}
    assert {"S1", "S2", "S3", "S4", "S5", "S6"}.issubset(skills)


def test_evaluator_comparisons():
    evaluator = BenchmarkEvaluator()

    # Numeric float match with tolerance
    t1 = {"expected": 14.3}
    pass1, score1, _ = evaluator.evaluate_result(t1, 14.32)
    assert pass1 is True

    # Boolean match
    t2 = {"expected": False}
    pass2, _, _ = evaluator.evaluate_result(t2, False)
    assert pass2 is True

    # Tuple match
    t3 = {"expected": (10, 5)}
    pass3, _, _ = evaluator.evaluate_result(t3, (10, 5))
    assert pass3 is True

    # Semantic keyword match
    t4 = {"expected": "histogram"}
    pass4, _, _ = evaluator.evaluate_result(t4, "Recommended: Histogram")
    assert pass4 is True


def test_benchmark_runner_full_pass():
    runner = BenchmarkRunner()
    summary = runner.run_all()
    assert summary["total_tasks"] >= 30
    assert summary["success_rate"] >= 95.0, f"Accuracy {summary['success_rate']}% below target threshold"
    assert summary["passed_tasks"] == summary["total_tasks"]


def test_report_generation():
    runner = BenchmarkRunner()
    summary = runner.run_all()
    report = BenchmarkReportGenerator.generate_markdown_report(summary)
    assert "# 🧪 DataMind Benchmark & Correctness Evaluation Report" in report
    assert "Dataset Inspection" in report
    assert "Correlation Interpretation" in report
