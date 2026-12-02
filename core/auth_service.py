"""
Authentication and security service for DataMind.
Implements PBKDF2-HMAC-SHA256 password hashing with 600,000 iterations
and 32-byte cryptographically secure salts.
"""

import hashlib
import hmac
import secrets
from typing import Tuple, Optional, Dict, Any
import sqlite3

from core.validators import (
    validate_full_name,
    validate_email,
    validate_password,
    validate_password_match
)
from database.connection import get_db_connection
from database.user_repository import UserRepository
from database.settings_repository import SettingsRepository
from core.session import get_session
import config


class AuthService:
    def __init__(self, db_conn: Optional[sqlite3.Connection] = None):
        self.conn = db_conn

    def _get_connection(self) -> sqlite3.Connection:
        if self.conn is not None:
            return self.conn
        return get_db_connection()

    @staticmethod
    def hash_password(password: str, salt_bytes: Optional[bytes] = None) -> Tuple[str, str]:
        """
        Derive a key using PBKDF2-HMAC-SHA256 with 600,000 iterations.
        Returns (hex_hash, hex_salt).
        """
        if salt_bytes is None:
            salt_bytes = secrets.token_bytes(config.SALT_SIZE_BYTES)

        derived_key = hashlib.pbkdf2_hmac(
            hash_name=config.PBKDF2_ALGORITHM,
            password=password.encode("utf-8"),
            salt=salt_bytes,
            iterations=config.PBKDF2_ITERATIONS,
            dklen=config.KEY_LENGTH_BYTES
        )
        return derived_key.hex(), salt_bytes.hex()

    @staticmethod
    def verify_password(password: str, stored_hash_hex: str, stored_salt_hex: str) -> bool:
        """
        Verify password against stored salt and hash using constant-time comparison.
        """
        try:
            salt_bytes = bytes.fromhex(stored_salt_hex)
            computed_key = hashlib.pbkdf2_hmac(
                hash_name=config.PBKDF2_ALGORITHM,
                password=password.encode("utf-8"),
                salt=salt_bytes,
                iterations=config.PBKDF2_ITERATIONS,
                dklen=config.KEY_LENGTH_BYTES
            )
            return hmac.compare_digest(computed_key.hex(), stored_hash_hex)
        except (ValueError, TypeError):
            return False

    def register(
        self,
        full_name: str,
        email: str,
        password: str,
        confirm_password: str
    ) -> Tuple[bool, str, Optional[int]]:
        """
        Validate inputs, check duplicates, create user, and initialize default settings.
        Returns (success, message, new_user_id).
        """
        # 1. Validation
        valid_name, err = validate_full_name(full_name)
        if not valid_name:
            return False, err, None

        valid_email, err = validate_email(email)
        if not valid_email:
            return False, err, None

        valid_pass, err = validate_password(password)
        if not valid_pass:
            return False, err, None

        match_pass, err = validate_password_match(password, confirm_password)
        if not match_pass:
            return False, err, None

        conn = self._get_connection()
        should_close = self.conn is None
        try:
            user_repo = UserRepository(conn)
            settings_repo = SettingsRepository(conn)

            # 2. Duplicate email check
            if user_repo.email_exists(email):
                return False, "An account with this email address already exists.", None

            # 3. Hash password
            password_hash, password_salt = self.hash_password(password)

            # 4. Save to database in a transaction
            user_id = user_repo.create_user(
                full_name=full_name,
                email=email,
                password_hash=password_hash,
                password_salt=password_salt
            )

            # 5. Create default user preferences
            settings_repo.create_default_settings(
                user_id=user_id,
                theme=config.DEFAULT_THEME,
                autonomy_level=config.DEFAULT_AUTONOMY_LEVEL
            )

            return True, "Account created successfully! You can now log in.", user_id
        except sqlite3.IntegrityError:
            return False, "An account with this email address already exists.", None
        except Exception as ex:
            return False, f"Registration failed due to a database error: {str(ex)}", None
        finally:
            if should_close:
                conn.close()

    def admin_create_instructor(
        self,
        full_name: str,
        email: str,
        password: str,
    ) -> Tuple[bool, str, Optional[int]]:
        """
        Directly provision a Faculty/Instructor account by System Admin (bypasses student self-signup/OTP).
        """
        valid_name, err = validate_full_name(full_name)
        if not valid_name:
            return False, err, None

        valid_email, err = validate_email(email)
        if not valid_email:
            return False, err, None

        valid_pass, err = validate_password(password)
        if not valid_pass:
            return False, err, None

        conn = self._get_connection()
        should_close = self.conn is None
        try:
            user_repo = UserRepository(conn)
            settings_repo = SettingsRepository(conn)

            if user_repo.email_exists(email):
                return False, "An account with this email address already exists.", None

            password_hash, password_salt = self.hash_password(password)
            user_id = user_repo.create_user(
                full_name=full_name,
                email=email,
                password_hash=password_hash,
                password_salt=password_salt,
                role="instructor",
            )
            settings_repo.create_default_settings(
                user_id=user_id,
                theme=config.DEFAULT_THEME,
                autonomy_level=config.DEFAULT_AUTONOMY_LEVEL,
            )
            return True, f"Instructor account for '{full_name.strip()}' registered successfully.", user_id
        except sqlite3.IntegrityError:
            return False, "An account with this email address already exists.", None
        except Exception as ex:
            return False, f"Failed to register instructor: {str(ex)}", None
        finally:
            if should_close:
                conn.close()

    def login(self, email: str, password: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """
        Authenticate user credentials and create active session.
        Uses generic error messages to prevent user enumeration attacks.
        Returns (success, message, user_dict).
        """
        if not email or not email.strip() or not password:
            return False, "Please enter both email and password.", None

        conn = self._get_connection()
        should_close = self.conn is None
        try:
            user_repo = UserRepository(conn)
            user = user_repo.get_by_email(email)

            generic_error = "Invalid email or password."

            if user is None:
                # Still perform dummy PBKDF2 calculation to mitigate timing attacks
                self.hash_password("dummy_password_for_timing")
                return False, generic_error, None

            if not user.get("is_active", 1):
                return False, "This account is inactive. Please contact your instructor.", None

            # Verify password
            is_valid = self.verify_password(
                password=password,
                stored_hash_hex=user["password_hash"],
                stored_salt_hex=user["password_salt"]
            )

            if not is_valid:
                return False, generic_error, None

            # Establish session
            session = get_session()
            session.login(user)

            return True, "Login successful.", user
        except Exception as ex:
            return False, f"Authentication error: {str(ex)}", None
        finally:
            if should_close:
                conn.close()

    authenticate = login

    def authenticate_or_register_google_user(
        self,
        email: str,
        full_name: Optional[str] = None
    ) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """
        Authenticate or auto-provision a user via Google.
        """
        clean_email = (email or "").strip().lower()
        ok, err = validate_email(clean_email)
        if not ok:
            return False, err or "Invalid Google email address.", None

        clean_name = (full_name or "").strip()
        if not clean_name:
            clean_name = clean_email.split("@")[0].replace(".", " ").replace("_", " ").title()

        conn = self._get_connection()
        should_close = self.conn is None
        try:
            user_repo = UserRepository(conn)
            user = user_repo.get_by_email(clean_email)
            if not user:
                random_pass = secrets.token_urlsafe(32)
                pw_hash, pw_salt = self.hash_password(random_pass)
                user_id = user_repo.create_user(
                    full_name=clean_name,
                    email=clean_email,
                    password_hash=pw_hash,
                    password_salt=pw_salt
                )
                user = user_repo.get_by_id(user_id)
            else:
                if clean_name and clean_name != user.get("full_name"):
                    user_repo.update_name(user["id"], clean_name)
                    user = user_repo.get_by_id(user["id"])

            session = get_session()
            session.login(user)
            return True, "Google authentication successful.", user
        except Exception as ex:
            return False, f"Google authentication error: {str(ex)}", None
        finally:
            if should_close:
                conn.close()

    def reset_or_update_password(self, email: str, new_password: str) -> Tuple[bool, str]:
        """Update password for existing user after verified OTP authentication."""
        valid_pass, err = validate_password(new_password)
        if not valid_pass:
            return False, err

        conn = self._get_connection()
        should_close = self.conn is None
        try:
            user_repo = UserRepository(conn)
            if not user_repo.email_exists(email):
                return False, "User account not found."
            password_hash, password_salt = self.hash_password(new_password)
            ok = user_repo.update_password(email, password_hash, password_salt)
            if ok:
                return True, "Password updated successfully."
            return False, "Failed to update password in database."
        finally:
            if should_close:
                conn.close()

    def logout(self) -> None:
        """Clear active user session."""
        session = get_session()
        session.logout()
