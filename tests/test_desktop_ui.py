"""
Unit tests for PySide6 Desktop UI, Custom Dial, and Worker Threading (Phase 6).
Runs headlessly with offscreen platform.
"""

import os
import sys
import pytest
import pandas as pd
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QThreadPool

os.environ["QT_QPA_PLATFORM"] = "offscreen"

# Ensure QApplication singleton
app = QApplication.instance()
if app is None:
    app = QApplication([])

from services.app_service import AppService
from database.user_repository import UserRepository
from ui.theme import get_stylesheet
from ui.components.autonomy_dial_widget import AutonomyDialWidget
from ui.components.worker import Worker
from ui.desktop.screens.datasets_screen import PandasTableModel
from ui.desktop.main_window import MainWindow


def test_theme_stylesheets():
    dark_qss = get_stylesheet("dark")
    light_qss = get_stylesheet("light")
    assert "#0B0F19" in dark_qss or "#0F172A" in dark_qss
    assert "#F8FAFC" in light_qss
    assert "QPushButton" in dark_qss
    assert "QMenu" in dark_qss
    assert "QMenu" in light_qss
    assert "QMessageBox" in dark_qss
    assert "QMessageBox" in light_qss


def test_autonomy_dial_widget():
    dial = AutonomyDialWidget()
    assert dial.current_level == 0

    # Test setting levels
    dial.set_level(2, 0.65)
    assert dial.current_level == 2
    assert dial._probability == 0.65
    assert dial._needle_angle == 180.0 - (2 * 36.0 + 18.0)

    # Test clamping
    dial.set_level(10, 1.5)
    assert dial.current_level == 4
    assert dial._probability == 1.0


def test_pandas_table_model():
    df = pd.DataFrame({"Col1": [1, 2, 3], "Col2": ["A", "B", "C"]})
    model = PandasTableModel(df)

    assert model.rowCount() == 3
    assert model.columnCount() == 2

    # Verify cell data
    idx0 = model.index(0, 0)
    assert model.data(idx0, Qt.DisplayRole) == "1"

    idx1 = model.index(1, 1)
    assert model.data(idx1, Qt.DisplayRole) == "B"


def test_worker_threading():
    def simple_task(x, y):
        return x + y

    worker = Worker(simple_task, 15, 25)
    captured = {}

    def on_result(res):
        captured["val"] = res

    worker.signals.result.connect(on_result)
    worker.run()  # Direct synchronous invocation for testing

    assert captured.get("val") == 40


def test_main_window_and_navigation():
    service = AppService(":memory:")
    conn = service.get_connection()
    repo = UserRepository(conn)
    uid = repo.create_user(
        full_name="Muhammad Hamad Asghar",
        email="muhammadhamadasghar@gmail.com",
        password_hash="hash",
        password_salt="salt"
    )
    service.session.login({
        "id": uid,
        "full_name": "Muhammad Hamad Asghar",
        "email": "muhammadhamadasghar@gmail.com",
        "role": "admin",
        "study_arm": "treatment"
    })
    window = MainWindow(service)

    # Initially at login screen (index 0)
    assert window.stack.currentIndex() == 0
    assert window.sidebar.isHidden()

    # Simulate login as Superadmin
    window.on_login_successful({
        "id": uid,
        "full_name": "Muhammad Hamad Asghar",
        "email": "muhammadhamadasghar@gmail.com",
        "role": "admin",
        "study_arm": "treatment"
    })

    assert not window.sidebar.isHidden()
    # Superadmin lands on Research & Study Screen (index 7)
    assert window.stack.currentIndex() == 7
    # Verify strict Admin sidebar visibility matrix (Admin sees ONLY Admin Portal & Settings)
    assert not window.nav_buttons["admin"].isHidden()
    assert not window.nav_buttons["settings"].isHidden()
    for non_admin_key in ("instructor", "datasets", "copilot", "deck", "dashboard", "assessments", "progress"):
        assert window.nav_buttons[non_admin_key].isHidden()

    # Admin accesses Settings and CAN see system AI Provider & Keyring Vault
    window.navigate_to("settings")
    assert window.stack.currentIndex() == 9
    assert not window.screen_settings.llm_card.isHidden()

    # Admin navigates back to Admin Portal (index 7)
    window.navigate_to("admin")
    assert window.stack.currentIndex() == 7
    window.screen_admin.refresh_screen()
    assert "Participants" in window.screen_admin.card_treat.count_label.text()
    assert window.screen_admin.tabs.count() == 3

    # Admin blocked from Student & Teacher screens (strict portal separation)
    for blocked_key in ("dashboard", "assessments", "copilot", "deck", "datasets", "instructor", "progress"):
        window.navigate_to(blocked_key)
        assert window.stack.currentIndex() == 7

    # Test student RBAC: student sees personal workspace and cannot access admin/instructor or system API keys
    uid_student = repo.create_user(
        full_name="Normal Student",
        email="student@datamind.edu",
        password_hash="hash",
        password_salt="salt"
    )
    service.session.login({
        "id": uid_student,
        "full_name": "Normal Student",
        "email": "student@datamind.edu",
        "role": "student",
        "study_arm": "treatment"
    })
    window.on_login_successful({
        "id": uid_student,
        "full_name": "Normal Student",
        "email": "student@datamind.edu",
        "role": "student",
        "study_arm": "treatment"
    })
    assert window.stack.currentIndex() == 1  # Student lands on personal dashboard
    for st_key in ("dashboard", "copilot", "deck", "datasets", "assessments", "progress", "settings"):
        assert not window.nav_buttons[st_key].isHidden()
    assert window.nav_buttons["admin"].isHidden()
    assert window.nav_buttons["instructor"].isHidden()

    # Student navigates to copilot, deck, assessments, progress, settings (without system API key card)
    window.navigate_to("copilot")
    assert window.stack.currentIndex() == 2
    window.navigate_to("deck")
    assert window.stack.currentIndex() == 3
    window.navigate_to("assessments")
    assert window.stack.currentIndex() == 5
    window.navigate_to("progress")
    assert window.stack.currentIndex() == 6
    window.navigate_to("settings")
    assert window.stack.currentIndex() == 9
    assert window.screen_settings.llm_card.isHidden()

    # Student blocked from admin and instructor portals
    window.navigate_to("admin")
    assert window.stack.currentIndex() == 1
    window.navigate_to("instructor")
    assert window.stack.currentIndex() == 1

    # Test instructor RBAC: instructor lands on faculty portal and cannot access admin, student dashboard, or API keys
    uid_inst = repo.create_user(
        full_name="Faculty Instructor",
        email="instructor@datamind.edu",
        password_hash="hash",
        password_salt="salt"
    )
    repo.update_role(uid_inst, "instructor")
    window.on_login_successful({
        "id": uid_inst,
        "full_name": "Faculty Instructor",
        "email": "instructor@datamind.edu",
        "role": "instructor",
        "study_arm": "treatment"
    })
    assert window.stack.currentIndex() == 8  # Landed on instructor portal
    assert window.screen_instructor.tabs.count() == 4
    for inst_key in ("instructor", "copilot", "deck", "datasets", "settings"):
        assert not window.nav_buttons[inst_key].isHidden()
    for hidden_inst_key in ("admin", "dashboard", "assessments", "progress"):
        assert window.nav_buttons[hidden_inst_key].isHidden()

    # Instructor can inspect Explanation Deck and Settings (without Admin API key vault)
    window.navigate_to("deck")
    assert window.stack.currentIndex() == 3
    window.navigate_to("settings")
    assert window.stack.currentIndex() == 9
    assert window.screen_settings.llm_card.isHidden()

    # Instructor blocked from admin and student personal screens
    window.navigate_to("admin")
    assert window.stack.currentIndex() == 8
    window.navigate_to("dashboard")
    assert window.stack.currentIndex() == 8
    window.navigate_to("assessments")
    assert window.stack.currentIndex() == 8

    # Test logout
    window.handle_logout()
    assert window.stack.currentIndex() == 0
    assert window.sidebar.isHidden()


def test_theme_table_alternating_colors_and_controls():
    dark_qss = get_stylesheet("dark")
    light_qss = get_stylesheet("light")

    # Dark mode table alternating rows check
    assert "alternate-background-color: #0E1626;" in dark_qss
    assert "QTableView::item:alternate" in dark_qss

    # Light mode table alternating rows check
    assert "alternate-background-color: #F8FAFC;" in light_qss
    assert "QTableView::item:alternate" in light_qss

    # Both modes must style QComboBox, QRadioButton, and whyBox
    for qss in [dark_qss, light_qss]:
        assert "QComboBox" in qss
        assert "QRadioButton" in qss
        assert "QProgressBar" in qss
        assert "whyBox" in qss

