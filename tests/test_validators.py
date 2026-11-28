"""
Unit tests for input validation logic in core/validators.py.
"""

from core.validators import (
    validate_full_name,
    validate_email,
    validate_password,
    validate_password_match
)


def test_validate_full_name_valid():
    valid, err = validate_full_name("Muhammad Hamad Asghar")
    assert valid is True
    assert err == ""


def test_validate_full_name_empty_or_short():
    valid, err = validate_full_name("")
    assert valid is False
    assert "required" in err.lower()

    valid, err = validate_full_name("   ")
    assert valid is False

    valid, err = validate_full_name("A")
    assert valid is False
    assert "at least 2" in err.lower()


def test_validate_email_valid():
    valid_emails = [
        "student@university.edu",
        "john.doe@sub.domain.org",
        "data_mind123@gmail.com"
    ]
    for email in valid_emails:
        valid, err = validate_email(email)
        assert valid is True, f"Failed on valid email: {email}"
        assert err == ""


def test_validate_email_invalid():
    invalid_emails = [
        "",
        "notanemail",
        "missing@domain",
        "@nodomain.com",
        "spaces in@email.com"
    ]
    for email in invalid_emails:
        valid, err = validate_email(email)
        assert valid is False, f"Should fail on invalid email: {email}"
        assert len(err) > 0


def test_validate_password_valid():
    valid, err = validate_password("PassWord123")
    assert valid is True
    assert err == ""


def test_validate_password_too_short():
    valid, err = validate_password("Short1")
    assert valid is False
    assert "at least 8" in err.lower()


def test_validate_password_missing_uppercase():
    valid, err = validate_password("lowercase123")
    assert valid is False
    assert "uppercase" in err.lower()


def test_validate_password_missing_lowercase():
    valid, err = validate_password("UPPERCASE123")
    assert valid is False
    assert "lowercase" in err.lower()


def test_validate_password_missing_number():
    valid, err = validate_password("PasswordNoNumber")
    assert valid is False
    assert "number" in err.lower()


def test_validate_password_match():
    valid, err = validate_password_match("Secret123", "Secret123")
    assert valid is True
    assert err == ""

    valid, err = validate_password_match("Secret123", "Different123")
    assert valid is False
    assert "match" in err.lower()

    valid, err = validate_password_match("Secret123", "")
    assert valid is False
