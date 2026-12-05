"""
Repository for Dataset metadata management in SQLite.
Enforces strict user isolation across all retrieval and mutation queries.
"""

import sqlite3
from typing import List, Optional, Dict, Any


class DatasetRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def create_dataset(
        self,
        user_id: int,
        name: str,
        original_filename: str,
        stored_path: str,
        file_type: str,
        row_count: int = 0,
        column_count: int = 0
    ) -> int:
        """Insert a new dataset metadata entry."""
        query = """
            INSERT INTO datasets (
                user_id, name, original_filename, stored_path, file_type, row_count, column_count
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        with self.conn:
            cursor = self.conn.cursor()
            cursor.execute(
                query,
                (user_id, name.strip(), original_filename, stored_path, file_type.lower(), row_count, column_count)
            )
            return cursor.lastrowid

    def get_all_for_user(self, user_id: int) -> List[Dict[str, Any]]:
        """Retrieve all datasets owned by the specified user, sorted by most recent."""
        query = """
            SELECT d.*, u.full_name AS owner_name, u.email AS owner_email, u.role AS owner_role
            FROM datasets d
            LEFT JOIN users u ON d.user_id = u.id
            WHERE d.user_id = ?
            ORDER BY d.uploaded_at DESC, d.id DESC
        """
        cursor = self.conn.cursor()
        cursor.execute(query, (user_id,))
        return [dict(row) for row in cursor.fetchall()]

    def get_all_with_owners(self) -> List[Dict[str, Any]]:
        """Retrieve all uploaded datasets across users with owner attribution (Faculty/Admin only)."""
        query = """
            SELECT d.*, u.full_name AS owner_name, u.email AS owner_email, u.role AS owner_role
            FROM datasets d
            LEFT JOIN users u ON d.user_id = u.id
            ORDER BY d.uploaded_at DESC, d.id DESC
        """
        cursor = self.conn.cursor()
        cursor.execute(query)
        return [dict(row) for row in cursor.fetchall()]

    def get_by_id(self, dataset_id: int, user_id: int) -> Optional[Dict[str, Any]]:
        """Retrieve a specific dataset only if owned by the user (strict student isolation)."""
        query = "SELECT * FROM datasets WHERE id = ? AND user_id = ?"
        cursor = self.conn.cursor()
        cursor.execute(query, (dataset_id, user_id))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_by_id_unrestricted(self, dataset_id: int) -> Optional[Dict[str, Any]]:
        """Retrieve a dataset by ID with owner info for authorized Faculty/Admin inspection."""
        query = """
            SELECT d.*, u.full_name AS owner_name, u.email AS owner_email, u.role AS owner_role
            FROM datasets d
            LEFT JOIN users u ON d.user_id = u.id
            WHERE d.id = ?
        """
        cursor = self.conn.cursor()
        cursor.execute(query, (dataset_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def delete_dataset(self, dataset_id: int, user_id: int) -> bool:
        """Delete a dataset metadata entry if owned by user."""
        query = "DELETE FROM datasets WHERE id = ? AND user_id = ?"
        with self.conn:
            cursor = self.conn.cursor()
            cursor.execute(query, (dataset_id, user_id))
            return cursor.rowcount > 0

    def count_for_user(self, user_id: int) -> int:
        """Count total datasets owned by user."""
        query = "SELECT COUNT(*) AS total FROM datasets WHERE user_id = ?"
        cursor = self.conn.cursor()
        cursor.execute(query, (user_id,))
        row = cursor.fetchone()
        return int(row["total"]) if row else 0
