"""
SQLite database schema definition and migration logic for DataMind.
Unified, canonical schema containing all research and application tables.
"""

import sqlite3
from pathlib import Path

CURRENT_SCHEMA_VERSION = 3


def get_canonical_schema_sql() -> str:
    """Read the canonical schema from schema.sql."""
    schema_path = Path(__file__).parent / "schema.sql"
    if schema_path.exists():
        with open(schema_path, "r", encoding="utf-8") as f:
            return f.read()
    raise FileNotFoundError(f"Canonical schema not found at {schema_path}")


def run_column_migrations(conn: sqlite3.Connection) -> None:
    """
    Ensure all expected columns exist in case of an older database file.
    Safely executes ALTER TABLE ADD COLUMN statements.
    """
    cursor = conn.cursor()

    # 1. users: check password_salt
    try:
        cursor.execute("PRAGMA table_info(users);")
        user_cols = {row[1] for row in cursor.fetchall()}
        if "password_salt" not in user_cols:
            cursor.execute("ALTER TABLE users ADD COLUMN password_salt TEXT NOT NULL DEFAULT '';")
        if "username" not in user_cols:
            cursor.execute("ALTER TABLE users ADD COLUMN username TEXT DEFAULT NULL;")
        if "study_arm" not in user_cols:
            cursor.execute("ALTER TABLE users ADD COLUMN study_arm TEXT NOT NULL DEFAULT 'treatment';")
        if "role" not in user_cols:
            cursor.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'student';")
        if "updated_at" not in user_cols:
            cursor.execute("ALTER TABLE users ADD COLUMN updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP;")
    except Exception:
        pass

    # 2. datasets: check name, original_filename, filename
    try:
        cursor.execute("PRAGMA table_info(datasets);")
        ds_cols = {row[1] for row in cursor.fetchall()}
        if "name" not in ds_cols:
            cursor.execute("ALTER TABLE datasets ADD COLUMN name TEXT NOT NULL DEFAULT '';")
        if "original_filename" not in ds_cols:
            cursor.execute("ALTER TABLE datasets ADD COLUMN original_filename TEXT NOT NULL DEFAULT '';")
        if "filename" not in ds_cols:
            cursor.execute("ALTER TABLE datasets ADD COLUMN filename TEXT NOT NULL DEFAULT '';")
        if "file_size" not in ds_cols:
            cursor.execute("ALTER TABLE datasets ADD COLUMN file_size INTEGER NOT NULL DEFAULT 0;")
        if "uploaded_at" not in ds_cols:
            cursor.execute("ALTER TABLE datasets ADD COLUMN uploaded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP;")
    except Exception:
        pass

    # 3. attempts: check evidence_type, confidence_error, brier_score, task_difficulty
    try:
        cursor.execute("PRAGMA table_info(attempts);")
        attempt_cols = {row[1] for row in cursor.fetchall()}
        if "evidence_type" not in attempt_cols:
            cursor.execute("ALTER TABLE attempts ADD COLUMN evidence_type TEXT NOT NULL DEFAULT 'independent_attempt';")
        if "student_confidence" not in attempt_cols:
            cursor.execute("ALTER TABLE attempts ADD COLUMN student_confidence INTEGER DEFAULT 3;")
        if "confidence_error" not in attempt_cols:
            cursor.execute("ALTER TABLE attempts ADD COLUMN confidence_error REAL DEFAULT 0.0;")
        if "brier_score" not in attempt_cols:
            cursor.execute("ALTER TABLE attempts ADD COLUMN brier_score REAL DEFAULT 0.0;")
        if "task_difficulty" not in attempt_cols:
            cursor.execute("ALTER TABLE attempts ADD COLUMN task_difficulty INTEGER DEFAULT 1;")
    except Exception:
        pass

    # 4. user_settings: check default_autonomy_level and autonomy_level
    try:
        cursor.execute("PRAGMA table_info(user_settings);")
        setting_cols = {row[1] for row in cursor.fetchall()}
        if "default_autonomy_level" not in setting_cols:
            cursor.execute("ALTER TABLE user_settings ADD COLUMN default_autonomy_level INTEGER NOT NULL DEFAULT 2;")
        if "autonomy_level" not in setting_cols:
            cursor.execute("ALTER TABLE user_settings ADD COLUMN autonomy_level INTEGER NOT NULL DEFAULT 2;")
        if "autonomy_mode" not in setting_cols:
            cursor.execute("ALTER TABLE user_settings ADD COLUMN autonomy_mode TEXT NOT NULL DEFAULT 'adaptive';")
    except Exception:
        pass

    # 5. messages: check autonomy_level
    try:
        cursor.execute("PRAGMA table_info(messages);")
        msg_cols = {row[1] for row in cursor.fetchall()}
        if "autonomy_level" not in msg_cols:
            cursor.execute("ALTER TABLE messages ADD COLUMN autonomy_level INTEGER NOT NULL DEFAULT 2;")
    except Exception:
        pass

    # 6. conversations: check autonomy_level
    try:
        cursor.execute("PRAGMA table_info(conversations);")
        conv_cols = {row[1] for row in cursor.fetchall()}
        if "autonomy_level" not in conv_cols:
            cursor.execute("ALTER TABLE conversations ADD COLUMN autonomy_level INTEGER NOT NULL DEFAULT 2;")
    except Exception:
        pass


def initialize_schema(conn: sqlite3.Connection) -> None:
    """
    Execute DDL to create tables and indexes without destroying existing data.
    Runs column migrations and records current schema version.
    """
    sql = get_canonical_schema_sql()
    # executescript handles transactions internally; do not nest in with conn:
    conn.executescript(sql)
    run_column_migrations(conn)
    with conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT OR REPLACE INTO schema_version (version, applied_at) VALUES (?, CURRENT_TIMESTAMP);",
            (CURRENT_SCHEMA_VERSION,)
        )
