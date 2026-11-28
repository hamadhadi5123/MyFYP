"""
Tests for SQLite schema, tables, foreign keys, and repositories.
Executes against an isolated in-memory database.
"""

import sqlite3
import pytest
from database.connection import get_db_connection
from database.schema import initialize_schema
from database.user_repository import UserRepository
from database.settings_repository import SettingsRepository
from database.dataset_repository import DatasetRepository


@pytest.fixture
def db_conn():
    """Create an isolated in-memory SQLite database with initialized schema."""
    conn = get_db_connection(":memory:")
    initialize_schema(conn)
    yield conn
    conn.close()


def test_schema_creates_all_six_tables(db_conn):
    """Verify that all six required tables are created."""
    cursor = db_conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = {row[0] for row in cursor.fetchall()}

    expected_tables = {
        "schema_version",
        "users",
        "datasets",
        "conversations",
        "messages",
        "learning_progress",
        "user_settings"
    }
    assert expected_tables.issubset(tables), f"Missing tables: {expected_tables - tables}"


def test_foreign_keys_are_enforced(db_conn):
    """Verify that foreign keys are actively enforced by SQLite."""
    cursor = db_conn.cursor()
    cursor.execute("PRAGMA foreign_keys;")
    result = cursor.fetchone()[0]
    assert result == 1, "Foreign keys PRAGMA must be 1 (ON)"

    # Attempt to insert an orphaned dataset referencing non-existent user_id = 9999
    with pytest.raises(sqlite3.IntegrityError):
        db_conn.execute("""
            INSERT INTO datasets (user_id, name, original_filename, stored_path, file_type)
            VALUES (9999, 'Test Dataset', 'test.csv', '/dummy/path', 'csv')
        """)


def test_user_repository_crud(db_conn):
    """Test user creation and lookup by email and ID."""
    repo = UserRepository(db_conn)

    user_id = repo.create_user(
        full_name="Muhammad Hamad Asghar",
        email="hamad@example.com",
        password_hash="fakehashhex",
        password_salt="fakesalthex"
    )
    assert user_id > 0

    # Retrieve by email
    user = repo.get_by_email("hamad@example.com")
    assert user is not None
    assert user["full_name"] == "Muhammad Hamad Asghar"
    assert user["email"] == "hamad@example.com"
    assert user["is_active"] == 1

    # Email uniqueness enforcement
    with pytest.raises(sqlite3.IntegrityError):
        repo.create_user(
            full_name="Duplicate User",
            email="hamad@example.com",
            password_hash="fakehash2",
            password_salt="fakesalt2"
        )


def test_settings_repository_persistence(db_conn):
    """Test user settings persistence and update operations."""
    user_repo = UserRepository(db_conn)
    settings_repo = SettingsRepository(db_conn)

    user_id = user_repo.create_user("Settings Test", "settings@example.com", "hash", "salt")
    settings_repo.create_default_settings(user_id, theme="dark", autonomy_level=2)

    settings = settings_repo.get_by_user_id(user_id)
    assert settings is not None
    assert settings["theme"] == "dark"
    assert settings["autonomy_level"] == 2

    # Update theme to light
    settings_repo.update_theme(user_id, "light")
    updated = settings_repo.get_by_user_id(user_id)
    assert updated["theme"] == "light"

    # Update autonomy level to 3
    settings_repo.update_autonomy_level(user_id, 3)
    updated2 = settings_repo.get_by_user_id(user_id)
    assert updated2["autonomy_level"] == 3


def test_dataset_repository_user_isolation(db_conn):
    """Verify that User A cannot view or delete datasets owned by User B."""
    user_repo = UserRepository(db_conn)
    dataset_repo = DatasetRepository(db_conn)

    user1_id = user_repo.create_user("User One", "user1@example.com", "h1", "s1")
    user2_id = user_repo.create_user("User Two", "user2@example.com", "h2", "s2")

    ds1_id = dataset_repo.create_dataset(
        user_id=user1_id,
        name="User 1 Dataset",
        original_filename="user1.csv",
        stored_path="uploads/user1.csv",
        file_type="csv",
        row_count=100,
        column_count=5
    )

    # User 1 can see it
    assert dataset_repo.get_by_id(ds1_id, user1_id) is not None
    assert len(dataset_repo.get_all_for_user(user1_id)) == 1

    # User 2 CANNOT see User 1's dataset
    assert dataset_repo.get_by_id(ds1_id, user2_id) is None
    assert len(dataset_repo.get_all_for_user(user2_id)) == 0

    # User 2 CANNOT delete User 1's dataset
    deleted = dataset_repo.delete_dataset(ds1_id, user_id=user2_id)
    assert deleted is False
    # Dataset still exists for User 1
    assert dataset_repo.get_by_id(ds1_id, user1_id) is not None
