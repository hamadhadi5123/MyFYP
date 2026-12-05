"""
Main Desktop Entry Point for Outgrow (DataMind) Native PySide6 Application.
Features:
- High-DPI scaling configuration for 4K / Retina displays
- Global crash logger with sys.excepthook
- Automatic SQLite migration verification on startup
- Complete non-blocking UI launch
"""

import sys
import os
import traceback
from pathlib import Path

# Suppress harmless Windows monitor ICC profile warnings in Qt terminal output
os.environ.setdefault("QT_LOGGING_RULES", "qt.gui.icc*=false")

# Preload scientific & backend libraries before PySide6 to bypass shibokensupport's slow source-scanning import hook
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

from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import Qt

# Ensure root in sys.path
_ROOT = Path(__file__).resolve().parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import config
from database.migrate import run_migrations
from services.app_service import AppService
from ui.theme import get_stylesheet
from ui.icons import get_app_icon
from ui.desktop.main_window import MainWindow


def exception_hook(exctype, value, tb):
    """Global crash logger catching unhandled exceptions."""
    err_msg = "".join(traceback.format_exception(exctype, value, tb))
    print(f"CRITICAL UNHANDLED ERROR:\n{err_msg}", file=sys.stderr)

    # Log to disk in user logs directory
    try:
        log_file = config.LOGS_DIR / "crash.log"
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"\n--- CRASH AT {traceback.format_exc()} ---\n{err_msg}\n")
    except Exception:
        pass

    # Show dialog if application instance exists
    if QApplication.instance():
        QMessageBox.critical(
            None,
            "Unexpected Application Error",
            f"An unexpected error occurred:\n\n{str(value)}\n\nA crash log was saved to:\n{config.LOGS_DIR}"
        )


def main():
    print("[DataMind Desktop] Starting application initialization...", flush=True)
    sys.excepthook = exception_hook

    # High-DPI scaling
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    print("[DataMind Desktop] Creating QApplication instance...", flush=True)
    app = QApplication(sys.argv)
    app.setApplicationName(config.APP_NAME)
    app.setApplicationVersion(config.APP_VERSION)
    app.setOrganizationName("DataMind")
    app_icon = get_app_icon()
    if not app_icon.isNull():
        app.setWindowIcon(app_icon)

    print("[DataMind Desktop] Applying stylesheet...", flush=True)
    app.setStyleSheet(get_stylesheet(config.DEFAULT_THEME))

    print("[DataMind Desktop] Running database migrations...", flush=True)
    try:
        applied = run_migrations()
        if applied:
            print(f"[DataMind Desktop] Applied {len(applied)} pending database migrations.", flush=True)
    except Exception as ex:
        print(f"[DataMind Desktop] Migration check notice: {ex}", flush=True)

    print("[DataMind Desktop] Initializing AppService...", flush=True)
    service = AppService()

    print("[DataMind Desktop] Creating MainWindow...", flush=True)
    window = MainWindow(service)
    window.show()
    window.raise_()
    window.activateWindow()
    print(f"[DataMind Desktop] Application MainWindow is active and visible on screen (PID {os.getpid()}).", flush=True)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
