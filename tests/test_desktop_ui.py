"""
Unit tests for PySide6 Desktop UI, Custom Dial, and Worker Threading (Phase 6).
Runs headlessly with offscreen platform.
"""

import os
import re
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

import config
from services.app_service import AppService
from database.user_repository import UserRepository
from ui.theme import get_stylesheet
from ui.icons import get_app_icon, get_icon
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


def test_light_default_theme_and_solid_icons():
    assert config.DEFAULT_THEME == "light"
    assert config.APP_ICON_PATH.exists()
    assert config.APP_ICO_PATH.exists()
    assert not get_app_icon().isNull()

    for icon_name in (
        "dashboard",
        "copilot",
        "deck",
        "datasets",
        "assessments",
        "progress",
        "admin",
        "instructor",
        "settings",
        "logout",
    ):
        assert not get_icon(icon_name).isNull(), f"Icon {icon_name} rendered null"

    service = AppService(":memory:")
    window = MainWindow(service)
    assert window.current_theme == "light"
    assert not window.logout_btn.icon().isNull()

    emoji_re = re.compile(
        "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\u2300-\u23FF\u2B00-\u2BFF]+",
        flags=re.UNICODE,
    )
    for key, btn in window.nav_buttons.items():
        assert not emoji_re.findall(btn.text()), f"Unexpected emoji in nav button {key}: {btn.text()!r}"
        assert not btn.icon().isNull(), f"Missing solid SVG icon on nav button {key}"
    window.close()


def test_copilot_screen_rotates_on_correct_and_keeps_on_wrong():
    service = AppService(":memory:")
    window = MainWindow(service)
    window.on_login_successful(
        {"id": 1, "full_name": "Student One", "email": "s1@outgrow.edu", "role": "student", "study_arm": "treatment"}
    )
    window.navigate_to("copilot:S1")

    copilot = window.screen_copilot
    first_probe_id = copilot._loaded_probe_id
    first_task = service.get_current_task("S1")

    # Right-side question title & instruction must be selectable and one-click copyable
    assert bool(copilot.task_title.textInteractionFlags() & Qt.TextSelectableByMouse)
    assert bool(copilot.task_instruction.textInteractionFlags() & Qt.TextSelectableByMouse)
    copilot.copy_task_to_clipboard()
    copied = QApplication.clipboard().text()
    assert first_task["title"] in copied
    assert first_task["target_column"] in copied

    # User types broken code and receives wrong result -> question and typed code must stay intact
    broken_code = "df['Wrong'] = 0"
    copilot.code_editor.setPlainText(broken_code)
    wrong_res = service.submit_task_attempt("S1", broken_code, confidence=3)
    copilot._on_run_result(wrong_res)
    assert wrong_res["is_correct"] is False
    assert copilot._loaded_probe_id == first_probe_id
    assert copilot.code_editor.toPlainText() == broken_code

    # User solves current question -> UI must load next question and clear old solved code
    solved_code = first_task["reference_solution"]
    copilot.code_editor.setPlainText(solved_code)
    pass_res = service.submit_task_attempt("S1", solved_code, confidence=4)
    copilot._on_run_result(pass_res)
    assert pass_res["is_correct"] is True
    assert copilot._loaded_probe_id != first_probe_id
    assert solved_code not in copilot.code_editor.toPlainText()
    assert "Next Challenge Loaded" in copilot.terminal_output.toPlainText()
    window.close()


def test_instructor_ui_hides_skill_improvement_and_shows_student_datasets(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "UPLOADS_DIR", tmp_path / "uploads")
    service = AppService(":memory:")
    conn = service.get_connection()
    repo = UserRepository(conn)

    s_id = repo.create_user("Sara Ali", "sara@datamind.edu", "h", "s")
    t_id = repo.create_user("Dr. Bilal", "bilal@datamind.edu", "h", "s")
    repo.update_role(t_id, "instructor")

    # Student uploads a CSV
    service.session.login({"id": s_id, "full_name": "Sara Ali", "email": "sara@datamind.edu", "role": "student"})
    ok, _, ds_id = service.upload_dataset(
        "sara_telemetry.csv",
        df=pd.DataFrame({"Group": ["X", "Y"], "Metric": [12.5, 44.0]}),
    )
    assert ok is True and ds_id is not None
    service.logout()

    # Teacher logs into UI
    teacher_user = {"id": t_id, "full_name": "Dr. Bilal", "email": "bilal@datamind.edu", "role": "instructor", "study_arm": "treatment"}
    service.session.login(teacher_user)
    window = MainWindow(service)
    window.on_login_successful(teacher_user)

    # Co-Pilot hides student skill improvement (Autonomy Dial, Confidence Slider, Tier badge, Run button)
    window.navigate_to("copilot")
    cp = window.screen_copilot
    assert cp.dial_card.isHidden() is True
    assert cp.difficulty_badge.isHidden() is True
    assert cp.conf_card.isHidden() is True
    assert cp.run_btn.isHidden() is True
    assert cp.terminal_output.isHidden() is True
    assert cp.faculty_actions_widget.isHidden() is False

    # Explanation Deck hides student practice launch & bandit reward bars
    window.navigate_to("deck")
    dk = window.screen_deck
    assert dk.practice_btn.isHidden() is True
    assert all(entry["fb_card"].isHidden() is True for entry in dk._tab_views)

    # Datasets Manager shows student datasets with student uploader label
    window.navigate_to("datasets")
    ds_scr = window.screen_datasets
    items_text = [ds_scr.dataset_list.item(i).text() for i in range(ds_scr.dataset_list.count())]
    assert any("sara_telemetry" in txt and "Sara Ali" in txt for txt in items_text)
    window.handle_logout()
    window.close()


def test_copilot_prompts_and_answers_strictly_isolated_across_roles_and_users():
    """Student prompts/answers never appear to Teacher or another Student, and Teacher prompts never appear to Students."""
    service = AppService(":memory:")
    service.set_active_provider("offline")
    conn = service.get_connection()
    repo = UserRepository(conn)

    s1_id = repo.create_user("Student One", "s1_iso@datamind.edu", "h", "s")
    s2_id = repo.create_user("Student Two", "s2_iso@datamind.edu", "h", "s")
    t_id = repo.create_user("Teacher One", "t_iso@datamind.edu", "h", "s")
    repo.update_role(t_id, "instructor")

    s1_user = {"id": s1_id, "full_name": "Student One", "email": "s1_iso@datamind.edu", "role": "student", "study_arm": "treatment"}
    s2_user = {"id": s2_id, "full_name": "Student Two", "email": "s2_iso@datamind.edu", "role": "student", "study_arm": "treatment"}
    t_user = {"id": t_id, "full_name": "Teacher One", "email": "t_iso@datamind.edu", "role": "instructor", "study_arm": "treatment"}

    window = MainWindow(service)
    cp = window.screen_copilot

    # 1. Student One sends a prompt and gets response
    service.session.login(s1_user)
    window.on_login_successful(s1_user)
    window.navigate_to("copilot:S1")
    s1_owner = cp._get_chat_owner_key()
    cp.chat_display.append("<p>STUDENT_ONE_SECRET_PROMPT</p>")
    cp._user_chat_snippets.setdefault(s1_owner, []).append("<p>STUDENT_ONE_SECRET_PROMPT</p>")
    cp._on_tutor_result({"response": "STUDENT_ONE_REPLY", "level": 0, "modality": "procedural"}, s1_owner)
    assert "STUDENT_ONE_SECRET_PROMPT" in cp.chat_display.toPlainText()
    assert "STUDENT_ONE_REPLY" in cp.chat_display.toPlainText()

    # 2. Student One logs out -> Teacher logs in -> MUST NOT see Student One's prompts or answers
    window.handle_logout()
    service.session.login(t_user)
    window.on_login_successful(t_user)
    window.navigate_to("copilot")
    teacher_chat = cp.chat_display.toPlainText()
    assert "STUDENT_ONE_SECRET_PROMPT" not in teacher_chat
    assert "STUDENT_ONE_REPLY" not in teacher_chat

    # Late callback from Student One must NOT pollute Teacher's chat display
    cp._on_tutor_result({"response": "STALE_STUDENT_LATE_REPLY", "level": 0, "modality": "procedural"}, s1_owner)
    assert "STALE_STUDENT_LATE_REPLY" not in cp.chat_display.toPlainText()

    # Teacher sends faculty paper prompt
    t_owner = cp._get_chat_owner_key()
    cp.chat_display.append("<p>TEACHER_EXAM_PAPER_PROMPT</p>")
    cp._user_chat_snippets.setdefault(t_owner, []).append("<p>TEACHER_EXAM_PAPER_PROMPT</p>")
    cp._on_tutor_result({"response": "TEACHER_EXAM_ANSWER_KEY", "level": 0, "modality": "procedural"}, t_owner)
    assert "TEACHER_EXAM_PAPER_PROMPT" in cp.chat_display.toPlainText()

    # 3. Teacher logs out -> Student Two logs in -> sees NEITHER Student One NOR Teacher
    window.handle_logout()
    service.session.login(s2_user)
    window.on_login_successful(s2_user)
    window.navigate_to("copilot")
    s2_chat = cp.chat_display.toPlainText()
    assert "STUDENT_ONE_SECRET_PROMPT" not in s2_chat
    assert "TEACHER_EXAM_PAPER_PROMPT" not in s2_chat
    assert "TEACHER_EXAM_ANSWER_KEY" not in s2_chat

    # 4. Student Two logs out -> Student One logs back in -> sees OWN prompts only, ZERO Teacher text
    window.handle_logout()
    service.session.login(s1_user)
    window.on_login_successful(s1_user)
    window.navigate_to("copilot")
    s1_restored = cp.chat_display.toPlainText()
    assert "STUDENT_ONE_SECRET_PROMPT" in s1_restored
    assert "TEACHER_EXAM_PAPER_PROMPT" not in s1_restored
    assert "TEACHER_EXAM_ANSWER_KEY" not in s1_restored

    window.handle_logout()
    window.close()


