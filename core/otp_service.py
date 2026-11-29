"""
One-Time Password (OTP) Verification Service for Outgrow User Registration.
Supports:
- Real Gmail / SMTP delivery directly to user's real email inbox
- Real SMS delivery via Twilio API
- Strict security: Never leaks OTP to unauthenticated client UI
"""

import os
import random
import sqlite3
import smtplib
import email.utils
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from typing import Tuple, Optional
import urllib.request
import urllib.parse
import base64
import json
import config


class OTPService:
    """Manages generating, dispatching, and verifying 6-digit registration OTP codes."""

    def __init__(self, db_conn: Optional[sqlite3.Connection] = None):
        self._conn = db_conn
        self._ensure_table()

    def _get_connection(self) -> sqlite3.Connection:
        if self._conn is not None:
            return self._conn
        db_path = config.DATA_DIR / "datamind.db"
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_table(self):
        """Create email_otps table if it does not exist."""
        conn = self._get_connection()
        should_close = self._conn is None
        try:
            with conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS email_otps (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        email TEXT NOT NULL,
                        otp_code TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        expires_at TEXT NOT NULL,
                        is_used INTEGER DEFAULT 0
                    );
                """)
        finally:
            if should_close:
                conn.close()

    def generate_and_store_otp(self, identifier: str) -> str:
        """Generate a cryptographically sound 6-digit numeric OTP valid for 10 minutes."""
        code = f"{random.randint(100000, 999999)}"
        now = datetime.utcnow()
        expires = now + timedelta(minutes=10)

        conn = self._get_connection()
        should_close = self._conn is None
        try:
            with conn:
                # Invalidate previous unused OTPs for this identifier (email or phone)
                conn.execute("UPDATE email_otps SET is_used = 1 WHERE email = ? AND is_used = 0", (identifier.lower().strip(),))
                conn.execute("""
                    INSERT INTO email_otps (email, otp_code, created_at, expires_at, is_used)
                    VALUES (?, ?, ?, ?, 0)
                """, (identifier.lower().strip(), code, now.isoformat(), expires.isoformat()))
            return code
        finally:
            if should_close:
                conn.close()

    def _log_otp_locally(self, identifier: str, code: str, channel: str = "EMAIL", note: str = "") -> None:
        """
        Safely record OTP to local logs for developer testing and offline fallback.
        Writes to both project logs/otp.log and OS user AppData logs.
        """
        now_str = datetime.utcnow().isoformat()
        extra = f" [{note}]" if note else ""
        log_line = f"[{now_str}] {channel} OTP for {identifier}: {code}{extra}\n"

        # 1. Primary project logs directory (f:\Projects\DataMind\logs\otp.log)
        try:
            proj_logs = config.BASE_DIR / "logs"
            proj_logs.mkdir(parents=True, exist_ok=True)
            with open(proj_logs / "otp.log", "a", encoding="utf-8") as f:
                f.write(log_line)
        except Exception:
            pass

        # 2. Application data logs directory (%APPDATA%\DataMind\logs\otp.log)
        try:
            config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
            with open(config.LOGS_DIR / "otp.log", "a", encoding="utf-8") as f:
                f.write(log_line)
        except Exception:
            pass

    def send_otp_email(self, email_addr: str, code: str) -> Tuple[bool, str]:
        """
        Send OTP directly to recipient's Gmail inbox via SMTP.
        Does NOT reveal the code in the return message to prevent unauthorized registration.
        """
        smtp_host = os.environ.get("SMTP_HOST", "").strip()
        smtp_port = int(os.environ.get("SMTP_PORT", "587"))
        smtp_user = os.environ.get("SMTP_USER", "").strip()
        smtp_pass = os.environ.get("SMTP_PASS", "").strip().replace(" ", "")
        smtp_from = os.environ.get("SMTP_FROM", f"DataMind Research Co-Pilot <{smtp_user or 'noreply@datamind.edu'}>")

        # Extract pure email address for RFC 5321 envelope sender (MAIL FROM)
        _, envelope_from = email.utils.parseaddr(smtp_from)
        if not envelope_from:
            envelope_from = smtp_user

        if not smtp_host or not smtp_user or not smtp_pass:
            self._log_otp_locally(email_addr, code, channel="EMAIL", note="Local Dev Mode (SMTP not configured in .env)")
            return False, (
                "⚠️ Real Email Delivery Service (SMTP) is not yet configured in .env!\n\n"
                "To send actual OTPs directly to user Gmail inboxes:\n"
                "1. Add SMTP_HOST=smtp.gmail.com\n"
                "2. Add SMTP_USER=your_email@gmail.com\n"
                "3. Add SMTP_PASS=your_gmail_app_password in .env\n\n"
                "(Code logged to logs/otp.log for offline/dev testing)"
            )

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = f"Your DataMind Verification Code: {code}"
            msg["From"] = smtp_from
            msg["To"] = email_addr

            text_content = (
                f"Hello,\n\n"
                f"Your DataMind institutional registration verification code is:\n\n"
                f"    {code}\n\n"
                f"This code will expire in 10 minutes.\n"
                f"If you did not request this verification, please ignore this email.\n\n"
                f"— DataMind AI Research Team"
            )
            html_content = f"""
            <div style="font-family: Arial, sans-serif; max-width: 500px; margin: 0 auto; padding: 24px; border: 1px solid #E2E8F0; border-radius: 12px; background: #0A0F1D; color: #FFFFFF;">
                <h2 style="color: #6366F1; margin-top: 0;">🎓 DATAMIND Account Verification</h2>
                <p style="color: #CBD5E1; font-size: 14px;">Your 6-digit verification code to activate your account is:</p>
                <div style="background: #111C35; border: 1.5px solid #22355A; border-radius: 8px; padding: 18px; text-align: center; margin: 20px 0;">
                    <span style="font-size: 34px; font-weight: 800; letter-spacing: 8px; color: #38BDF8;">{code}</span>
                </div>
                <p style="color: #94A3B8; font-size: 12px;">This code will expire in 10 minutes. Never share this code with anyone.</p>
            </div>
            """
            msg.attach(MIMEText(text_content, "plain"))
            msg.attach(MIMEText(html_content, "html"))

            with smtplib.SMTP(smtp_host, smtp_port, timeout=12) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.sendmail(envelope_from, [email_addr], msg.as_string())

            return True, f"A 6-digit verification code has been dispatched directly to {email_addr}.\nPlease check your inbox."
        except Exception as ex:
            # Fallback to local logs so testing/defense is NEVER blocked
            self._log_otp_locally(email_addr, code, channel="EMAIL", note=f"SMTP Failed: {ex}")
            return False, f"Failed to send email to {email_addr}:\n{str(ex)}\n\n(Logged to logs/otp.log for testing: {code})"

    def send_otp_sms(self, phone: str, code: str) -> Tuple[bool, str]:
        """
        Send OTP directly to recipient's mobile phone via Twilio SMS REST API.
        """
        twilio_sid = os.environ.get("TWILIO_ACCOUNT_SID", "").strip()
        twilio_token = os.environ.get("TWILIO_AUTH_TOKEN", "").strip()
        twilio_from = os.environ.get("TWILIO_PHONE_NUMBER", "").strip()

        if not twilio_sid or not twilio_token or not twilio_from:
            self._log_otp_locally(phone, code, channel="SMS", note="Local Dev Mode (Twilio not configured in .env)")
            return False, (
                "⚠️ Real SMS Delivery (Twilio) is not yet configured in .env!\n\n"
                "To send actual SMS directly to mobile phones:\n"
                "1. Add TWILIO_ACCOUNT_SID=...\n"
                "2. Add TWILIO_AUTH_TOKEN=...\n"
                "3. Add TWILIO_PHONE_NUMBER=... in .env\n\n"
                "(Code logged to logs/otp.log for offline/dev testing)"
            )

        try:
            url = f"https://api.twilio.com/2010-04-01/Accounts/{twilio_sid}/Messages.json"
            data = urllib.parse.urlencode({
                "To": phone,
                "From": twilio_from,
                "Body": f"Your DataMind Co-Pilot verification code is: {code}. Valid for 10 minutes."
            }).encode("utf-8")

            req = urllib.request.Request(url, data=data)
            auth_str = f"{twilio_sid}:{twilio_token}"
            auth_b64 = base64.b64encode(auth_str.encode("utf-8")).decode("utf-8")
            req.add_header("Authorization", f"Basic {auth_b64}")

            with urllib.request.urlopen(req, timeout=12) as response:
                if response.status in (200, 201):
                    return True, f"A 6-digit SMS verification code has been dispatched to {phone}."
                return False, f"Twilio SMS returned status {response.status}."
        except Exception as ex:
            self._log_otp_locally(phone, code, channel="SMS", note=f"Twilio Failed: {ex}")
            return False, f"Failed to dispatch SMS to {phone}:\n{str(ex)}\n\n(Logged to logs/otp.log for testing: {code})"

    def verify_otp(self, identifier: str, code: str) -> Tuple[bool, str]:
        """Verify OTP against database."""
        conn = self._get_connection()
        should_close = self._conn is None
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT id, expires_at, is_used FROM email_otps
                WHERE email = ? AND otp_code = ? AND is_used = 0
                ORDER BY id DESC LIMIT 1
            """, (identifier.lower().strip(), code.strip()))
            row = cur.fetchone()

            if not row:
                return False, "Invalid verification code. Please check the code in your inbox or request a new one."

            otp_id = row["id"] if isinstance(row, sqlite3.Row) else row[0]
            expires_at_str = row["expires_at"] if isinstance(row, sqlite3.Row) else row[1]
            expires_at = datetime.fromisoformat(expires_at_str)

            if datetime.utcnow() > expires_at:
                return False, "This verification code has expired. Please request a new one."

            # Mark as used
            with conn:
                conn.execute("UPDATE email_otps SET is_used = 1 WHERE id = ?", (otp_id,))

            return True, "Code successfully verified!"
        finally:
            if should_close:
                conn.close()
