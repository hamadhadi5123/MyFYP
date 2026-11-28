"""
Unit tests for OTPService (Email OTP verification, expiration, and database tracking).
"""

import os
import sqlite3
from unittest.mock import patch, MagicMock
from core.otp_service import OTPService


def test_otp_generation_and_storage():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    otp_svc = OTPService(conn)

    email = "hamad@university.edu"
    code = otp_svc.generate_and_store_otp(email)

    assert len(code) == 6
    assert code.isdigit()

    # When SMTP is not configured, returns False with setup notice and logs code
    with patch.dict(os.environ, {"SMTP_HOST": "", "SMTP_USER": "", "SMTP_PASS": ""}):
        success, msg = otp_svc.send_otp_email(email, code)
        assert success is False
        assert "SMTP" in msg

    # When SMTP is configured (mocked delivery)
    with patch.dict(os.environ, {"SMTP_HOST": "smtp.gmail.com", "SMTP_USER": "test@gmail.com", "SMTP_PASS": "pwd"}):
        with patch("smtplib.SMTP") as mock_smtp:
            mock_server = MagicMock()
            mock_smtp.return_value.__enter__.return_value = mock_server

            s_success, s_msg = otp_svc.send_otp_email(email, code)
            assert s_success is True
            assert "dispatched" in s_msg

    # Verify valid OTP
    valid, v_msg = otp_svc.verify_otp(email, code)
    assert valid is True
    assert "successfully" in v_msg

    # Re-using the same OTP should fail (is_used is now 1)
    valid2, v_msg2 = otp_svc.verify_otp(email, code)
    assert valid2 is False
    assert "Invalid" in v_msg2


def test_otp_invalid_code():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    otp_svc = OTPService(conn)

    email = "student@university.edu"
    otp_svc.generate_and_store_otp(email)

    valid, msg = otp_svc.verify_otp(email, "000000")
    assert valid is False
    assert "Invalid" in msg
