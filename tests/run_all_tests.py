"""
Comprehensive Test Runner for DataMind Test Suite.
Executes all unit, benchmark, and integration test modules.
"""

import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


def run():
    print("=" * 70)
    print("  DataMind: Master Test Suite Execution (Approach A & Approach B)")
    print("=" * 70)

    test_files = [
        "tests/test_learner_model.py",
        "tests/test_autonomy.py",
        "tests/test_fading.py",
        "tests/test_confidence.py",
        "tests/test_metrics.py",
        "tests/test_simulated_learners.py",
        "tests/test_property_learner.py",
        "tests/test_variety_engine.py",
        "tests/test_enterprise_security.py",
        "tests/test_sandbox.py",
        "tests/test_user_code_runner.py",
        "tests/test_bandit_and_probes.py",
        "tests/test_teacher_layers.py",
        "tests/test_desktop_ui.py",
        "tests/test_study_protocols.py",
        "tests/test_assessments.py",
        "tests/test_benchmark.py",
        "tests/test_integration.py",
        "tests/test_analysis.py",
        "tests/test_auth.py",
        "tests/test_validators.py",
        "tests/test_database.py",
        "tests/test_dataset_upload.py",
        "tests/test_full_system_evaluation.py"
    ]

    args = ["-v", "--disable-warnings", "-p", "no:anyio"] + test_files
    exit_code = pytest.main(args)
    sys.exit(exit_code)


if __name__ == "__main__":
    run()
