"""
Repository for User persistence operations in SQLite.
Uses parameterized queries to prevent SQL injection.
"""

import sqlite3
from typing import Optional, Dict, Any


class UserRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def create_user(
        self,
        full_name: str,
        email: str,
        password_hash: str,
        password_salt: str,
        is_active: int = 1
    ) -> int:
        """
        Insert a new user record. Returns the generated user ID.
        Raises sqlite3.IntegrityError if email already exists.
        """
        query = """
            INSERT INTO users (full_name, email, password_hash, password_salt, is_active)
            VALUES (?, ?, ?, ?, ?)
        """
        with self.conn:
            cursor = self.conn.cursor()
            cursor.execute(query, (full_name.strip(), email.strip().lower(), password_hash, password_salt, is_active))
            return cursor.lastrowid

    def get_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Retrieve user record by email (case-insensitive)."""
        query = "SELECT * FROM users WHERE email = ? COLLATE NOCASE"
        cursor = self.conn.cursor()
        cursor.execute(query, (email.strip().lower(),))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Retrieve user record by ID."""
        query = "SELECT * FROM users WHERE id = ?"
        cursor = self.conn.cursor()
        cursor.execute(query, (user_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def email_exists(self, email: str) -> bool:
        """Check if an email is already registered."""
        query = "SELECT 1 FROM users WHERE email = ? COLLATE NOCASE LIMIT 1"
        cursor = self.conn.cursor()
        cursor.execute(query, (email.strip().lower(),))
        return cursor.fetchone() is not None

    def update_name(self, user_id: int, full_name: str) -> bool:
        """Update full name for user."""
        query = """
            UPDATE users
            SET full_name = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """
        with self.conn:
            cursor = self.conn.cursor()
            cursor.execute(query, (full_name.strip(), user_id))
            return cursor.rowcount > 0

    def update_name_by_email(self, email: str, full_name: str) -> bool:
        """Update full name for user by email address."""
        query = """
            UPDATE users
            SET full_name = ?, updated_at = CURRENT_TIMESTAMP
            WHERE email = ? COLLATE NOCASE
        """
        with self.conn:
            cursor = self.conn.cursor()
            cursor.execute(query, (full_name.strip(), email.strip().lower()))
            return cursor.rowcount > 0

    create = create_user

    def update_password(self, email: str, password_hash: str, password_salt: str) -> bool:
        """Update password hash and salt for user by email."""
        query = """
            UPDATE users
            SET password_hash = ?, password_salt = ?, updated_at = CURRENT_TIMESTAMP
            WHERE email = ? COLLATE NOCASE
        """
        with self.conn:
            cursor = self.conn.cursor()
            cursor.execute(query, (password_hash, password_salt, email.strip().lower()))
            return cursor.rowcount > 0
