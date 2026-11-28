"""
Non-blocking Thread Worker for PySide6 Desktop UI.
Executes long-running tasks (LLM completions, code sandboxes, file I/O) on QThreadPool,
delivering outputs and errors safely back to the Qt event loop via QObject signals.
"""

import sys
import traceback
from typing import Callable, Any
from PySide6.QtCore import QRunnable, QObject, Signal, Slot


class WorkerSignals(QObject):
    """Signals available from a running worker thread."""
    started = Signal()
    finished = Signal()
    error = Signal(str)
    result = Signal(object)
    progress = Signal(int)


class Worker(QRunnable):
    """Worker thread running a callable task on QThreadPool."""

    def __init__(self, fn: Callable, *args, **kwargs):
        super().__init__()
        self.fn = fn
        self.args = args
        self.kwargs = kwargs
        self.signals = WorkerSignals()

    @Slot()
    def run(self):
        """Execute the target function and emit appropriate signals."""
        self.signals.started.emit()
        try:
            res = self.fn(*self.args, **self.kwargs)
            self.signals.result.emit(res)
        except Exception as ex:
            tb = traceback.format_exc()
            self.signals.error.emit(f"{str(ex)}\n\n{tb}")
        finally:
            self.signals.finished.emit()
