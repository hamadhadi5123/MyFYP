"""
conftest.py — ensures E:\\Projects\\FYP\\DataMind is on sys.path for all pytest runs.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
