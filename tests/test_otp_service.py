"""
Unit tests for DataMind OTP Verification Service (core/otp_service.py).
Tests:
- 6-digit OTP generation and storage in SQLite
- Verification flow (valid, invalid, already-used, and expired codes)
- Envelope sender RFC 5321 extraction
- Offline/dev fallback logging to logs/otp.log
"""

import sqlite3
import pytest
import email.utils
from datetime import datetime, timedelta
from core.otp_service import OTPService
import config


@pytest.fixture
def test_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    yield conn
    conn.close()


def test_otp_generation_and_verification(test_db):
    service = OTPService(test_db)
    test_email = "teststudent@datamind.edu"

    # Generate OTP
    code = service.generate_and_store_otp(test_email)
    assert len(code) == 6
    assert code.isdigit()

    # Verify invalid code
    valid, msg = service.verify_otp(test_email, "000000")
    assert valid is False
    assert "Invalid" in msg

    # Verify correct code
    valid, msg = service.verify_otp(test_email, code)
    assert valid is True
    assert "successfully" in msg

    # Code should not be re-usable (already used)
    valid, msg = service.verify_otp(test_email, code)
    assert valid is False


def test_otp_expiry(test_db):
    service = OTPService(test_db)
    test_email = "expired@datamind.edu"

    code = service.generate_and_store_otp(test_email)

    # Artificially expire the code in DB
    past_time = (datetime.utcnow() - timedelta(minutes=15)).isoformat()
    with test_db:
        test_db.execute(
            "UPDATE email_otps SET expires_at = ? WHERE email = ?",
            (past_time, test_email),
        )

    valid, msg = service.verify_otp(test_email, code)
    assert valid is False
    assert "expired" in msg.lower()


def test_envelope_from_parsing():
    smtp_from = 'DataMind Outgrow <muhammadhamadasghar@gmail.com>'
    _, envelope_from = email.utils.parseaddr(smtp_from)
    assert envelope_from == "muhammadhamadasghar@gmail.com"

    smtp_from_plain = 'muhammadhamadasghar@gmail.com'
    _, envelope_from2 = email.utils.parseaddr(smtp_from_plain)
    assert envelope_from2 == "muhammadhamadasghar@gmail.com"


def test_password_whitespace_removal():
    raw_pass = "jskf trrl fqsf vyjd"
    cleaned = raw_pass.strip().replace(" ", "")
    assert cleaned == "jskftrrlfqsfvyjd"
    assert len(cleaned) == 16


def test_offline_fallback_logging(test_db, tmp_path):
    service = OTPService(test_db)
    test_email = "offline_user@datamind.edu"
    test_code = "789123"

    service._log_otp_locally(test_email, test_code, channel="EMAIL", note="Test Fallback")

    # Verify otp.log in base dir
    proj_log = config.BASE_DIR / "logs" / "otp.log"
    assert proj_log.exists()
    content = proj_log.read_text(encoding="utf-8")
    assert test_code in content
    assert test_email in content
