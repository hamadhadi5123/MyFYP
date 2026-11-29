"""
Unit tests for Role-Based Access Control (RBAC) and Single-Admin Policy in DataMind.
Tests:
- Single Admin Policy (muhammadhamadasghar@gmail.com)
- Default Student Role on public registration
- Superadmin immunity from demotion
- Admin-delegated Instructor promotion and demotion
- Multi-Tenant UI navigation isolation
"""

import pytest
from database.connection import get_db_connection
from database.user_repository import UserRepository
from services.policy import AccessPolicy, Role, Permission, SUPERADMIN_EMAIL
from services.app_service import AppService


@pytest.fixture
def test_db():
    conn = get_db_connection(":memory:")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            password_salt TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student',
            study_arm TEXT NOT NULL DEFAULT 'treatment',
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    yield conn
    conn.close()


def test_single_admin_policy():
    assert SUPERADMIN_EMAIL == "muhammadhamadasghar@gmail.com"
    assert AccessPolicy.is_superadmin("muhammadhamadasghar@gmail.com") is True
    assert AccessPolicy.is_superadmin("MUHAMMADHAMADASGHAR@GMAIL.COM") is True
    assert AccessPolicy.is_superadmin("student@datamind.edu") is False
    assert AccessPolicy.is_superadmin("other_admin@datamind.edu") is False


def test_user_creation_roles(test_db):
    repo = UserRepository(test_db)

    # 1. Normal user creation -> always student
    uid_student = repo.create_user("Normal Student", "student1@gmail.com", "hash", "salt")
    u_student = repo.get_by_id(uid_student)
    assert u_student["role"] == "student"

    # 2. Superadmin creation -> assigned admin
    uid_admin = repo.create_user("Muhammad Hamad Asghar", "muhammadhamadasghar@gmail.com", "hash", "salt")
    u_admin = repo.get_by_id(uid_admin)
    assert u_admin["role"] == "admin"


def test_admin_promotes_instructor(test_db):
    repo = UserRepository(test_db)
    uid_student = repo.create_user("Faculty Member", "teacher@riphah.edu.pk", "hash", "salt")
    assert repo.get_by_id(uid_student)["role"] == "student"

    # Promote to instructor
    ok = repo.update_role(uid_student, "instructor")
    assert ok is True
    assert repo.get_by_id(uid_student)["role"] == "instructor"

    # Demote back to student
    ok2 = repo.update_role(uid_student, "student")
    assert ok2 is True
    assert repo.get_by_id(uid_student)["role"] == "student"


def test_superadmin_immunity_and_no_unauthorized_admins(test_db):
    repo = UserRepository(test_db)
    uid_admin = repo.create_user("Muhammad Hamad Asghar", "muhammadhamadasghar@gmail.com", "hash", "salt")
    uid_student = repo.create_user("Student", "student@gmail.com", "hash", "salt")

    # Superadmin cannot be demoted
    ok_demote = repo.update_role(uid_admin, "student")
    assert ok_demote is False
    assert repo.get_by_id(uid_admin)["role"] == "admin"

    # Another user cannot be promoted to admin
    ok_promote_admin = repo.update_role(uid_student, "admin")
    assert ok_promote_admin is False
    assert repo.get_by_id(uid_student)["role"] == "student"


def test_app_service_rbac_authorization(test_db):
    svc = AppService()

    # Normal user cannot get all users or modify roles
    svc.session.login({
        "id": 99,
        "full_name": "Normal Student",
        "email": "student@gmail.com",
        "role": "student",
        "study_arm": "treatment"
    })
    assert svc.get_current_user()["role"] == "student"
    assert svc.get_all_users() == []
    ok, msg = svc.update_user_role(1, "instructor")
    assert ok is False
    assert "Unauthorized" in msg

    # Superadmin login
    svc.session.login({
        "id": 9,
        "full_name": "Muhammad Hamad Asghar",
        "email": "muhammadhamadasghar@gmail.com",
        "role": "admin",
        "study_arm": "treatment"
    })
    assert svc.get_current_user()["role"] == "admin"


def test_instructor_cohort_analytics(test_db):
    repo = UserRepository(test_db)
    repo.create_user("Student One", "s1@test.com", "h", "s")
    repo.create_user("Student Two", "s2@test.com", "h", "s")

    svc = AppService(db_path=":memory:")
    svc._mem_conn = test_db

    analytics = svc.get_instructor_cohort_analytics()
    assert analytics["total_students"] >= 2
    assert "skills_breakdown" in analytics
    assert len(analytics["skills_breakdown"]) == 6
    assert "student_roster" in analytics
