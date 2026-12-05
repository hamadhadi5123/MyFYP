"""
Tests for authentication service, password hashing, and user session management.
"""

import pytest
import config
from database.connection import get_db_connection
from database.schema import initialize_schema
from database.user_repository import UserRepository
from database.settings_repository import SettingsRepository
from core.auth_service import AuthService
from core.session import get_session


@pytest.fixture
def auth_service():
    """Create an isolated test database and AuthService instance."""
    conn = get_db_connection(":memory:")
    initialize_schema(conn)
    service = AuthService(db_conn=conn)
    yield service
    conn.close()
    get_session().logout()


def test_password_hashing_pbkdf2():
    """Verify PBKDF2 produces 64-char hex hashes and distinct salts."""
    hash1, salt1 = AuthService.hash_password("SuperSecret123")
    hash2, salt2 = AuthService.hash_password("SuperSecret123")

    assert len(hash1) == 64
    assert len(salt1) == 64
    # Different salts must yield different hashes
    assert salt1 != salt2
    assert hash1 != hash2

    # Verification must succeed
    assert AuthService.verify_password("SuperSecret123", hash1, salt1) is True
    # Verification must fail with wrong password
    assert AuthService.verify_password("WrongPassword123", hash1, salt1) is False


def test_registration_success(auth_service):
    """Test standard valid registration workflow."""
    success, msg, user_id = auth_service.register(
        full_name="Muhammad Hamad Asghar",
        email="hamad@university.edu",
        password="ValidPassword123",
        confirm_password="ValidPassword123"
    )
    assert success is True
    assert user_id is not None
    assert "success" in msg.lower()

    # Verify that password is NOT plaintext in database
    user_repo = UserRepository(auth_service.conn)
    user = user_repo.get_by_id(user_id)
    assert user is not None
    assert user["password_hash"] != "ValidPassword123"
    assert len(user["password_hash"]) == 64

    # Verify default user settings were initialized
    settings_repo = SettingsRepository(auth_service.conn)
    settings = settings_repo.get_by_user_id(user_id)
    assert settings is not None
    assert settings["theme"] == config.DEFAULT_THEME
    assert settings["autonomy_level"] == config.DEFAULT_AUTONOMY_LEVEL


def test_registration_validation_errors(auth_service):
    """Verify input validation catches bad registration payloads."""
    # Empty name
    s, m, _ = auth_service.register("", "a@b.com", "Pass1234", "Pass1234")
    assert s is False
    assert "name" in m.lower()

    # Invalid email
    s, m, _ = auth_service.register("Name", "bad-email", "Pass1234", "Pass1234")
    assert s is False
    assert "email" in m.lower()

    # Weak password
    s, m, _ = auth_service.register("Name", "a@b.com", "weak", "weak")
    assert s is False
    assert "password" in m.lower()

    # Password mismatch
    s, m, _ = auth_service.register("Name", "a@b.com", "Pass1234", "Pass5678")
    assert s is False
    assert "match" in m.lower()


def test_registration_duplicate_email(auth_service):
    """Verify duplicate email is rejected cleanly."""
    auth_service.register("First User", "duplicate@test.com", "Pass1234", "Pass1234")
    success, msg, _ = auth_service.register("Second User", "duplicate@test.com", "Pass1234", "Pass1234")
    assert success is False
    assert "already exists" in msg.lower()


def test_login_and_logout_lifecycle(auth_service):
    """Test full login, session establishment, and logout sequence."""
    auth_service.register("Hamad Asghar", "hamad@test.com", "SecretPass1", "SecretPass1")

    # Correct login
    ok, msg, user = auth_service.login("hamad@test.com", "SecretPass1")
    assert ok is True
    assert user is not None

    session = get_session()
    assert session.is_authenticated is True
    assert session.full_name == "Hamad Asghar"
    assert session.email == "hamad@test.com"

    # Logout
    auth_service.logout()
    assert session.is_authenticated is False
    assert session.current_user is None


def test_login_invalid_credentials(auth_service):
    """Verify login failure on bad password or nonexistent email."""
    auth_service.register("Hamad Asghar", "hamad@test.com", "SecretPass1", "SecretPass1")

    # Wrong password
    ok, msg, _ = auth_service.login("hamad@test.com", "WrongPassword1")
    assert ok is False
    assert "invalid email or password" in msg.lower()

    # Non-existent user
    ok, msg, _ = auth_service.login("nonexistent@test.com", "SecretPass1")
    assert ok is False
    assert "invalid email or password" in msg.lower()


def test_google_user_auto_provision_and_login(auth_service):
    """Verify that Google users are auto-provisioned or logged in seamlessly."""
    from core.auth import authenticate_or_register_google_user

    # 1. New Google user provisions automatically
    ok, msg, user = authenticate_or_register_google_user(
        email="new.google.student@gmail.com",
        full_name="Google Student",
        db_conn=auth_service.conn
    )
    assert ok is True
    assert user is not None
    assert user["email"] == "new.google.student@gmail.com"
    assert user["full_name"] == "Google Student"

    # 2. Existing Google user logs in without duplicate error
    ok2, msg2, user2 = authenticate_or_register_google_user(
        email="new.google.student@gmail.com",
        full_name="Google Student",
        db_conn=auth_service.conn
    )
    assert ok2 is True
    assert user2["id"] == user["id"]

    # 3. Invalid email fails cleanly
    bad_ok, bad_msg, _ = authenticate_or_register_google_user(
        email="notanemail",
        db_conn=auth_service.conn
    )
    assert bad_ok is False


def test_google_oauth_helpers():
    """Verify Google OAuth helper functions."""
    from core.google_auth import is_google_oauth_configured, get_google_auth_url, exchange_code_for_user

    # When unconfigured, url is empty and code exchange returns None safely
    assert exchange_code_for_user("dummy_code") is None

