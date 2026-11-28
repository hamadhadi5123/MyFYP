"""
Enterprise Access Policy and Multi-Tenant RBAC for Outgrow.
Enforces strict role-based access control and tenant isolation:
- Roles: student, instructor, researcher, admin
- Dataset isolation: students may only access their own datasets.
- Research isolation: researchers can export anonymized data but cannot access raw PII.
- Administrative guard: only admins may toggle system study configurations.
"""

from typing import Optional, Dict, Any, List
from enum import Enum


SUPERADMIN_EMAIL = "muhammadhamadasghar@gmail.com"


class Role(str, Enum):
    STUDENT = "student"
    INSTRUCTOR = "instructor"
    RESEARCHER = "researcher"
    ADMIN = "admin"


class Permission(str, Enum):
    DATASET_READ_OWN = "dataset:read_own"
    DATASET_WRITE_OWN = "dataset:write_own"
    DATASET_DELETE_OWN = "dataset:delete_own"
    DATASET_READ_ALL = "dataset:read_all"
    STUDY_EXPORT_ANONYMIZED = "study:export_anonymized"
    STUDY_CONFIG_MODIFY = "study:config_modify"
    TRACES_VIEW = "traces:view"
    LEARNER_VIEW_OWN = "learner:view_own"
    LEARNER_VIEW_ALL = "learner:view_all"
    USER_MANAGEMENT = "user:management"
    USER_ROLE_UPDATE = "user:role_update"


ROLE_PERMISSIONS: Dict[Role, List[Permission]] = {
    Role.STUDENT: [
        Permission.DATASET_READ_OWN,
        Permission.DATASET_WRITE_OWN,
        Permission.DATASET_DELETE_OWN,
        Permission.LEARNER_VIEW_OWN,
    ],
    Role.INSTRUCTOR: [
        Permission.DATASET_READ_OWN,
        Permission.DATASET_WRITE_OWN,
        Permission.DATASET_READ_ALL,
        Permission.LEARNER_VIEW_ALL,
    ],
    Role.RESEARCHER: [
        Permission.DATASET_READ_OWN,
        Permission.STUDY_EXPORT_ANONYMIZED,
        Permission.TRACES_VIEW,
        Permission.LEARNER_VIEW_ALL,
    ],
    Role.ADMIN: [
        Permission.DATASET_READ_OWN,
        Permission.DATASET_WRITE_OWN,
        Permission.DATASET_DELETE_OWN,
        Permission.DATASET_READ_ALL,
        Permission.STUDY_EXPORT_ANONYMIZED,
        Permission.STUDY_CONFIG_MODIFY,
        Permission.TRACES_VIEW,
        Permission.LEARNER_VIEW_OWN,
        Permission.LEARNER_VIEW_ALL,
        Permission.USER_MANAGEMENT,
        Permission.USER_ROLE_UPDATE,
    ],
}


class AccessPolicy:
    """RBAC and Multi-Tenant Isolation Engine."""

    @staticmethod
    def get_role_from_str(role_str: Optional[str]) -> Role:
        if not role_str:
            return Role.STUDENT
        try:
            return Role(role_str.lower())
        except ValueError:
            return Role.STUDENT

    @classmethod
    def has_permission(cls, user_role: str, permission: Permission) -> bool:
        role = cls.get_role_from_str(user_role)
        perms = ROLE_PERMISSIONS.get(role, [])
        return permission in perms

    @classmethod
    def can_access_dataset(cls, user_id: int, user_role: str, dataset_owner_id: int) -> bool:
        """
        Students may only access datasets they personally uploaded.
        Instructors and Admins may access any dataset.
        """
        role = cls.get_role_from_str(user_role)
        if role in (Role.ADMIN, Role.INSTRUCTOR):
            return True
        return user_id == dataset_owner_id

    @classmethod
    def can_modify_study_config(cls, user_role: str) -> bool:
        """Only administrators may toggle study parameters or RCT assignments."""
        return cls.has_permission(user_role, Permission.STUDY_CONFIG_MODIFY)

    @classmethod
    def can_export_study_data(cls, user_role: str) -> bool:
        """Researchers and Admins are authorized to export RCT study data."""
        return cls.has_permission(user_role, Permission.STUDY_EXPORT_ANONYMIZED)

    @classmethod
    def can_view_traces(cls, user_role: str) -> bool:
        """Only researchers and admins can inspect system LLM audit traces."""
        return cls.has_permission(user_role, Permission.TRACES_VIEW)

    @classmethod
    def can_manage_users(cls, user_role: str) -> bool:
        """Only administrators may manage users and role assignments."""
        return cls.has_permission(user_role, Permission.USER_MANAGEMENT)

    @classmethod
    def is_superadmin(cls, email: Optional[str]) -> bool:
        """Check if an email belongs to the sole system Superadmin."""
        if not email:
            return False
        return email.strip().lower() == SUPERADMIN_EMAIL.lower()
