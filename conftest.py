"""
conftest.py — ensures E:\\Projects\\FYP\\DataMind is on sys.path for all pytest runs.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Preload heavy non-Qt scientific/backend modules before PySide6 to avoid shibokensupport import-hook stalls
for _mod in (
    "numpy",
    "pandas",
    "keyring",
    "scipy.sparse",
    "sklearn.decomposition",
    "sklearn.feature_extraction.text",
    "sklearn.metrics.pairwise",
    "sklearn.preprocessing",
    "ai.rag_engine",
    "services.app_service",
):
    try:
        __import__(_mod)
    except Exception:
        pass
