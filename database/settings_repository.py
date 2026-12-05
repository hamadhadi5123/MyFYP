"""
Repository for User Settings persistence operations.
Supports theme and Autonomy Dial preference persistence.
"""

import sqlite3
from typing import Optional, Dict, Any
import config


class SettingsRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def create_default_settings(
        self,
        user_id: int,
        theme: Optional[str] = None,
        autonomy_level: int = 2
    ) -> int:
        """Create initial default settings row for a newly registered user."""
        resolved_theme = (theme or config.DEFAULT_THEME).lower()
        query = """
            INSERT INTO user_settings (user_id, theme, autonomy_level, default_autonomy_level, autonomy_mode)
            VALUES (?, ?, ?, ?, 'adaptive')
            ON CONFLICT(user_id) DO NOTHING
        """
        with self.conn:
            cursor = self.conn.cursor()
            cursor.execute(query, (user_id, resolved_theme, autonomy_level, autonomy_level))
            return cursor.lastrowid

    def get_by_user_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Retrieve settings record for a given user ID."""
        query = "SELECT * FROM user_settings WHERE user_id = ?"
        cursor = self.conn.cursor()
        cursor.execute(query, (user_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def update_theme(self, user_id: int, theme: str) -> bool:
        """Update UI theme ('dark' or 'light')."""
        normalized_theme = theme.lower().strip()
        if normalized_theme not in ("dark", "light"):
            raise ValueError(f"Invalid theme: {theme}. Must be 'dark' or 'light'.")

        query = """
            INSERT INTO user_settings (user_id, theme, autonomy_level)
            VALUES (?, ?, 2)
            ON CONFLICT(user_id) DO UPDATE SET
                theme = excluded.theme,
                updated_at = CURRENT_TIMESTAMP
        """
        with self.conn:
            cursor = self.conn.cursor()
            cursor.execute(query, (user_id, normalized_theme))
            return cursor.rowcount > 0

    def update_autonomy_level(self, user_id: int, autonomy_level: int) -> bool:
        """Update default Autonomy Dial level (0, 1, 2, 3, or 4)."""
        if autonomy_level not in (0, 1, 2, 3, 4):
            raise ValueError(f"Invalid autonomy level: {autonomy_level}. Must be between 0 and 4.")

        query = """
            INSERT INTO user_settings (user_id, theme, autonomy_level)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                autonomy_level = excluded.autonomy_level,
                updated_at = CURRENT_TIMESTAMP
        """
        with self.conn:
            cursor = self.conn.cursor()
            cursor.execute(query, (user_id, config.DEFAULT_THEME, autonomy_level))
            return cursor.rowcount > 0
