"""
PyInstaller Standalone Executable Packaging Script for DataMind Desktop UI (Phase 10).
Builds a production-grade native Windows bundle with:
- PySide6 Qt binaries and dynamic plugins
- SQLite schema migrations and asset resources
- Keyring OS credentials provider
- Embedded PyQtGraph, Pandas, and NumPy runtimes
"""

import os
import sys
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def build():
    print("=" * 70)
    print("  Packaging DataMind Desktop Standalone Executable (PyInstaller)")
    print("=" * 70)

    entry_point = BASE_DIR / "main_desktop.py"
    dist_dir = BASE_DIR / "dist"
    build_dir = BASE_DIR / "build"

    # PyInstaller arguments
    pyinstaller_args = [
        sys.executable,
        "-m", "PyInstaller",
        "--name=DataMind",
        "--windowed",
        "--noconfirm",
        "--clean",
        f"--distpath={dist_dir}",
        f"--workpath={build_dir}",
        # Add data directories (Windows format: src;dest)
        f"--add-data={BASE_DIR / 'database' / 'migrations'};database/migrations",
        f"--add-data={BASE_DIR / 'database' / 'schema.sql'};database",
        # Hidden imports
        "--hidden-import=PySide6",
        "--hidden-import=PySide6.QtCore",
        "--hidden-import=PySide6.QtGui",
        "--hidden-import=PySide6.QtWidgets",
        "--hidden-import=pyqtgraph",
        "--hidden-import=keyring",
        "--hidden-import=keyring.backends",
        "--hidden-import=keyring.backends.Windows",
        "--hidden-import=platformdirs",
        "--hidden-import=pandas",
        "--hidden-import=numpy",
        "--hidden-import=sqlite3",
        "--hidden-import=sklearn",
        str(entry_point)
    ]

    print("Executing PyInstaller build command...")
    result = subprocess.run(pyinstaller_args)
    if result.returncode == 0:
        print("\n" + "=" * 70)
        print("✅ BUILD COMPLETE: DataMind desktop executable generated!")
        print(f"Location: {dist_dir / 'DataMind' / 'DataMind.exe'}")
        print("=" * 70)
    else:
        print(f"\n❌ Build failed with exit code {result.returncode}")
        sys.exit(result.returncode)


if __name__ == "__main__":
    build()
