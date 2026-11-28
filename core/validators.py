"""
Input validation functions for user registration, authentication, and datasets.
Provides clear, actionable error messages for students.
"""

import re
from typing import Tuple

# RFC 5322 compliant simplified email regex
EMAIL_REGEX = re.compile(
    r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
)


def validate_full_name(name: str) -> Tuple[bool, str]:
    """
    Validate that the full name is provided and reasonable.
    Returns (is_valid, error_message).
    """
    if not name or not name.strip():
        return False, "Full name is required."

    cleaned = name.strip()
    if len(cleaned) < 2:
        return False, "Full name must be at least 2 characters long."
    if len(cleaned) > 100:
        return False, "Full name must not exceed 100 characters."

    return True, ""


def validate_email(email: str) -> Tuple[bool, str]:
    """
    Validate email address format.
    Returns (is_valid, error_message).
    """
    if not email or not email.strip():
        return False, "Email address is required."

    cleaned = email.strip()
    if len(cleaned) > 255:
        return False, "Email address is too long."

    if not EMAIL_REGEX.match(cleaned):
        return False, "Please enter a valid email address (e.g., student@university.edu)."

    return True, ""


def validate_password(password: str) -> Tuple[bool, str]:
    """
    Validate password complexity:
    - Minimum 8 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one numeric digit
    Returns (is_valid, error_message).
    """
    if not password:
        return False, "Password is required."

    if len(password) < 8:
        return False, "Password must be at least 8 characters long."

    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter (A-Z)."

    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter (a-z)."

    if not re.search(r"[0-9]", password):
        return False, "Password must contain at least one number (0-9)."

    return True, ""


def validate_password_match(password: str, confirm_password: str) -> Tuple[bool, str]:
    """
    Verify that password and confirmation match exactly.
    Returns (is_valid, error_message).
    """
    if not confirm_password:
        return False, "Please confirm your password."

    if password != confirm_password:
        return False, "Passwords do not match."

    return True, ""
