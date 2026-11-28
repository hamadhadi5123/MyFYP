"""
Database connection and lifecycle management for SQLite.
Ensures foreign keys are strictly enforced and connections are safely handled.
"""

import sqlite3
from pathlib import Path
from typing import Optional, Union
import config
from database.schema import initialize_schema


def get_db_connection(db_path: Optional[Union[str, Path]] = None) -> sqlite3.Connection:
    """
    Establish and return a configured SQLite connection.
    Enforces foreign key constraints, busy timeout, WAL mode, and dictionary-like row access.
    """
    if db_path is None:
        db_path = config.DATABASE_PATH

    is_memory = str(db_path) == ":memory:"

    # Ensure parent directory exists if using a physical file path
    if not is_memory:
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path), timeout=30.0)
    conn.row_factory = sqlite3.Row
    # Strictly enforce foreign key integrity and prevent locking collisions
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 30000;")
    if not is_memory:
        try:
            conn.execute("PRAGMA journal_mode = WAL;")
        except Exception:
            pass
    return conn


def get_connection(db_path: Optional[Union[str, Path]] = None) -> sqlite3.Connection:
    """Alias for get_db_connection."""
    return get_db_connection(db_path)


def init_db(db_path: Optional[Union[str, Path]] = None) -> None:
    """
    Initialize all database tables and indexes safely.
    Does not drop existing tables or delete existing user data.
    """
    conn = get_db_connection(db_path)
    try:
        initialize_schema(conn)
    finally:
        conn.close()
