"""
Authentication service for DataMind.
Implements PBKDF2-HMAC-SHA256 with 600,000 iterations and unique random salts.
"""

import hashlib
import hmac
import secrets
from typing import Tuple, Optional, Dict, Any
import sqlite3

from core.validators import validate_full_name, validate_email, validate_password, validate_password_match
from database.repositories import UserRepository
from database.connection import get_db_connection


PBKDF2_ITERATIONS = 600_000
KEY_LENGTH = 32
SALT_LENGTH = 32


def hash_password(password: str, salt_bytes: Optional[bytes] = None) -> Tuple[str, str]:
    if salt_bytes is None:
        salt_bytes = secrets.token_bytes(SALT_LENGTH)
    key = hashlib.pbkdf2_hmac(
        hash_name="sha256",
        password=password.encode("utf-8"),
        salt=salt_bytes,
        iterations=PBKDF2_ITERATIONS,
        dklen=KEY_LENGTH
    )
    return key.hex(), salt_bytes.hex()


def verify_password(password: str, stored_hash_hex: str, stored_salt_hex: str) -> bool:
    try:
        salt_bytes = bytes.fromhex(stored_salt_hex)
        key = hashlib.pbkdf2_hmac(
            hash_name="sha256",
            password=password.encode("utf-8"),
            salt=salt_bytes,
            iterations=PBKDF2_ITERATIONS,
            dklen=KEY_LENGTH
        )
        return hmac.compare_digest(key.hex(), stored_hash_hex)
    except Exception:
        return False


def register_user(
    full_name: str,
    email: str,
    password: str,
    confirm_password: str,
    db_conn: Optional[sqlite3.Connection] = None
) -> Tuple[bool, str, Optional[int]]:
    ok, err = validate_full_name(full_name)
    if not ok:
        return False, err, None
    ok, err = validate_email(email)
    if not ok:
        return False, err, None
    ok, err = validate_password(password)
    if not ok:
        return False, err, None
    ok, err = validate_password_match(password, confirm_password)
    if not ok:
        return False, err, None

    conn = db_conn if db_conn is not None else get_db_connection()
    close_after = (db_conn is None)
    try:
        repo = UserRepository(conn)
        existing = repo.get_by_email(email)
        if existing:
            return False, "An account with this email address already exists.", None

        pw_hash, pw_salt = hash_password(password)
        user_id = repo.create(full_name=full_name, email=email, password_hash=pw_hash, password_salt=pw_salt)

        # Create default user settings safely
        try:
            with conn:
                conn.execute(
                    "INSERT OR IGNORE INTO user_settings (user_id, theme, autonomy_level, default_autonomy_level, autonomy_mode) VALUES (?, 'dark', 2, 2, 'adaptive')",
                    (user_id,)
                )
        except Exception:
            try:
                with conn:
                    conn.execute(
                        "INSERT OR IGNORE INTO user_settings (user_id, theme, autonomy_level) VALUES (?, 'dark', 2)",
                        (user_id,)
                    )
            except Exception:
                pass

        # Initialize learner states for all skills for new user
        try:
            from learner.learner_model import LearnerModel
            LearnerModel(conn).initialize_skills_for_user(user_id)
        except Exception:
            pass

        return True, "Account created successfully! You can now log in.", user_id
    except sqlite3.IntegrityError:
        return False, "An account with this email address already exists.", None
    except Exception as ex:
        return False, f"Registration error: {str(ex)}", None
    finally:
        if close_after:
            conn.close()


def authenticate_user(
    email: str,
    password: str,
    db_conn: Optional[sqlite3.Connection] = None
) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    conn = db_conn if db_conn is not None else get_db_connection()
    close_after = (db_conn is None)
    try:
        repo = UserRepository(conn)
        user = repo.get_by_email(email)
        if not user:
            return False, "Invalid email or password.", None

        stored_hash = user["password_hash"]
        stored_salt = user.get("password_salt") or ""
        if not stored_salt and ":" in stored_hash:
            stored_hash, stored_salt = stored_hash.split(":", 1)

        if not verify_password(password, stored_hash, stored_salt):
            return False, "Invalid email or password.", None

        # Auto-heal / ensure user settings and learner states exist on login
        try:
            with conn:
                conn.execute(
                    "INSERT OR IGNORE INTO user_settings (user_id, theme, autonomy_level, default_autonomy_level, autonomy_mode) VALUES (?, 'dark', 2, 2, 'adaptive')",
                    (user["id"],)
                )
            from learner.learner_model import LearnerModel
            LearnerModel(conn).initialize_skills_for_user(user["id"])
        except Exception:
            pass

        user_dict = {
            "id": user["id"],
            "full_name": user["full_name"],
            "email": user["email"]
        }
        return True, "Login successful.", user_dict
    except Exception as ex:
        return False, f"Authentication error: {str(ex)}", None
    finally:
        if close_after:
            conn.close()


def authenticate_or_register_google_user(
    email: str,
    full_name: Optional[str] = None,
    db_conn: Optional[sqlite3.Connection] = None
) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """
    Authenticate an existing user or automatically provision a new user via Google.
    Creates an account with a cryptographically secure random password if new,
    provisions default user settings, initializes learner model skills,
    and returns a user session dictionary.
    """
    clean_email = (email or "").strip().lower()
    ok, err = validate_email(clean_email)
    if not ok:
        return False, err or "Invalid Google email address.", None

    clean_name = (full_name or "").strip()
    if not clean_name:
        clean_name = clean_email.split("@")[0].replace(".", " ").replace("_", " ").title()

    conn = db_conn if db_conn is not None else get_db_connection()
    close_after = (db_conn is None)
    try:
        repo = UserRepository(conn)
        user = repo.get_by_email(clean_email)
        if not user:
            # Create user with a secure random PBKDF2 hash & salt
            rand_pass = secrets.token_urlsafe(32)
            pw_hash, pw_salt = hash_password(rand_pass)
            user_id = repo.create(
                full_name=clean_name,
                email=clean_email,
                password_hash=pw_hash,
                password_salt=pw_salt
            )
            user = repo.get_by_id(user_id)

        # Auto-heal / ensure user settings and learner states exist
        try:
            with conn:
                conn.execute(
                    "INSERT OR IGNORE INTO user_settings (user_id, theme, autonomy_level, default_autonomy_level, autonomy_mode) VALUES (?, 'dark', 2, 2, 'adaptive')",
                    (user["id"],)
                )
            from learner.learner_model import LearnerModel
            LearnerModel(conn).initialize_skills_for_user(user["id"])
        except Exception:
            pass

        user_dict = {
            "id": user["id"],
            "full_name": user["full_name"],
            "email": user["email"]
        }
        return True, "Google authentication successful.", user_dict
    except Exception as ex:
        return False, f"Google authentication error: {str(ex)}", None
    finally:
        if close_after:
            conn.close()

