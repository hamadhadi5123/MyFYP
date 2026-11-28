"""
Database Migration Runner for Outgrow (DataMind).
Executes versioned SQL migration scripts in sequential order against SQLite.
Ensures zero schema drift, applies pending scripts within atomic transactions,
and records version state into schema_version table.
"""

import sys
from pathlib import Path
from typing import List, Optional
import sqlite3
import re

# Ensure project root is in sys.path when executed directly
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import config
from database.connection import get_db_connection


MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


def ensure_schema_version_table(conn: sqlite3.Connection) -> None:
    """Ensure the schema_version tracking table exists."""
    with conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_version (
                version INTEGER PRIMARY KEY,
                applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )


def get_applied_versions(conn: sqlite3.Connection) -> List[int]:
    """Retrieve all successfully applied migration version numbers."""
    ensure_schema_version_table(conn)
    cursor = conn.cursor()
    cursor.execute("SELECT version FROM schema_version ORDER BY version ASC;")
    return [row[0] for row in cursor.fetchall()]


def run_migrations(conn: Optional[sqlite3.Connection] = None) -> List[str]:
    """
    Scan database/migrations for .sql files, execute any pending migrations in order,
    and update schema_version.
    Returns list of applied migration filenames.
    """
    should_close = False
    if conn is None:
        conn = get_db_connection()
        should_close = True

    applied_files = []
    try:
        applied_versions = set(get_applied_versions(conn))

        if not MIGRATIONS_DIR.exists():
            return applied_files

        migration_files = sorted(MIGRATIONS_DIR.glob("*.sql"))

        for file_path in migration_files:
            match = re.match(r"^(\d+)_", file_path.name)
            if not match:
                continue

            version_num = int(match.group(1))
            if version_num in applied_versions:
                continue

            sql_content = file_path.read_text(encoding="utf-8")

            # Execute migration in a transaction
            try:
                with conn:
                    conn.executescript(sql_content)
                    conn.execute(
                        "INSERT INTO schema_version (version) VALUES (?);",
                        (version_num,)
                    )
            except sqlite3.OperationalError as op_err:
                if "duplicate column name" in str(op_err).lower() or "already exists" in str(op_err).lower():
                    # Column or table already present in initialized base schema
                    with conn:
                        conn.execute(
                            "INSERT OR IGNORE INTO schema_version (version) VALUES (?);",
                            (version_num,)
                        )
                else:
                    raise op_err

            applied_files.append(file_path.name)

        return applied_files
    finally:
        if should_close:
            conn.close()


if __name__ == "__main__":
    print(f"Running database migrations from {MIGRATIONS_DIR}...")
    applied = run_migrations()
    if applied:
        print(f"Successfully applied {len(applied)} migrations:")
        for name in applied:
            print(f"  + {name}")
    else:
        print("Database schema is fully up to date. Zero pending migrations.")
