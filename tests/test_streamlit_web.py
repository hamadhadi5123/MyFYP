"""
Tests verifying that the Streamlit Browser Web Edition (app.py + ui/web/) and
Offline Native Desktop Edition (main.py + main_desktop.py) run independently,
have zero cross-UI framework coupling, and share complete RBAC & AppService parity.
"""

from pathlib import Path
from streamlit.testing.v1 import AppTest

from core.session import AppSession
from database.connection import get_db_connection
from database.initialization import init_database
from database.migrate import run_migrations
from services.app_service import AppService


APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def _make_file_service(db_file: Path, user_payload: dict) -> AppService:
    """Create a thread-safe file-backed SQLite AppService initialized with user row."""
    conn = get_db_connection(db_file)
    try:
        init_database(conn)
        run_migrations(conn)
        with conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO users (id, full_name, email, password_hash, password_salt, study_arm, role)
                VALUES (?, ?, ?, 'hash', 'salt', ?, ?);
                """,
                (
                    user_payload["id"],
                    user_payload["full_name"],
                    user_payload["email"],
                    user_payload["study_arm"],
                    user_payload["role"],
                ),
            )
    finally:
        conn.close()
    svc = AppService(db_file)
    svc.session = AppSession()
    svc.session.login(user_payload)
    return svc


def test_app_py_and_main_py_are_strictly_independent():
    root = Path(__file__).resolve().parent.parent
    app_src = (root / "app.py").read_text(encoding="utf-8")
    desktop_src = (root / "main_desktop.py").read_text(encoding="utf-8")

    assert "main_desktop" not in app_src
    assert "PySide6" not in app_src
    assert "streamlit" not in desktop_src


def test_streamlit_auth_renders_cleanly():
    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.run()
    assert not at.exception
    assert any("Sign In to Account" in b.label for b in at.button)


def test_streamlit_all_three_portals_render_with_role_parity(tmp_path):
    # Setup isolated file-backed AppService instances so SQLite connections are thread-safe across AppTest reruns
    for role, expected_labels in [
        ("student", ["Dashboard", "Co-Pilot Workspace", "Explanation Deck", "Datasets Manager", "Assessments", "Learning Curves", "Settings"]),
        ("instructor", ["Faculty Portal", "Co-Pilot Workspace", "Explanation Deck", "Datasets Manager", "Settings"]),
        ("admin", ["Admin Portal", "Settings"]),
    ]:
        user_payload = {
            "id": 10 if role == "student" else (20 if role == "instructor" else 9),
            "full_name": f"Test {role.title()}",
            "email": f"{role}@university.edu",
            "role": role,
            "study_arm": "treatment",
        }
        svc = _make_file_service(tmp_path / f"web_{role}.db", user_payload)

        at = AppTest.from_file(APP_PATH, default_timeout=20)
        at.session_state["dm_migrations_done"] = True
        at.session_state["dm_service"] = svc
        at.session_state["web_user"] = user_payload
        at.run()
        assert not at.exception
        sidebar_radio = next(r for r in at.radio if r.key == "web_sidebar_radio")
        assert sidebar_radio.options == expected_labels

        # Cycle through every sidebar view in that portal to ensure zero runtime errors
        for nav_label in expected_labels:
            sidebar_radio = next(r for r in at.radio if r.key == "web_sidebar_radio")
            sidebar_radio.set_value(nav_label)
            at.run()
            assert not at.exception, f"Exception in Streamlit {role}/{nav_label}: {at.exception}"


def test_streamlit_student_copilot_and_assessment_interaction(tmp_path):
    user_payload = {
        "id": 42,
        "full_name": "Web Student",
        "email": "webstudent@university.edu",
        "role": "student",
        "study_arm": "treatment",
    }
    svc = _make_file_service(tmp_path / "web_interaction.db", user_payload)

    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.session_state["dm_migrations_done"] = True
    at.session_state["dm_service"] = svc
    at.session_state["web_user"] = user_payload
    at.run()
    assert not at.exception

    # Switch to Assessments and submit an attempt
    sidebar_radio = next(r for r in at.radio if r.key == "web_sidebar_radio")
    sidebar_radio.set_value("Assessments")
    at.run()
    assert not at.exception

    submit_btn = next(b for b in at.button if "Submit Assessment" in b.label)
    submit_btn.click()
    at.run()
    assert not at.exception
    assert any("MCQ Score:" in s.value for s in at.success)

    # Switch to Datasets and verify page loads cleanly
    sidebar_radio = next(r for r in at.radio if r.key == "web_sidebar_radio")
    sidebar_radio.set_value("Datasets Manager")
    at.run()
    assert not at.exception


def test_streamlit_dedicated_port_and_light_theme_config():
    root = Path(__file__).resolve().parent.parent
    cfg_txt = (root / ".streamlit" / "config.toml").read_text(encoding="utf-8")
    assert "port = 8502" in cfg_txt
    assert 'base = "light"' in cfg_txt


def test_google_oauth_detects_occupied_callback_port():
    import socket
    from core import google_auth

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    sock.listen(1)
    busy_port = sock.getsockname()[1]
    try:
        assert google_auth._is_port_listening("127.0.0.1", busy_port, socket.AF_INET) is True
    finally:
        sock.close()


def test_streamlit_copilot_ui_question_rotation_on_correct_answer(tmp_path):
    user_payload = {
        "id": 77,
        "full_name": "Rotation Tester",
        "email": "rotate@university.edu",
        "role": "student",
        "study_arm": "treatment",
    }
    svc = _make_file_service(tmp_path / "web_rotate.db", user_payload)
    svc._uploaded_dataframe = __import__("pandas").DataFrame(
        {"Department": ["Sales", "Tech", "Sales", "Tech"], "Salary": [100.0, None, 300.0, 400.0]}
    )
    svc._uploaded_dataset_meta = {"id": 888, "name": "rotate_demo.csv"}
    svc._uploaded_df_revision = 1

    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.session_state["dm_migrations_done"] = True
    at.session_state["dm_service"] = svc
    at.session_state["web_user"] = user_payload
    at.session_state["web_nav"] = "copilot"
    at.run()
    assert not at.exception

    # 1. Wrong solution must keep the exact same active question
    t0 = svc.get_current_task("S1")
    code_area = next(t for t in at.text_area if t.key == "web_code_S1")
    code_area.set_value("result = 999999")
    next(b for b in at.button if b.key == "web_run_btn").click()
    at.run()
    assert not at.exception
    assert any("ATTEMPT INCORRECT" in e.value for e in at.error)
    assert svc.get_current_task("S1")["title"] == t0["title"]

    # 2. Solving with exact reference solutions rotates question EVERY time in Streamlit UI
    seen = [t0["title"]]
    for _ in range(3):
        curr = svc.get_current_task("S1")
        code_area = next(t for t in at.text_area if t.key == "web_code_S1")
        code_area.set_value(curr["reference_solution"])
        next(b for b in at.button if b.key == "web_run_btn").click()
        at.run()
        assert not at.exception
        assert any("VERIFICATION PASSED" in s.value for s in at.success)
        nxt = svc.get_current_task("S1")
        assert nxt["title"] != curr["title"]
        seen.append(nxt["title"])
    assert len(set(seen)) >= 3
