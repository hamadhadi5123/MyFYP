"""
AppService Master Facade for Outgrow (DataMind).
Provides a unified, thread-safe, decoupled service layer for the PySide6 Native Desktop UI.
Encapsulates all authentication, dataset management, Bayesian autonomy dial,
multi-armed bandit explanations, code execution sandbox, and research study analytics.
Zero Streamlit dependencies.
"""

import os
import sys
import time
import math
import uuid
import shutil
import hashlib
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Union
import sqlite3
import pandas as pd
import numpy as np

# Ensure root in sys.path
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import config
from database.connection import get_db_connection
from database.user_repository import UserRepository
from database.dataset_repository import DatasetRepository
from database.settings_repository import SettingsRepository
from core.session import get_session, AppSession
from core.auth_service import AuthService
from learner.autonomy_controller import AutonomyController
from learner.explanation_bandit import ExplanationBandit, MODALITIES
from learner.probe_generator import ProbeGenerator
from ai.llm_client import LLMClient, KeyringVault, LLMResult
from ai.prompts import PromptBuilder
from ai.guardrails import GuardrailPipeline
from ai.cache import ExplanationCache
from ai.router import ModelRouter
from ai.dataset_context import DatasetContext
from ai.response_validator import ResponseValidator
from ai.language_detector import LanguageDetector
from ai.user_code_runner import UserCodeRunner, CodeRunResult
from ai.copilot_assistant import (
    analyze_copilot_intent,
    build_student_paper_refusal,
    build_teacher_paper_lookup_response,
    generate_faculty_paper,
    answer_dataset_fact,
    answer_general_concept_offline,
)
from services.policy import AccessPolicy, Role
from services.trace import TraceLogger


# Canonical Skill Mapping
SKILL_MAP = {
    "S1": {"id": 1, "code": "S1", "name": "Missing Values Identification & Imputation", "category": "Data Cleaning"},
    "S2": {"id": 2, "code": "S2", "name": "Duplicate Detection & Deduplication", "category": "Data Cleaning"},
    "S3": {"id": 3, "code": "S3", "name": "Datatype Conversion & String Cleaning", "category": "Data Cleaning"},
    "S4": {"id": 4, "code": "S4", "name": "GroupBy & Aggregation", "category": "Exploratory Analysis"},
    "S5": {"id": 5, "code": "S5", "name": "Outlier Detection & Filtering", "category": "Data Cleaning"},
    "S6": {"id": 6, "code": "S6", "name": "Feature Scaling & Normalization", "category": "Feature Engineering"},
}


class AppService:
    """Master Application Facade coordinating backend operations for Qt Desktop UI."""

    def __init__(self, db_path: Optional[Union[str, Path]] = None):
        self.db_path = db_path or config.DATABASE_PATH
        self.session: AppSession = get_session()
        self.active_dataframe: Optional[pd.DataFrame] = None
        self.active_dataset_meta: Optional[Dict[str, Any]] = None
        self.active_probe: Optional[Dict[str, Any]] = None
        self._uploaded_dataframe: Optional[pd.DataFrame] = None
        self._uploaded_dataset_meta: Optional[Dict[str, Any]] = None
        self._uploaded_df_revision: int = 0
        self._custom_tasks_by_skill: Dict[str, Dict[str, Any]] = {}
        self._mem_conn: Optional[sqlite3.Connection] = None
        self._rag_engine: Optional[Any] = None
        self._recent_variants: Dict[str, List[str]] = {}
        self._skill_solved_counts: Dict[str, int] = {}
        self._solved_probe_ids: set[str] = set()
        self._faculty_papers: List[Dict[str, Any]] = []
        self._probe_copilot_assisted: Dict[str, str] = {}
        self._copilot_generated_snippets: Dict[str, List[str]] = {}
        
        # Default AI provider (Groq or Gemini based on stored key)
        if KeyringVault.get_api_key("groq"):
            self.active_provider: str = "groq"
        elif KeyringVault.get_api_key("gemini"):
            self.active_provider: str = "gemini"
        else:
            self.active_provider: str = "groq"

        if str(self.db_path) == ":memory:":
            self._mem_conn = get_db_connection(":memory:")
            from database.initialization import init_database
            from database.migrate import run_migrations
            init_database(self._mem_conn)
            run_migrations(self._mem_conn)
            with self._mem_conn:
                self._mem_conn.execute(
                    """
                    INSERT OR IGNORE INTO users (id, full_name, email, password_hash, password_salt, study_arm, role)
                    VALUES (1, 'Learner', 'demo@outgrow.edu', 'hash', 'salt', 'treatment', 'student');
                    """
                )
        else:
            try:
                from database.schema import run_column_migrations
                conn = get_db_connection(self.db_path)
                try:
                    run_column_migrations(conn)
                    conn.commit()
                finally:
                    conn.close()
            except Exception as e:
                import logging
                logging.getLogger(__name__).warning("Column migration check on disk DB: %s", e)

    def get_active_provider(self) -> str:
        """Return currently configured AI provider ('gemini', 'groq', 'ollama', or 'offline')."""
        return getattr(self, "active_provider", "gemini")

    def set_active_provider(self, provider: str) -> None:
        """Set the active AI provider."""
        self.active_provider = provider.lower().strip()

    @property
    def rag_engine(self):
        """Lazily initialize and return the Hybrid RAG Engine."""
        if self._rag_engine is None:
            from ai.rag_engine import HybridRAGEngine
            self._rag_engine = HybridRAGEngine(
                conn=self._mem_conn,
                db_path=self.db_path,
            )
        return self._rag_engine

    # -------------------------------------------------------------------------
    # Complete Hybrid RAG Facade (Ingestion, Retrieval, Diagnostics, Eval)
    # -------------------------------------------------------------------------
    def retrieve_rag_context(
        self,
        query: str,
        skill_code: str = "S1",
        top_k: int = 5,
        include_live_dataset: bool = True,
    ):
        """Execute hybrid BM25 + Dense SVD + RRF retrieval across stored & live dataset chunks."""
        clean_skill = (skill_code or "S1").split(":")[0].strip().upper()
        user = self.get_current_user()
        user_role = (user.get("role") or "student").strip().lower() if user else "student"
        user_email = (user.get("email") or "").strip().lower() if user else ""
        if user_email == "muhammadhamadasghar@gmail.com":
            user_role = "admin"
        df, _ = self.get_active_dataset()
        task = self.get_current_task(clean_skill) if self._uploaded_dataframe is not None else (
            self.active_probe if (self.active_probe and self.active_probe.get("skill_code") == clean_skill) else ProbeGenerator.generate_probe(clean_skill)
        )
        return self.rag_engine.retrieve(
            query=query,
            skill_code=clean_skill,
            df=df,
            task_context=task,
            top_k=top_k,
            include_live_dataset=include_live_dataset,
            user_role=user_role,
        )

    def ingest_rag_file(
        self,
        file_path: str,
        skill_code: str = "GENERAL",
        title: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Ingest external .md/.txt/.csv/.json file into persistent Hybrid RAG index."""
        return self.rag_engine.ingest_file(file_path=file_path, skill_code=skill_code, title=title)

    def ingest_rag_text(
        self,
        title: str,
        text: str,
        skill_code: str = "GENERAL",
    ) -> Dict[str, Any]:
        """Ingest custom course notes or rubric text into persistent Hybrid RAG index."""
        return self.rag_engine.ingest_text(title=title, text=text, skill_code=skill_code, source_type="teacher_doc")

    def delete_rag_document(self, doc_id: str) -> bool:
        """Remove a custom document from persistent RAG index."""
        ok = self.rag_engine.store.delete_document(doc_id)
        if ok:
            self.rag_engine._index_dirty = True
            self.rag_engine._rebuild_index_if_needed()
        return ok

    def get_rag_stats(self) -> Dict[str, Any]:
        """Return RAG corpus statistics and document list."""
        return self.rag_engine.get_stats()

    def evaluate_rag_benchmark(self, top_k: int = 3) -> Dict[str, Any]:
        """Evaluate Hit@K, MRR, and Skill Precision across canonical S1-S6 queries."""
        return self.rag_engine.evaluate_benchmark(top_k=top_k)

    def get_connection(self) -> sqlite3.Connection:
        """Create a fresh database connection, or return persistent in-memory connection."""
        if self._mem_conn is not None:
            return self._mem_conn
        return get_db_connection(self.db_path)

    def _close_conn_if_needed(self, conn: sqlite3.Connection):
        """Close connection only if not using shared in-memory connection."""
        if self._mem_conn is None:
            conn.close()

    # -------------------------------------------------------------------------
    # Authentication & Session Management
    # -------------------------------------------------------------------------
    def login(self, email_or_username: str, password: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Authenticate user and initialize session state."""
        conn = self.get_connection()
        try:
            auth = AuthService(conn)
            success, msg, user_dict = auth.authenticate(email_or_username, password)
            if success and user_dict:
                # Update pure-Python session
                self.session.login(
                    user_id=user_dict["id"],
                    full_name=user_dict.get("full_name", "Learner"),
                    email=user_dict.get("email", ""),
                    study_arm=user_dict.get("study_arm", "treatment"),
                    role=user_dict.get("role", "student"),
                )
                return True, msg, user_dict
            return False, msg, None
        finally:
            self._close_conn_if_needed(conn)

    def register(
        self,
        full_name: str,
        email: str,
        password: str,
        confirm_password: str,
        study_consent: bool = True,
    ) -> Tuple[bool, str]:
        """Register a new user account with RCT arm assignment."""
        conn = self.get_connection()
        try:
            auth = AuthService(conn)
            res = auth.register(full_name, email, password, confirm_password)
            if isinstance(res, tuple) and len(res) == 3:
                success, msg, user_id = res
            else:
                success, msg = res
            return success, msg
        finally:
            self._close_conn_if_needed(conn)

    def register_user(
        self,
        full_name: str,
        email: str,
        password: str,
        study_arm: str = "treatment"
    ) -> Tuple[Optional[Dict[str, Any]], str]:
        """Helper for UI registration returning (user_dict, err_msg)."""
        success, msg = self.register(full_name, email, password, password, study_consent=True)
        if success:
            _, _, user_dict = self.login(email, password)
            return user_dict, ""
        return None, msg

    def email_exists(self, email: str) -> bool:
        """Check if an email is already registered in the system."""
        from database.user_repository import UserRepository
        conn = self.get_connection()
        try:
            repo = UserRepository(conn)
            return repo.email_exists(email)
        finally:
            self._close_conn_if_needed(conn)

    def update_user_password(self, email: str, new_password: str) -> Tuple[bool, str]:
        """Update password for an existing user after verified OTP identity confirmation."""
        from core.auth_service import AuthService
        conn = self.get_connection()
        try:
            auth = AuthService(conn)
            return auth.reset_or_update_password(email, new_password)
        finally:
            self._close_conn_if_needed(conn)

    def update_user_name_by_email(self, email: str, new_name: str) -> Tuple[bool, str]:
        """Update full name for user by email address."""
        from database.user_repository import UserRepository
        conn = self.get_connection()
        try:
            repo = UserRepository(conn)
            ok = repo.update_name_by_email(email, new_name)
            if ok and self.session.email and self.session.email.lower() == email.lower():
                self.session.full_name = new_name.strip()
            return ok, "Name updated successfully." if ok else "User not found."
        finally:
            self._close_conn_if_needed(conn)

    def update_current_user_name(self, new_name: str) -> Tuple[bool, str]:
        """Update full name for currently authenticated user in database and session."""
        if not self.session.is_authenticated or not self.session.user_id:
            return False, "Not authenticated."
        from database.user_repository import UserRepository
        conn = self.get_connection()
        try:
            repo = UserRepository(conn)
            ok = repo.update_name(self.session.user_id, new_name)
            if ok:
                self.session.full_name = new_name.strip()
            return ok, "Profile name updated." if ok else "Update failed."
        finally:
            self._close_conn_if_needed(conn)

    def send_registration_otp(self, identifier: str, method: str = "email") -> Tuple[bool, str]:
        """Generate and dispatch registration OTP via email or SMS."""
        from core.otp_service import OTPService
        conn = self.get_connection()
        try:
            otp_svc = OTPService(conn)
            code = otp_svc.generate_and_store_otp(identifier)
            if method == "sms":
                return otp_svc.send_otp_sms(identifier, code)
            return otp_svc.send_otp_email(identifier, code)
        finally:
            self._close_conn_if_needed(conn)

    def verify_registration_otp(self, email: str, code: str) -> Tuple[bool, str]:
        """Validate registration OTP."""
        from core.otp_service import OTPService
        conn = self.get_connection()
        try:
            otp_svc = OTPService(conn)
            return otp_svc.verify_otp(email, code)
        finally:
            self._close_conn_if_needed(conn)

    def login_with_sso(
        self,
        email: str,
        full_name: Optional[str] = None,
        provider: str = "google"
    ) -> Optional[Dict[str, Any]]:
        """Simulate or execute Google SSO login."""
        conn = self.get_connection()
        try:
            auth = AuthService(conn)
            res = auth.authenticate_or_register_google_user(email=email, full_name=full_name)
            if isinstance(res, tuple):
                success, msg, user_dict = res
            else:
                success, msg, user_dict = True, "SSO Success", res

            if success and user_dict:
                self.session.login(
                    user_id=user_dict["id"],
                    full_name=user_dict.get("full_name", full_name or "Learner"),
                    email=user_dict.get("email", email),
                    study_arm=user_dict.get("study_arm", "treatment"),
                    role=user_dict.get("role", "student"),
                )
                return user_dict
            return None
        finally:
            self._close_conn_if_needed(conn)

    def launch_google_sign_in(self) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Execute the official browser-based Google OAuth flow and login/provision user."""
        from core.google_auth import launch_google_oauth_flow
        success, msg, profile = launch_google_oauth_flow()
        if not success or not profile:
            return False, msg, None

        user = self.login_with_sso(
            email=profile["email"],
            full_name=profile.get("name"),
            provider="google"
        )
        if user:
            return True, "Successfully logged in with Google.", user
        return False, "Failed to provision user session from Google profile.", None

    def logout(self) -> None:
        """Clear session state and active dataset."""
        self.session.logout()
        self.active_dataframe = None
        self.active_dataset_meta = None
        self.active_probe = None
        self._uploaded_dataframe = None
        self._uploaded_dataset_meta = None
        self._uploaded_df_revision = 0
        self._custom_tasks_by_skill.clear()
        self._recent_variants.clear()
        self._skill_solved_counts.clear()
        self._solved_probe_ids.clear()
        self._faculty_papers.clear()
        self._probe_copilot_assisted.clear()
        self._copilot_generated_snippets.clear()

    def is_authenticated(self) -> bool:
        """Return True if session is authenticated."""
        return bool(self.session.is_authenticated and self.session.user_id)

    def login_quick_demo(self, role: str = "researcher", study_arm: str = "treatment") -> Dict[str, Any]:
        """1-Click Evaluator demo login helper."""
        self.session.login(
            user_id=1,
            full_name="Viva Examiner",
            email="examiner@datamind.ai",
            role=role,
            study_arm=study_arm,
        )
        return self.get_current_user()

    def get_current_user(self) -> Optional[Dict[str, Any]]:
        """Return dict of current authenticated user, or None."""
        if not self.session.is_authenticated or not self.session.user_id:
            return None
        email = (self.session.email or "").strip().lower()
        role = "admin" if email == "muhammadhamadasghar@gmail.com" else (self.session.role or "student")
        return {
            "id": self.session.user_id,
            "full_name": self.session.full_name,
            "email": self.session.email,
            "study_arm": self.session.study_arm,
            "role": role,
        }

    def get_all_users(self) -> List[Dict[str, Any]]:
        """Return list of all registered users (Admin only)."""
        user = self.get_current_user()
        if not user or user.get("role") != "admin":
            return []
        conn = self.get_connection()
        try:
            repo = UserRepository(conn)
            return repo.get_all_users()
        finally:
            self._close_conn_if_needed(conn)

    def update_user_role(self, target_user_id: int, new_role: str) -> Tuple[bool, str]:
        """Update role for a user (Admin only)."""
        user = self.get_current_user()
        if not user or user.get("role") != "admin":
            return False, "Unauthorized: Only System Superadmin can modify user roles."

        conn = self.get_connection()
        try:
            repo = UserRepository(conn)
            ok = repo.update_role(target_user_id, new_role)
            if ok:
                return True, f"User role successfully updated to {new_role.title()}."
            return False, "Failed to update role. Superadmin cannot be modified and only student/instructor roles are permitted."
        finally:
            self._close_conn_if_needed(conn)

    def register_instructor_by_admin(
        self,
        full_name: str,
        email: str,
        password: str,
    ) -> Tuple[bool, str, Optional[int]]:
        """Directly register a Teacher/Instructor account (System Superadmin only)."""
        user = self.get_current_user()
        if not user or user.get("role") != "admin":
            return False, "Unauthorized: Only System Superadmin can register instructor accounts.", None

        conn = self.get_connection()
        try:
            auth = AuthService(conn)
            return auth.admin_create_instructor(
                full_name=full_name,
                email=email,
                password=password,
            )
        finally:
            self._close_conn_if_needed(conn)

    # -------------------------------------------------------------------------
    # Dataset Management
    # -------------------------------------------------------------------------
    def upload_dataset(self, file_path_or_name: str, df: Optional[pd.DataFrame] = None) -> Tuple[bool, str, Optional[int]]:
        """Upload and register a CSV or Excel dataset (including large datasets) for the active user."""
        user = self.get_current_user()
        if not user:
            return False, "User not authenticated.", None

        conn = self.get_connection()
        try:
            from data_engine.dataset_loader import load_dataset
            repo = DatasetRepository(conn)
            p = Path(file_path_or_name)
            name = p.stem or p.name
            ext = (p.suffix or ".csv").lower().lstrip(".")

            if df is None:
                if not p.exists():
                    return False, f"File {file_path_or_name} not found.", None
                f_size = int(p.stat().st_size)
                if f_size > config.MAX_UPLOAD_SIZE_BYTES:
                    max_mb = int(config.MAX_UPLOAD_SIZE_BYTES / (1024 * 1024))
                    return False, f"File size exceeds maximum {max_mb} MB limit.", None
                df = load_dataset(p)
            else:
                df = df.copy()
                if df.empty or len(df.columns) == 0:
                    return False, "Dataset is empty. Cannot upload 0 rows or 0 columns.", None

            config.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
            safe_stem = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in name)[:64] or "dataset"
            stored_file = config.UPLOADS_DIR / f"{user['id']}_{int(time.time())}_{uuid.uuid4().hex[:6]}_{safe_stem}.csv"

            # Fast direct file copy for existing CSVs (avoids expensive re-serialization on huge files)
            if p.exists() and p.suffix.lower() == ".csv" and len(df.columns) > 0:
                try:
                    if p.resolve() != stored_file.resolve():
                        shutil.copy2(p, stored_file)
                except Exception:
                    df.to_csv(stored_file, index=False)
            else:
                df.to_csv(stored_file, index=False)

            row_cnt, col_cnt = df.shape
            dataset_id = repo.create_dataset(
                user_id=user["id"],
                name=name,
                original_filename=p.name,
                stored_path=str(stored_file),
                file_type=ext or "csv",
                row_count=row_cnt,
                column_count=col_cnt,
            )

            # Activate uploaded dataset across Dataset Manager AND all S1-S6 Co-Pilot skills
            meta = {
                "id": dataset_id,
                "name": name,
                "rows": row_cnt,
                "cols": col_cnt,
                "path": str(stored_file),
                "is_uploaded": True,
            }
            self._uploaded_dataframe = df.copy()
            self._uploaded_dataset_meta = dict(meta)
            self._uploaded_df_revision += 1
            self._custom_tasks_by_skill.clear()
            self.active_dataframe = self._uploaded_dataframe
            self.active_dataset_meta = dict(meta)
            self.active_probe = None

            return True, f"Dataset '{name}' loaded ({row_cnt:,} rows, {col_cnt} cols).", dataset_id
        except Exception as ex:
            return False, f"Upload failed: {str(ex)}", None
        finally:
            self._close_conn_if_needed(conn)

    @staticmethod
    def _get_effective_role(user: Optional[Dict[str, Any]]) -> str:
        """Resolve normalized effective role ('student', 'instructor', or 'admin')."""
        if not user:
            return "student"
        email = (user.get("email") or "").strip().lower()
        if email == "muhammadhamadasghar@gmail.com":
            return "admin"
        role = str(user.get("role") or "student").strip().lower()
        return role if role in ("student", "instructor", "admin") else "student"

    def list_user_datasets(self) -> List[Dict[str, Any]]:
        """List datasets per RBAC: Students see only their own; Instructors/Admins see all student datasets."""
        user = self.get_current_user()
        if not user:
            return []
        role = self._get_effective_role(user)
        conn = self.get_connection()
        try:
            repo = DatasetRepository(conn)
            if role in ("instructor", "admin"):
                return repo.get_all_with_owners()
            return repo.get_all_for_user(user["id"])
        finally:
            self._close_conn_if_needed(conn)

    def set_active_dataset_by_id(self, dataset_id: int) -> bool:
        """Switch active dataset by ID enforcing strict student isolation and faculty oversight."""
        user = self.get_current_user()
        if not user:
            return False
        role = self._get_effective_role(user)
        conn = self.get_connection()
        try:
            from data_engine.dataset_loader import load_dataset
            from services.policy import AccessPolicy
            repo = DatasetRepository(conn)
            if role in ("instructor", "admin"):
                record = repo.get_by_id_unrestricted(dataset_id)
            else:
                record = repo.get_by_id(dataset_id, user["id"])
            if not record:
                return False
            if not AccessPolicy.can_access_dataset(user["id"], role, int(record["user_id"])):
                return False

            stored_path = Path(record["stored_path"])
            if stored_path.exists():
                loaded_df = load_dataset(stored_path)
                row_cnt, col_cnt = loaded_df.shape
                meta = dict(record)
                meta["name"] = record.get("name") or record.get("original_filename") or "Uploaded Dataset"
                meta["rows"] = row_cnt
                meta["cols"] = col_cnt
                meta["is_uploaded"] = True

                self._uploaded_dataframe = loaded_df.copy()
                self._uploaded_dataset_meta = dict(meta)
                self._uploaded_df_revision += 1
                self._custom_tasks_by_skill.clear()
                self.active_dataframe = self._uploaded_dataframe
                self.active_dataset_meta = dict(meta)
                self.active_probe = None
                return True
            return False
        except Exception:
            return False
        finally:
            self._close_conn_if_needed(conn)

    def has_active_uploaded_dataset(self) -> bool:
        """Return True when a user-uploaded dataset is currently active for S1-S6."""
        return self._uploaded_dataframe is not None

    def clear_active_uploaded_dataset(self) -> None:
        """Exit uploaded dataset mode and restore built-in practice sample & probes."""
        self._uploaded_dataframe = None
        self._uploaded_dataset_meta = None
        self._custom_tasks_by_skill.clear()
        self.active_dataframe = None
        self.active_dataset_meta = None
        self.active_probe = None
        self.get_active_dataset()

    def get_active_dataset(self) -> Tuple[Optional[pd.DataFrame], Optional[Dict[str, Any]]]:
        """Return (active_df, active_meta). If none loaded, return fallback sample."""
        if self.active_dataframe is None:
            # Fallback sample dataset for immediate learning
            sample_df = pd.DataFrame({
                "CustomerID": range(1, 21),
                "Age": [25, 34, np.nan, 45, 52, np.nan, 23, 41, 29, 38, 50, 48, np.nan, 33, 27, 44, 36, 29, 58, 42],
                "Income": [45000, 62000, 58000, 89000, 110000, 75000, 39000, 78000, 54000, 72000, 95000, 88000, 63000, 67000, 48000, 84000, 71000, 52000, 125000, 81000],
                "Category": ["Standard", "Premium", "Standard", "Premium", "VIP", "Standard", "Standard", "Premium", "Standard", "Premium", "VIP", "Premium", "Standard", "Standard", "Standard", "Premium", "Premium", "Standard", "VIP", "Premium"],
            })
            self.active_dataframe = sample_df
            self.active_dataset_meta = {"name": "Customer_Demographics_Sample", "rows": 20, "cols": 4}

        return self.active_dataframe, self.active_dataset_meta

    # -------------------------------------------------------------------------
    # Pedagogical Dial & Learner Model (Part A)
    # -------------------------------------------------------------------------
    def get_dial_state(self, skill_code: str = "S1") -> Dict[str, Any]:
        """Fetch current Autonomy Dial state (level 0-4, prob, hysteresis) for user."""
        user = self.get_current_user()
        user_id = user["id"] if user else 1
        is_control = (user.get("study_arm") == "control") if user else False

        conn = self.get_connection()
        try:
            skill_info = SKILL_MAP.get(skill_code.upper(), SKILL_MAP["S1"])
            controller = AutonomyController(
                conn,
                fading_enabled=not is_control,
                control_fixed_level=config.CONTROL_FIXED_LEVEL
            )
            state = controller.get_skill_state(user_id, skill_info["id"])
            prob = float(
                state.get(
                    "predicted_probability",
                    state.get("p_success", state.get("predicted_prob", 0.50)),
                )
            )
            level = int(state.get("current_level", 0))

            if is_control:
                level = config.CONTROL_FIXED_LEVEL

            # Calculate live consecutive independent success streak from attempts history
            streak = 0
            history = controller.attempt_repo.get_history_for_user(user_id, skill_info["id"])
            for att in reversed(history):
                if att.get("evidence_type", "independent_attempt") not in (
                    "independent_attempt",
                    "prediction_attempt",
                    "unaided_probe",
                ):
                    continue
                if att.get("actual_outcome") == 1:
                    streak += 1
                else:
                    break

            return {
                "skill_code": skill_code.upper(),
                "skill_name": skill_info["name"],
                "category": skill_info["category"],
                "level": level,
                "probability": round(prob, 3),
                "streak": streak,
                "cooldown": int(state.get("cooldown_remaining", 0)),
                "study_arm": "control" if is_control else "treatment",
                "badge_color": config.AUTONOMY_LEVELS.get(level, {}).get("badge_color", "#3B82F6"),
                "level_name": config.AUTONOMY_LEVELS.get(level, {}).get("name", f"Level {level}"),
            }
        finally:
            self._close_conn_if_needed(conn)

    def get_all_skills_dial(self) -> List[Dict[str, Any]]:
        """Retrieve dial state for all canonical skills S1-S6."""
        return [self.get_dial_state(sc) for sc in SKILL_MAP.keys()]

    # -------------------------------------------------------------------------
    # Tutor Dialogue with Enterprise 8 Layers
    # -------------------------------------------------------------------------
    @staticmethod
    def _is_pure_greeting(query: str) -> bool:
        """Return True when the user input is solely a conversational greeting/opener."""
        import re
        cleaned = re.sub(r"[!?.،,;:]+", " ", (query or "").strip().lower())
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        greetings = {
            "hi", "hii", "hiii", "hello", "helo", "hey", "heyy",
            "hi there", "hello there", "hey there",
            "hi copilot", "hello copilot", "hi tutor", "hello tutor",
            "salam", "salaam", "asalam", "assalam", "assalamu alaikum",
            "assalam o alaikum", "assalam-o-alaikum", "assalamualaikum", "aoa",
            "good morning", "good afternoon", "good evening",
            "kya haal hai", "kya hal hai", "kaise ho", "kaise hain", "how are you",
            "greetings",
        }
        return cleaned in greetings

    def _build_skill_grounded_greeting(
        self,
        skill_code: str,
        skill_info: Dict[str, Any],
        task: Dict[str, Any],
        df: Optional[pd.DataFrame],
        level: int,
        modality: str,
        user_role: str,
        query: str,
    ) -> str:
        """Return a strictly grounded, zero-hallucination greeting anchored to the active skill."""
        import re
        skill_name = skill_info.get("name", skill_code)
        task_title = task.get("title", skill_name)
        target_col = task.get("target_column")
        cols_preview = ", ".join(f"`{c}`" for c in list(df.columns)[:6]) if df is not None and not df.empty else "None"
        shape_str = f"{df.shape[0]} rows × {df.shape[1]} columns" if df is not None else "No dataset loaded"

        q_lower = (query or "").lower()
        roman_greetings = {"salam", "salaam", "asalam", "assalam", "assalamualaikum", "aoa", "kya", "kaise"}
        lang = LanguageDetector.detect(query)
        if lang == "roman_urdu" or any(w in re.findall(r"[a-zA-Z]+", q_lower) for w in roman_greetings):
            lang = "roman_urdu"

        is_educator = user_role in ("instructor", "admin")

        if lang == "roman_urdu":
            if is_educator:
                return (
                    f"Wa Alaikum Assalam / Hello! 👋 Main **DataMind Faculty Co-Pilot** hoon (**{user_role.title()} Mode**).\n\n"
                    f"- **Syllabus Scope:** All 6 Core Skills (`S1`–`S6`) & Teaching Rubrics (Current Topic: `{skill_code}: {skill_name}`)\n"
                    f"- **Active Dataset (`df`):** {shape_str} — Columns: {cols_preview}\n\n"
                    f"Aap mujh se kisi bhi skill (`S1`–`S6`) ya all 6 skills ka **Quiz / Exam Paper**, rubric, teaching explanation, ya student dataset ka analysis pooch sakte hain!"
                )
            return (
                f"Wa Alaikum Assalam / Hello! 👋 Main **DataMind Co-Pilot** hoon.\n\n"
                f"Is waqt aap ki selected skill **`{skill_code}: {skill_name}`** hai (Autonomy Level {level} • {modality.title()}):\n"
                f"- **Active Task:** {task_title}" + (f" (Target Column: `{target_col}`)" if target_col else "") + "\n"
                f"- **Active Dataset (`df`):** {shape_str} — Columns: {cols_preview}\n\n"
                f"Batayein aap **`{skill_code}`** ke baare me kya samajhna chahte hain ya kis step par madad chahiye?"
            )
        elif lang == "ur":
            if is_educator:
                return (
                    f"وعلیکم السلام! 👋 میں **DataMind Faculty Co-Pilot** ہوں (**{user_role.title()} Mode**).\n\n"
                    f"- **نصاب:** تمام 6 بنیادی اسکلز (`S1`–`S6`) اور امتحانی پیپر بلڈر\n"
                    f"- **موجودہ ڈیٹاسیٹ (`df`):** {shape_str}\n\n"
                    f"آپ کسی بھی اسکل (`S1`–`S6`) کے بارے میں معلومات لے سکتے ہیں، پیپر بنوا سکتے ہیں یا اسٹوڈنٹ کے اپلوڈ کردہ ڈیٹاسیٹ کا تجزیہ کروا سکتے ہیں۔"
                )
            return (
                f"السلام علیکم! 👋 میں **DataMind Co-Pilot** ہوں۔\n\n"
                f"اس وقت اوپر منتخب کردہ اسکل **`{skill_code}: {skill_name}`** فعال ہے:\n"
                f"- **موجودہ ٹاسک:** {task_title}" + (f" (`{target_col}`)" if target_col else "") + "\n"
                f"- **ڈیٹاسیٹ (`df`):** {shape_str}\n\n"
                f"آپ `{skill_code}` کے بارے میں کوئی بھی سوال پوچھ سکتے ہیں۔"
            )

        if is_educator:
            return (
                f"Hello! 👋 I'm **DataMind Faculty Co-Pilot** (**{user_role.title()} Mode**).\n\n"
                f"- **Curriculum Coverage:** All 6 Core Skills (`S1`–`S6`) • Current Reference: `{skill_code}: {skill_name}`\n"
                f"- **Active Dataset (`df`):** {shape_str} — Columns: {cols_preview}\n\n"
                f"Ask me to generate a skill-targeted or full 6-skill Quiz/Exam Paper, explain teaching concepts for `S1`–`S6`, or analyze a student's uploaded dataset!"
            )
        return (
            f"Hello! 👋 I'm **DataMind Co-Pilot**.\n\n"
            f"We are currently working on **`{skill_code}: {skill_name}`** (Autonomy Level {level} • {modality.title()}):\n"
            f"- **Active Task:** {task_title}" + (f" (Target Column: `{target_col}`)" if target_col else "") + "\n"
            f"- **Active Dataset (`df`):** {shape_str} — Columns: {cols_preview}\n\n"
            f"How can I help you with **`{skill_code}`** today?"
        )

    def ask_tutor(
        self,
        query: str,
        skill_code: str = "S1",
        modality: Optional[str] = None,
        student_code: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Execute full 8-layer enterprise teacher pipeline:
        1. Prompt Injection Guardrail
        2. Dataset & Task Grounding Context (Strictly Aligned to Active Skill)
        3. Model Routing (Local Fast vs Cloud 70B)
        4. Prompt Builder with Role, Skill, Task & Anti-Hallucination Contracts
        5. Semantic Explanation Cache
        6. LLM Completion via Keyring Vault
        7. Response Validator & Anti-Leak Check
        8. Observability Telemetry Logging (llm_traces)
        """
        start_t = time.time()
        user = self.get_current_user()
        user_id = user["id"] if user else 1
        user_role = (user.get("role") or "student").strip().lower() if user else "student"
        user_email = (user.get("email") or "").strip().lower() if user else ""
        if user_email == "muhammadhamadasghar@gmail.com":
            user_role = "admin"
        is_educator = user_role in ("instructor", "admin")

        clean_skill = (skill_code or "S1").split(":")[0].strip().upper()
        skill_info = SKILL_MAP.get(clean_skill, SKILL_MAP["S1"])

        dial = self.get_dial_state(clean_skill)
        level = 0 if is_educator else dial["level"]

        # If modality not specified, query Bandit (Part B)
        if not modality:
            modality, _ = ExplanationBandit.select_modality(user_id, clean_skill)

        # Layer 5: Input Guardrail Check
        input_safe, clean_prompt, in_reason = GuardrailPipeline.validate_input(query)
        if not input_safe:
            return {
                "response": f"⚠️ **Request Blocked by Safety Guardrail:** {in_reason}",
                "level": level,
                "modality": modality,
                "validator_passed": False,
                "cache_hit": False,
                "latency_ms": 0,
            }

        # Sync active task (students only) & dataset context cleanly
        if is_educator:
            df, ds_meta = self.get_active_dataset()
            t_col, g_col = self._resolve_df_columns_for_skill(df, clean_skill)
            task = {
                "skill_code": clean_skill,
                "title": f"{skill_info.get('name', clean_skill)} — Faculty Reference",
                "target_column": t_col,
                "group_column": g_col,
                "instruction": "",
            }
        else:
            task = self.get_current_task(clean_skill)
            df, _ = self.get_active_dataset()

        df_context = DatasetContext.generate_context_prompt(df) if df is not None else ""
        df_sig = DatasetContext.compute_signature(df) if df is not None else "no_df"

        # Pure greetings return an instant, strictly grounded, zero-hallucination skill opener
        if self._is_pure_greeting(clean_prompt):
            greeting_resp = self._build_skill_grounded_greeting(
                skill_code=clean_skill,
                skill_info=skill_info,
                task=task,
                df=df,
                level=level,
                modality=modality,
                user_role=user_role,
                query=clean_prompt,
            )
            latency = int((time.time() - start_t) * 1000)
            TraceLogger.log_interaction(
                user_id=user_id,
                level=level,
                model="grounded_greeting",
                prompt=clean_prompt,
                tokens_in=0,
                tokens_out=int(len(greeting_resp) / 4),
                latency_ms=latency,
                leak_detected=False,
                regenerated=False,
                fallback_used=False,
            )
            return {
                "response": greeting_resp,
                "level": level,
                "modality": modality,
                "validator_passed": True,
                "cache_hit": False,
                "latency_ms": latency,
            }

        # Intent & RBAC Analysis: respond to user's ACTUAL question without right-side task hijack
        has_student_code = bool((not is_educator) and student_code and student_code.strip())
        intent_info = analyze_copilot_intent(
            query=clean_prompt,
            active_skill_code=clean_skill,
            task_context=task,
            df=df,
            user_role=user_role,
            has_student_code=has_student_code,
        )
        query_mode = intent_info["intent"]
        query_lang = intent_info["lang"]

        # Strict RBAC Guard: Students cannot view teacher papers or generate exam papers/answer keys
        if query_mode in ("rbac_blocked_paper_leak", "rbac_blocked_paper_gen"):
            refusal_text = build_student_paper_refusal(query_mode, lang=query_lang)
            latency = int((time.time() - start_t) * 1000)
            TraceLogger.log_interaction(
                user_id=user_id,
                level=level,
                model="rbac_guard",
                prompt=clean_prompt,
                tokens_in=0,
                tokens_out=int(len(refusal_text) / 4),
                latency_ms=latency,
                leak_detected=False,
                regenerated=False,
                fallback_used=False,
            )
            return {
                "response": refusal_text,
                "level": level,
                "modality": modality,
                "validator_passed": False,
                "cache_hit": False,
                "latency_ms": latency,
                "rag_citations": [],
                "rbac_blocked": True,
            }

        if query_mode == "teacher_paper_lookup":
            lookup_text = build_teacher_paper_lookup_response(self._faculty_papers, lang=query_lang)
            latency = int((time.time() - start_t) * 1000)
            TraceLogger.log_interaction(
                user_id=user_id,
                level=0,
                model="verified_paper_registry",
                prompt=clean_prompt,
                tokens_in=0,
                tokens_out=int(len(lookup_text) / 4),
                latency_ms=latency,
                leak_detected=False,
                regenerated=False,
                fallback_used=False,
            )
            return {
                "response": lookup_text,
                "level": 0,
                "modality": modality,
                "validator_passed": True,
                "cache_hit": False,
                "latency_ms": latency,
                "rag_citations": [],
            }

        effective_skill = intent_info.get("effective_skill", clean_skill)
        attach_task = bool(intent_info.get("attach_workspace_task", True))
        paper_skills = intent_info.get("paper_skills")
        effective_skill_info = SKILL_MAP.get(effective_skill, skill_info)
        if not is_educator and effective_skill in SKILL_MAP and effective_skill != clean_skill:
            effective_level = self.get_dial_state(effective_skill)["level"]
        else:
            effective_level = level

        rag_skill = (
            effective_skill
            if effective_skill in SKILL_MAP
            else (paper_skills[0] if paper_skills else "GENERAL")
        )

        # Layer 2 & Role-Filtered Hybrid RAG Retrieval
        rag_res = self.rag_engine.retrieve(
            query=clean_prompt,
            skill_code=rag_skill if query_mode != "general_concept" else "GENERAL",
            df=df,
            task_context=task if attach_task else None,
            top_k=4,
            include_live_dataset=(df is not None and query_mode != "paper_generation"),
            user_role=user_role,
        )
        rag_sig = f"{df_sig}_r{rag_res.metrics.get('total_indexed_chunks', 0)}_{query_mode}_{effective_skill}"

        # Layer 6: Explanation Cache Check (isolated per conn; skip in offline/paper/fact modes)
        use_cache = (
            (not student_code)
            and (self.get_active_provider() != "offline")
            and (query_mode not in ("paper_generation", "dataset_fact"))
        )
        cached_resp = (
            ExplanationCache.get(
                effective_skill,
                modality,
                rag_sig,
                conn=self._mem_conn,
                query=clean_prompt,
                autonomy_level=effective_level,
                user_role=user_role,
            )
            if use_cache
            else None
        )
        if cached_resp and effective_level in (0, 1) and use_cache:
            self._record_copilot_assistance(
                skill_code=clean_skill,
                probe_id=task.get("probe_id") if task else None,
                query_mode=query_mode,
                attach_task=attach_task,
                response_text=cached_resp,
                is_educator=is_educator,
            )
            latency = int((time.time() - start_t) * 1000)
            return {
                "response": cached_resp,
                "level": effective_level,
                "modality": modality,
                "validator_passed": True,
                "cache_hit": True,
                "latency_ms": latency,
                "rag_citations": rag_res.citations,
                "rag_metrics": rag_res.metrics,
                "query_mode": query_mode,
            }

        # Prepare task metadata ONLY when query actually targets the right-side workspace task
        task_ctx_for_prompt: Optional[Dict[str, Any]] = None
        if attach_task and task:
            task_ctx_for_prompt = {
                "title": task.get("title", ""),
                "target_column": task.get("target_column", ""),
                "instruction": task.get("instruction", ""),
            }
            if (is_educator or effective_level == 0) and task.get("reference_solution"):
                task_ctx_for_prompt["reference_solution"] = task["reference_solution"]

        # Layer 1: Prompt Builder (Query-First + Anti-Hallucination + Paper Architect)
        system_prompt = PromptBuilder.build_system_prompt(
            autonomy_level=effective_level,
            skill_code=rag_skill,
            dataset_summary=df_context if query_mode != "paper_generation" else "",
            modality=modality,
            skill_name=effective_skill_info.get("name", ""),
            task_context=task_ctx_for_prompt,
            user_role=user_role,
            rag_context=rag_res.context_text,
            query_mode=query_mode,
            paper_skills=paper_skills,
        )

        user_content = clean_prompt
        if student_code and not is_educator and attach_task:
            user_content += f"\n\n### Student-Submitted Code:\n```python\n{student_code}\n```"
        elif (is_educator or effective_level == 0) and attach_task and task.get("reference_solution"):
            ref_heading = (
                "### Workspace Reference Solution (For Instructor Context Only — "
                "Do NOT treat this as student-submitted homework):"
                if is_educator
                else "### Exact Verified Workspace Reference Solution (Level 0 Direct Instruction — "
                "Provide ONE clean, immediately runnable ```python``` block operating directly on `df` matching this verified ground truth):"
            )
            user_content += f"\n\n{ref_heading}\n```python\n{task['reference_solution']}\n```"

        # Layer 7: Model Router
        active_provider = self.get_active_provider()
        has_key = bool(KeyringVault.get_api_key(active_provider)) if active_provider in ("gemini", "groq") else (active_provider == "ollama")

        target_route = ModelRouter.route(
            query=clean_prompt,
            skill_code=rag_skill,
            autonomy_level=effective_level,
            has_cloud_key=has_key,
        )

        # Layer 3 & 4: LLM Generation
        if target_route == "cloud_reasoning" or active_provider == "ollama" or (has_key and active_provider in ("groq", "gemini")):
            provider_to_use = active_provider
        else:
            provider_to_use = "offline"

        llm = LLMClient(provider=provider_to_use)
        res = llm.generate(system_prompt=system_prompt, user_prompt=user_content)

        raw_output = res.content
        fallback_used = not res.success

        if fallback_used:
            raw_output = self._generate_pedagogical_fallback(
                rag_skill,
                effective_level,
                modality,
                query=clean_prompt,
                task_context=(task if attach_task else None),
                df=df,
                user_role=user_role,
                rag_chunks=rag_res.chunks,
                query_mode=query_mode,
                paper_skills=paper_skills,
            )
        elif (
            query_mode == "workspace_task"
            and attach_task
            and (is_educator or effective_level == 0)
            and task
            and task.get("reference_solution")
            and task.get("df") is not None
        ):
            # Post-Generation Sandbox Gate: verify LLM solution actually passes the workspace evaluator
            from ai.response_validator import extract_code_blocks
            code_blocks = extract_code_blocks(raw_output)
            has_verified_block = False
            if "pd.DataFrame" not in raw_output and "read_csv" not in raw_output:
                for blk in code_blocks:
                    chk = UserCodeRunner.evaluate_code(
                        code_str=blk,
                        df=task["df"].copy(),
                        expected_scalar=task.get("expected_scalar"),
                        target_column=task.get("target_column"),
                        validation_spec=task.get("validation_spec"),
                    )
                    if chk.success and chk.is_correct:
                        has_verified_block = True
                        break
            if not has_verified_block:
                raw_output = self._generate_pedagogical_fallback(
                    rag_skill,
                    0,
                    modality,
                    query=clean_prompt,
                    task_context=task,
                    df=df,
                    user_role=user_role,
                    rag_chunks=rag_res.chunks,
                    query_mode=query_mode,
                    paper_skills=paper_skills,
                )

        if query_mode == "paper_generation" and is_educator and raw_output:
            self._faculty_papers.append({
                "paper_id": f"PAPER-{len(self._faculty_papers) + 1}",
                "title": f"Faculty Quiz ({', '.join(paper_skills or ['ALL'])})",
                "skills": list(paper_skills or SKILL_MAP.keys()),
                "content": raw_output,
            })

        # Layer 7: Response Validation (Anti-Leak for Students; Statistical Rigor for All)
        validator = ResponseValidator()
        val_result = validator.validate(
            text=raw_output,
            autonomy_level=0 if is_educator else effective_level,
            task_type=rag_skill,
            has_code_block=("```" in raw_output),
        )

        final_text = val_result.cleaned_text if val_result.passed else val_result.suggested_redaction
        leak_detected = val_result.leak_detected

        # Layer 5: Output PII Guardrail Redaction
        _, sanitized_text, _ = GuardrailPipeline.redact_output(final_text)

        # Layer 6: Cache Update if passed
        if not leak_detected and not fallback_used and use_cache:
            ExplanationCache.set(
                effective_skill,
                modality,
                sanitized_text,
                rag_sig,
                conn=self._mem_conn,
                query=clean_prompt,
                autonomy_level=effective_level,
                user_role=user_role,
            )

        latency = int((time.time() - start_t) * 1000)

        self._record_copilot_assistance(
            skill_code=clean_skill,
            probe_id=task.get("probe_id") if task else None,
            query_mode=query_mode,
            attach_task=attach_task,
            response_text=sanitized_text,
            is_educator=is_educator,
        )

        # Layer 8: Observability Trace Logging
        TraceLogger.log_interaction(
            user_id=user_id,
            level=effective_level,
            model=res.model,
            prompt=clean_prompt,
            tokens_in=res.tokens_in,
            tokens_out=res.tokens_out,
            latency_ms=latency,
            leak_detected=leak_detected,
            regenerated=False,
            fallback_used=fallback_used,
        )

        return {
            "response": sanitized_text,
            "level": effective_level,
            "modality": modality,
            "validator_passed": not leak_detected,
            "cache_hit": False,
            "latency_ms": latency,
            "rag_citations": rag_res.citations,
            "rag_metrics": rag_res.metrics,
            "query_mode": query_mode,
        }

    @staticmethod
    def _resolve_df_columns_for_skill(
        df: Optional[pd.DataFrame],
        skill_code: str,
        task_context: Optional[Dict[str, Any]] = None,
    ) -> Tuple[str, str]:
        """Resolve real (target_col, group_col) present in df to guarantee zero column hallucination."""
        clean_code = (skill_code or "S1").split(":")[0].strip().upper()
        if df is None or df.empty or len(df.columns) == 0:
            t = (task_context or {}).get("target_column") or "Feature"
            g = (task_context or {}).get("group_column") or "Category"
            return str(t), str(g)

        cols = [str(c) for c in df.columns]
        numeric_cols = [c for c in cols if pd.api.types.is_numeric_dtype(df[c])]
        non_id_numeric = [c for c in numeric_cols if not c.lower().endswith("id") and c.lower() != "id"]
        preferred_numeric = non_id_numeric or numeric_cols or cols
        categorical_cols = [c for c in cols if not pd.api.types.is_numeric_dtype(df[c])]

        ctx_target = (task_context or {}).get("target_column")
        ctx_group = (task_context or {}).get("group_column")

        if ctx_target and str(ctx_target) in cols:
            target_col = str(ctx_target)
        elif clean_code == "S1":
            null_cols = [c for c in cols if int(df[c].isna().sum()) > 0]
            null_num = [c for c in null_cols if c in numeric_cols]
            target_col = (null_num or null_cols or preferred_numeric)[0]
        elif clean_code == "S2":
            dup_cols = [c for c in cols if df[c].duplicated().any()]
            target_col = (dup_cols or categorical_cols or cols)[0]
        elif clean_code == "S3":
            # Prefer currency / formatted numeric string columns over IDs or names
            fmt_str_cols = [
                c for c in categorical_cols
                if not any(tok in c.lower() for tok in ("id", "name", "email"))
                and df[c].dropna().astype(str).str.contains(r"[\$€£0-9]", regex=True).any()
            ]
            target_col = (fmt_str_cols or categorical_cols or cols)[0]
        else:
            target_col = preferred_numeric[0]

        if ctx_group and str(ctx_group) in cols and str(ctx_group) != target_col:
            group_col = str(ctx_group)
        elif "Category" in cols and target_col != "Category":
            group_col = "Category"
        else:
            other_cats = [c for c in categorical_cols if c != target_col]
            semantic_cats = [
                c for c in other_cats
                if not any(tok in c.lower() for tok in ("id", "name", "email", "roll"))
                and 2 <= int(df[c].nunique(dropna=True)) < len(df)
            ]
            ranked_cats = sorted(
                semantic_cats,
                key=lambda c: int(df[c].nunique(dropna=True)),
            ) if semantic_cats else []
            other_any = [c for c in cols if c != target_col]
            group_col = (ranked_cats or other_cats or other_any or [target_col])[0]

        return target_col, group_col

    def _generate_pedagogical_fallback(
        self,
        skill_code: str,
        level: int,
        modality: str,
        query: str = "",
        task_context: Optional[Dict[str, Any]] = None,
        df: Optional[pd.DataFrame] = None,
        user_role: str = "student",
        rag_chunks: Optional[List[Dict[str, Any]]] = None,
        query_mode: str = "workspace_task",
        paper_skills: Optional[List[str]] = None,
    ) -> str:
        """Deterministic, query-aware offline response engine (RBAC + Zero Hallucination)."""
        lang = LanguageDetector.detect(query)
        is_educator = (user_role or "student").strip().lower() in ("instructor", "admin")

        if query_mode in ("rbac_blocked_paper_leak", "rbac_blocked_paper_gen"):
            return build_student_paper_refusal(query_mode, lang=lang)
        if query_mode == "teacher_paper_lookup":
            return build_teacher_paper_lookup_response(self._faculty_papers, lang=lang)
        if query_mode == "paper_generation":
            if not is_educator:
                return build_student_paper_refusal("rbac_blocked_paper_gen", lang=lang)
            paper_md, _ = generate_faculty_paper(
                paper_skills or list(SKILL_MAP.keys()),
                query=query,
                lang=lang,
            )
            return paper_md
        if query_mode == "dataset_fact":
            return answer_dataset_fact(query, df, lang=lang)
        if query_mode == "general_concept":
            return answer_general_concept_offline(query, rag_chunks=rag_chunks, df=df, lang=lang)

        clean_code = (skill_code or "S1").split(":")[0].strip().upper()
        skill_info = SKILL_MAP.get(clean_code, SKILL_MAP["S1"])
        skill_name = skill_info["name"]

        # Resolve real target and grouping columns strictly from active task / DataFrame
        col, group_col = self._resolve_df_columns_for_skill(df, clean_code, task_context=task_context)

        skill_specs = {
            "S1": {
                "en_subgoals": (
                    f"1. **Subgoal A:** Inspect missingness rate and skewness on `{col}` (`df['{col}'].isna().sum()`, `df['{col}'].skew()`).\n"
                    f"2. **Subgoal B:** Choose median (`df['{col}'].median()`) if skewed or mean if symmetric.\n"
                    f"3. **Subgoal C:** Impute nulls back into `{col}` via `.fillna(...)`."
                ),
                "ru_subgoals": (
                    f"1. **Subgoal A:** `{col}` column me missing values aur skewness check karein (`df['{col}'].isna().sum()`).\n"
                    f"2. **Subgoal B:** Skewed data par `.median()` aur symmetric par `.mean()` calculate karein.\n"
                    f"3. **Subgoal C:** `.fillna(...)` ke zariye missing entries fill karein."
                ),
                "skeleton": f"df['{col}'] = df['{col}'].fillna(df['{col}'].___())",
                "solution": (task_context or {}).get("reference_solution") or f"df['{col}'] = df['{col}'].fillna(df['{col}'].median())",
                "note_en": "`.fillna()` preserves row count while replacing missing `NaN` entries with a robust central tendency estimate.",
                "note_ru": "`.fillna()` original rows ko delete kiye baghair missing values ko robust median se replace karta hai.",
            },
            "S2": {
                "en_subgoals": (
                    f"1. **Subgoal A:** Detect repeated rows on `{col}` using `df.duplicated(subset=['{col}']).sum()`.\n"
                    f"2. **Subgoal B:** Decide which occurrence to preserve (`keep='first'`).\n"
                    f"3. **Subgoal C:** Apply deduplication and reassign `df`."
                ),
                "ru_subgoals": (
                    f"1. **Subgoal A:** `{col}` par duplicate rows count karein (`df.duplicated(subset=['{col}']).sum()`).\n"
                    f"2. **Subgoal B:** Pehli occurrence rakhne ke liye `keep='first'` decide karein.\n"
                    f"3. **Subgoal C:** Deduplicated DataFrame ko wapis `df` me assign karein."
                ),
                "skeleton": f"df = df.___(subset=['{col}'])",
                "solution": (task_context or {}).get("reference_solution") or f"df = df.drop_duplicates(subset=['{col}'])",
                "note_en": "`.drop_duplicates()` removes inflated repeat records and prevents data leakage.",
                "note_ru": "`.drop_duplicates()` repeated rows hata kar sample bias aur data leakage se bachata hai.",
            },
            "S3": {
                "en_subgoals": (
                    f"1. **Subgoal A:** Inspect dtype of `{col}` (`df['{col}'].dtype`) to confirm string formatting.\n"
                    f"2. **Subgoal B:** Strip currency symbols using `.str.replace('$', '', regex=False)`.\n"
                    f"3. **Subgoal C:** Cast the cleaned series with `.astype(float)` before aggregating."
                ),
                "ru_subgoals": (
                    f"1. **Subgoal A:** `{col}` ka current dtype check karein (`df['{col}'].dtype`).\n"
                    f"2. **Subgoal B:** `.str.replace('$', '', regex=False)` se currency symbol remove karein.\n"
                    f"3. **Subgoal C:** `.astype(float)` laga kar numeric type me convert karein."
                ),
                "skeleton": f"df['{col}'] = df['{col}'].str.replace('$', '', regex=False).___(float)",
                "solution": (task_context or {}).get("reference_solution") or f"df['{col}'] = df['{col}'].str.replace('$', '', regex=False).astype(float)\nresult = round(df['{col}'].sum(), 2)",
                "note_en": "String stripping followed by `.astype(float)` enables numeric arithmetic instead of string concatenation.",
                "note_ru": "Symbol hatane ke baad `.astype(float)` karne se mathematical operations sahi kaam karte hain.",
            },
            "S4": {
                "en_subgoals": (
                    f"1. **Subgoal A:** Identify the grouping key (`{group_col}`) and target numeric column (`{col}`).\n"
                    f"2. **Subgoal B:** Split observations with `df.groupby('{group_col}')['{col}']`.\n"
                    f"3. **Subgoal C:** Apply `.mean()` and round the requested segment to 2 decimal places."
                ),
                "ru_subgoals": (
                    f"1. **Subgoal A:** Grouping column (`{group_col}`) aur numeric metric (`{col}`) select karein.\n"
                    f"2. **Subgoal B:** `df.groupby('{group_col}')['{col}']` se groups banayein.\n"
                    f"3. **Subgoal C:** `.mean()` apply kar ke required segment ki value nikaalein."
                ),
                "skeleton": f"result = round(df.___('{group_col}')['{col}'].mean()[target_cat], 2)",
                "solution": (task_context or {}).get("reference_solution") or f"result = round(df.groupby('{group_col}')['{col}'].mean().iloc[0], 2)",
                "note_en": "`groupby()` implements split-apply-combine so category-level patterns aren't masked by global averages.",
                "note_ru": "`groupby()` har category ka alag aggregate nikaalta hai taake segment differences chhupein nahi.",
            },
            "S5": {
                "en_subgoals": (
                    f"1. **Subgoal A:** Inspect `{col}` extrema or quartiles (`df['{col}'].describe()`).\n"
                    f"2. **Subgoal B:** Construct a boolean mask keeping valid observations (`df['{col}'] <= 100`).\n"
                    f"3. **Subgoal C:** Filter `df` using that mask and verify row count."
                ),
                "ru_subgoals": (
                    f"1. **Subgoal A:** `{col}` ki range aur extreme values check karein (`df['{col}'].describe()`).\n"
                    f"2. **Subgoal B:** Valid range ke liye boolean filter mask banayein (`df['{col}'] <= 100`).\n"
                    f"3. **Subgoal C:** Filtered rows ko wapis `df` me save karein."
                ),
                "skeleton": f"df = df[df['{col}'] ___ 100]",
                "solution": (task_context or {}).get("reference_solution") or f"df = df[df['{col}'] <= 100]",
                "note_en": "Filtering extreme anomalies protects downstream means and regression slopes from quadratic leverage distortion.",
                "note_ru": "Outliers filter karne se regression aur statistical averages extreme values se kharab nahi hotay.",
            },
            "S6": {
                "en_subgoals": (
                    f"1. **Subgoal A:** Compute `min()` and `max()` of `{col}`.\n"
                    f"2. **Subgoal B:** Subtract `min()` from `{col}` and divide by `(max() - min())`.\n"
                    f"3. **Subgoal C:** Verify normalized values strictly lie inside `[0.0, 1.0]`."
                ),
                "ru_subgoals": (
                    f"1. **Subgoal A:** `{col}` ki `min()` aur `max()` values nikaalein.\n"
                    f"2. **Subgoal B:** Formula `(x - min) / (max - min)` apply karein.\n"
                    f"3. **Subgoal C:** Verify karein ke scaled values `0.0` se `1.0` ke darmiyan hain."
                ),
                "skeleton": f"df['{col}'] = (df['{col}'] - df['{col}'].___()) / (df['{col}'].___() - df['{col}'].min())",
                "solution": (task_context or {}).get("reference_solution") or f"df['{col}'] = (df['{col}'] - df['{col}'].min()) / (df['{col}'].max() - df['{col}'].min())",
                "note_en": "Min-Max scaling places features on `[0, 1]` so large-magnitude columns don't dominate distance metrics.",
                "note_ru": "Min-Max normalization sab features ko `[0, 1]` scale par le aati hai taake baray numbers chhoton ko daba na dein.",
            },
        }
        spec = skill_specs.get(clean_code, skill_specs["S1"])
        if task_context and task_context.get("skeleton"):
            spec = dict(spec)
            spec["skeleton"] = task_context["skeleton"]
        lang = LanguageDetector.detect(query)
        is_educator = (user_role or "student").strip().lower() in ("instructor", "admin")

        if is_educator:
            level = 0

        rag_note = ""
        if rag_chunks and level == 0:
            non_live = [c for c in rag_chunks if c.get("source_type") != "dataset_live"]
            chosen = non_live[0] if non_live else rag_chunks[0]
            excerpt = chosen.get("content", "").strip()
            if len(excerpt) > 360:
                excerpt = excerpt[:357] + "..."
            if excerpt:
                rag_note = f"\n\n**📚 Grounded RAG Reference ({chosen.get('title', clean_code)}):**\n{excerpt}"

        if lang == "roman_urdu":
            if level == 0:
                header = f"### [{clean_code}: {skill_name} — Verified Reference ({modality.title()})]"
                return (
                    f"{header}\n"
                    f"`{clean_code}` ke liye column `{col}` par verified Pandas approach:\n\n"
                    f"```python\n{spec['solution']}\n```\n"
                    f"{spec['note_ru']}{rag_note}"
                )
            elif level == 1:
                return (
                    f"### [Level 1: Subgoal Plan — {clean_code}: {skill_name}]\n"
                    f"Is analytical objective ko solve karne ke liye in structured subgoals par amal karein:\n"
                    f"{spec['ru_subgoals']}"
                )
            elif level == 2:
                return (
                    f"### [Level 2: Faded Syntax Skeleton — {clean_code}]\n"
                    f"Neeche diye gaye skeleton me missing hissa complete karein:\n\n"
                    f"```python\n{spec['skeleton']}\n```"
                )
            elif level == 3:
                return (
                    f"### [Level 3: Check My Work — {clean_code}]\n"
                    f"Apne logic me `{col}` par method call aur reassignment (`df = ...` ya `df['{col}'] = ...`) verify karein."
                )
            return (
                f"### [Level 4: Independent Practice — {clean_code}]\n"
                f"Aap `{clean_code}: {skill_name}` par independently kaam kar rahe hain. Apna code workspace me run kar ke verify karein."
            )

        if lang == "ur":
            if level == 0:
                return (
                    f"### [{clean_code}: {skill_name} — {modality.title()}]\n"
                    f"کالم `{col}` کے لیے تصدیق شدہ حل:\n\n"
                    f"```python\n{spec['solution']}\n```"
                )
            elif level == 1:
                return (
                    f"### [Level 1: Subgoal Plan — {clean_code}: {skill_name}]\n"
                    f"اس مسئلے کو حل کرنے کے لیے درج ذیل مراحل پر عمل کریں:\n"
                    f"{spec['en_subgoals']}"
                )
            elif level == 2:
                return f"### [Level 2: Faded Syntax Skeleton — {clean_code}]\n```python\n{spec['skeleton']}\n```"
            elif level == 3:
                return f"### [Level 3: Check My Work — {clean_code}]\nکالم `{col}` پر اپنی لاجک اور پینڈاز اسائنمنٹ چیک کریں۔"
            return f"### [Level 4: Independent Practice — {clean_code}]\nآپ آزادانہ مشق کر رہے ہیں۔ ورک اسپیس میں کوڈ لکھ کر سبمٹ کریں۔"

        if level == 0:
            role_tag = "Instructor Reference" if is_educator else "Level 0: Direct Instruction"
            return (
                f"### [{role_tag} — {clean_code}: {skill_name}]\n"
                f"For **{clean_code}** on column `{col}`, here is the verified Pandas implementation:\n\n"
                f"```python\n{spec['solution']}\n```\n"
                f"{spec['note_en']}{rag_note}"
            )
        elif level == 1:
            return (
                f"### [Level 1: Subgoal Plan — {clean_code}: {skill_name}]\n"
                f"To solve this analytical objective on `{col}`, execute these structured subgoals:\n"
                f"{spec['en_subgoals']}"
            )
        elif level == 2:
            return (
                f"### [Level 2: Faded Syntax Skeleton — {clean_code}: {skill_name}]\n"
                f"Complete the missing operation in the skeleton below:\n\n"
                f"```python\n# Fill in the blank:\n{spec['skeleton']}\n```"
            )
        elif level == 3:
            return (
                f"### [Level 3: Check My Work — {clean_code}: {skill_name}]\n"
                f"Check your operation on `{col}` carefully. Remember that Pandas transformations return a new object unless reassigned (`df = ...` or `df['{col}'] = ...`)."
            )
        else:
            return (
                f"### [Level 4: Independent Practice — {clean_code}: {skill_name}]\n"
                f"You are working independently on `{clean_code}: {skill_name}`. Write and submit your Python solution in the workspace for verification."
            )

    # -------------------------------------------------------------------------
    # Explanation Deck (Part B Bandit)
    # -------------------------------------------------------------------------
    def get_explanation_deck(self, skill_code: str = "S1") -> Dict[str, Any]:
        """
        Return adaptive explanation deck:
        - Primary modality chosen via Thompson Sampling bandit.
        - Alternative perspectives across all 5 modalities.
        """
        user = self.get_current_user()
        user_id = user["id"] if user else 1

        primary_modality, thetas = ExplanationBandit.select_modality(user_id, skill_code)
        modality_probs = ExplanationBandit.get_modality_distribution(user_id, skill_code)

        # Generate cards for all 5 modalities
        deck = {}
        for mod in MODALITIES:
            deck[mod] = self._generate_modality_card(skill_code, mod)

        return {
            "skill_code": skill_code,
            "primary_modality": primary_modality,
            "thetas": thetas,
            "modality_distribution": modality_probs,
            "deck": deck,
        }

    def _generate_modality_card(self, skill_code: str, modality: str) -> str:
        """Generate perspective card content dynamically for a given skill and modality."""
        from ai.explanation_variety_engine import CANONICAL_EXPLANATION_BANK

        clean_code = (skill_code or "S1").split(":")[0].strip().upper()
        skill_data = CANONICAL_EXPLANATION_BANK.get(clean_code)
        if not skill_data:
            skill_data = CANONICAL_EXPLANATION_BANK.get("S1", {})

        mod_data = skill_data.get(modality.lower(), {})
        if isinstance(mod_data, dict):
            summary = mod_data.get("summary", "")
            content = mod_data.get("content", "")
            if summary and not content.startswith(f"### {summary}"):
                return f"### {summary}\n\n{content}"
            return content
        elif isinstance(mod_data, str):
            return mod_data

        return f"Explanation for skill {clean_code} ({modality}) is being calibrated."

    # -------------------------------------------------------------------------
    # Tasks & Safe Code Execution (Phase 3 & Phase 4)
    # -------------------------------------------------------------------------
    def _generate_probe_for_skill(
        self,
        skill_code: str,
        dial_state: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Generate a progressively scaled, non-repeating task probe for the skill."""
        clean_skill = (skill_code or "S1").split(":")[0].strip().upper()
        state = dial_state or self.get_dial_state(clean_skill)
        level = int(state.get("level", 0))
        solved = int(self._skill_solved_counts.get(clean_skill, 0))
        recent = self._recent_variants.get(clean_skill, [])
        return ProbeGenerator.generate_probe(
            skill_code=clean_skill,
            autonomy_level=level,
            exclude_variants=recent[-12:],
            solved_count=solved,
        )

    def get_current_task(self, skill_code: str = "S1") -> Dict[str, Any]:
        """Fetch or generate active S1-S6 task, bound to uploaded dataset when present."""
        clean_skill = (skill_code or "S1").split(":")[0].strip().upper()

        if self._uploaded_dataframe is not None:
            meta = self._uploaded_dataset_meta or {}
            cached = self._custom_tasks_by_skill.get(clean_skill)
            if (
                cached is None
                or cached.get("probe_id") in self._solved_probe_ids
                or cached.get("_revision") != self._uploaded_df_revision
            ):
                state = self.get_dial_state(clean_skill)
                task = ProbeGenerator.generate_probe_from_dataframe(
                    df=self._uploaded_dataframe,
                    skill_code=clean_skill,
                    dataset_name=meta.get("name", "Uploaded Dataset"),
                    dataset_id=meta.get("id"),
                    autonomy_level=int(state.get("level", 0)),
                    solved_count=int(self._skill_solved_counts.get(clean_skill, 0)),
                    exclude_variants=self._recent_variants.get(clean_skill, [])[-12:],
                    revision=self._uploaded_df_revision,
                )
                task["_revision"] = self._uploaded_df_revision
                self._custom_tasks_by_skill[clean_skill] = task

            current_task = self._custom_tasks_by_skill[clean_skill]
            self.active_probe = current_task
            self.active_dataframe = self._uploaded_dataframe
            self.active_dataset_meta = dict(meta) if meta else self.active_dataset_meta
            return current_task

        if (
            self.active_probe is None
            or self.active_probe.get("skill_code") != clean_skill
            or self.active_probe.get("probe_id") in self._solved_probe_ids
        ):
            self.active_probe = self._generate_probe_for_skill(clean_skill)
            # Set active df to probe df in built-in practice mode
            self.active_dataframe = self.active_probe["df"].copy()
            self.active_dataset_meta = {
                "name": self.active_probe["title"],
                "rows": len(self.active_probe["df"]),
                "cols": len(self.active_probe["df"].columns),
            }

        return self.active_probe

    def run_student_code(
        self,
        code_str: str,
        expected_scalar: Optional[Any] = None,
        target_column: Optional[str] = None,
        validation_spec: Optional[Dict[str, Any]] = None,
        source_df: Optional[pd.DataFrame] = None,
    ) -> CodeRunResult:
        """Execute student code in subprocess sandbox."""
        df = source_df.copy() if source_df is not None else None
        if df is None:
            df, _ = self.get_active_dataset()
        if df is None:
            df = pd.DataFrame({"A": [1, 2, 3]})

        result = UserCodeRunner.evaluate_code(
            code_str=code_str,
            df=df,
            expected_scalar=expected_scalar,
            target_column=target_column,
            validation_spec=validation_spec,
        )

        # Update active dataframe only when operating standalone or when verified correct
        if source_df is None and result.success and result.is_correct and result.resulting_df is not None:
            self.active_dataframe = result.resulting_df

        return result

    @staticmethod
    def _normalize_code_snippet(code_str: str) -> str:
        """Normalize Python code for robust copy-paste overlap detection across comments and spacing."""
        lines = []
        for raw_ln in (code_str or "").splitlines():
            clean_ln = raw_ln.split("#", 1)[0].strip()
            if clean_ln:
                lines.append(" ".join(clean_ln.split()).replace('"', "'"))
        return "\n".join(lines)

    def _record_copilot_assistance(
        self,
        skill_code: str,
        probe_id: Optional[str],
        query_mode: str,
        attach_task: bool,
        response_text: str,
        is_educator: bool,
    ) -> None:
        """Record whenever Co-Pilot gives a student task guidance or runnable code blocks."""
        if is_educator or query_mode in (
            "paper_generation",
            "rbac_blocked_paper_leak",
            "rbac_blocked_paper_gen",
            "teacher_paper_lookup",
        ):
            return

        from ai.response_validator import extract_code_blocks
        blocks = extract_code_blocks(response_text or "")
        if blocks:
            bucket = self._copilot_generated_snippets.setdefault(skill_code, [])
            for blk in blocks:
                norm = self._normalize_code_snippet(blk)
                if len(norm) >= 12 and norm not in bucket:
                    bucket.append(norm)
            if len(bucket) > 30:
                del bucket[:-30]

        if not probe_id:
            return
        if blocks and (attach_task or query_mode in ("workspace_task", "skill_topic", "dataset_fact")):
            self._probe_copilot_assisted[probe_id] = "solution_assisted_attempt"
        elif query_mode == "workspace_task" or attach_task:
            self._probe_copilot_assisted.setdefault(probe_id, "hint_assisted_attempt")

    def _classify_attempt_evidence(
        self,
        skill_code: str,
        probe_id: Optional[str],
        code_str: str,
        assisted: Optional[bool] = None,
    ) -> str:
        """Determine whether a submitted solution is genuinely independent or Co-Pilot-assisted."""
        if assisted is True:
            return "solution_assisted_attempt"
        if assisted is False:
            return "independent_attempt"

        if probe_id and probe_id in self._probe_copilot_assisted:
            return self._probe_copilot_assisted[probe_id]

        norm_sub = self._normalize_code_snippet(code_str)
        if len(norm_sub) >= 12:
            candidates = list(self._copilot_generated_snippets.get(skill_code, []))
            for other_sk, other_snips in self._copilot_generated_snippets.items():
                if other_sk != skill_code:
                    candidates.extend(other_snips)
            for snip in candidates:
                if norm_sub == snip or (len(snip) >= 15 and snip in norm_sub) or (len(norm_sub) >= 15 and norm_sub in snip):
                    return "solution_assisted_attempt"

        return "independent_attempt"

    def submit_task_attempt(
        self,
        skill_code: str,
        code_str: str,
        confidence: int = 3,
        modality_used: Optional[str] = None,
        assisted: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """
        Evaluate task attempt, update Autonomy Dial strictly on independent solves, and update Bandit rewards.
        Co-Pilot-assisted or copy-pasted attempts do NOT inflate Autonomy Level or P(Success).
        """
        clean_skill = (skill_code or "S1").split(":")[0].strip().upper()
        task = self.get_current_task(clean_skill)
        evidence_type = self._classify_attempt_evidence(
            skill_code=clean_skill,
            probe_id=task.get("probe_id"),
            code_str=code_str,
            assisted=assisted,
        )
        is_independent = evidence_type in ("independent_attempt", "prediction_attempt", "unaided_probe")

        run_res = self.run_student_code(
            code_str=code_str,
            expected_scalar=task.get("expected_scalar"),
            target_column=task.get("target_column"),
            validation_spec=task.get("validation_spec"),
            source_df=task["df"],
        )

        user = self.get_current_user()
        user_id = user["id"] if user else 1
        is_control = (user.get("study_arm") == "control") if user else False
        user_role = (user.get("role") or "student").lower() if user else "student"
        user_email = (user.get("email") or "").strip().lower() if user else ""
        if user_email == "muhammadhamadasghar@gmail.com":
            user_role = "admin"

        # Non-student roles (Teacher / Admin) are in preview mode: do not mutate learner models
        if user_role in ("instructor", "admin"):
            return {
                "success": run_res.success,
                "is_correct": run_res.is_correct,
                "error": run_res.error,
                "stdout": run_res.stdout,
                "evidence_type": "preview",
                "is_independent": False,
                "dial_update": {"level": 0, "probability": 0.0, "is_promoted": False, "is_demoted": False},
                "new_dial": {"level": 0, "probability": 0.0},
                "task_rotated": False,
                "next_task": task,
            }

        conn = self.get_connection()
        try:
            skill_info = SKILL_MAP.get(clean_skill, SKILL_MAP["S1"])
            controller = AutonomyController(
                conn,
                fading_enabled=not is_control,
                control_fixed_level=config.CONTROL_FIXED_LEVEL,
            )

            # Record attempt in Learner Model; assisted attempts preserve state without inflating mastery
            dial_record = controller.record_attempt(
                user_id=user_id,
                skill_id=skill_info["id"],
                actual_outcome=1 if run_res.is_correct else 0,
                autonomy_level=self.get_dial_state(clean_skill)["level"],
                student_confidence=confidence,
                score=1.0 if run_res.is_correct else 0.0,
                time_taken=round(run_res.execution_time_ms / 1000.0, 2),
                evidence_type=evidence_type,
                task_difficulty=int(task.get("difficulty", 2)),
            )

            # Part B: Update Bandit Reward if modality was used
            if modality_used:
                ExplanationBandit.update_reward(
                    user_id=user_id,
                    skill_code=clean_skill,
                    modality=modality_used,
                    success=run_res.is_correct,
                    conn=conn,
                )

            new_dial = self.get_dial_state(clean_skill)

            if run_res.is_correct:
                if task.get("probe_id"):
                    self._solved_probe_ids.add(task["probe_id"])
                if task.get("variant_key"):
                    self._recent_variants.setdefault(clean_skill, []).append(task["variant_key"])
                self._skill_solved_counts[clean_skill] = self._skill_solved_counts.get(clean_skill, 0) + 1

                if self._uploaded_dataframe is not None:
                    # Persist clean transformations directly onto active uploaded dataset across S1-S6
                    if clean_skill in ("S1", "S2", "S3", "S5", "S6") and run_res.resulting_df is not None:
                        self._uploaded_dataframe = run_res.resulting_df.copy()
                        self.active_dataframe = self._uploaded_dataframe
                        if self._uploaded_dataset_meta is not None:
                            self._uploaded_dataset_meta["rows"] = int(len(self._uploaded_dataframe))
                            self._uploaded_dataset_meta["cols"] = int(self._uploaded_dataframe.shape[1])
                            self.active_dataset_meta = dict(self._uploaded_dataset_meta)
                    self._uploaded_df_revision += 1
                    self._custom_tasks_by_skill.pop(clean_skill, None)
                    self.active_probe = None
                    next_probe = self.get_current_task(clean_skill)
                else:
                    # Immediately serve a fresh, progressively harder challenge
                    next_probe = self._generate_probe_for_skill(clean_skill, dial_state=new_dial)
                    self.active_probe = next_probe
                    self.active_dataframe = next_probe["df"].copy()
                    self.active_dataset_meta = {
                        "name": next_probe["title"],
                        "rows": len(next_probe["df"]),
                        "cols": len(next_probe["df"].columns),
                    }
                task_rotated = True
                next_task = next_probe
            else:
                # Preserve current task cleanly for retry without data corruption
                if self._uploaded_dataframe is not None:
                    self.active_dataframe = self._uploaded_dataframe
                else:
                    self.active_dataframe = task["df"].copy()
                task_rotated = False
                next_task = task

            return {
                "success": run_res.success,
                "is_correct": run_res.is_correct,
                "error": run_res.error,
                "stdout": run_res.stdout,
                "evidence_type": evidence_type,
                "is_independent": is_independent,
                "dial_update": dial_record,
                "new_dial": new_dial,
                "task_rotated": task_rotated,
                "next_task": next_task,
            }
        finally:
            self._close_conn_if_needed(conn)

    # -------------------------------------------------------------------------
    # Research Study & RCT Analytics (Phase 7)
    # -------------------------------------------------------------------------
    def get_study_analytics(self) -> Dict[str, Any]:
        """Aggregate 2-Arm RCT statistics for research panel."""
        conn = self.get_connection()
        try:
            from database.schema import run_column_migrations
            try:
                run_column_migrations(conn)
                conn.commit()
            except Exception:
                pass

            cursor = conn.cursor()
            arm_counts = {}
            try:
                cursor.execute(
                    """
                    SELECT study_arm, COUNT(*) as count
                    FROM users
                    GROUP BY study_arm;
                    """
                )
                arm_counts = {r["study_arm"]: r["count"] for r in cursor.fetchall()}
            except Exception:
                arm_counts = {"treatment": 0, "control": 0}

            stats_by_arm = {}
            try:
                cursor.execute(
                    """
                    SELECT
                        u.study_arm,
                        AVG(a.actual_outcome) as mean_success_rate,
                        COUNT(a.id) as total_attempts
                    FROM attempts a
                    JOIN users u ON a.user_id = u.id
                    GROUP BY u.study_arm;
                    """
                )
                stats_by_arm = {r["study_arm"]: dict(r) for r in cursor.fetchall()}
            except Exception:
                pass

            try:
                metrics = TraceLogger.get_summary_metrics(conn)
            except Exception:
                metrics = {}

            return {
                "treatment_users": arm_counts.get("treatment", 0),
                "control_users": arm_counts.get("control", 0),
                "stats_by_arm": stats_by_arm,
                "telemetry": metrics,
            }
        finally:
            self._close_conn_if_needed(conn)

    def export_anonymized_study_csv(self, output_path: str) -> bool:
        """Export de-identified research dataset for statistical significance testing."""
        conn = self.get_connection()
        try:
            query = """
                SELECT
                    substr(hex(sha256(u.id || 'salt')), 1, 12) as participant_id,
                    u.study_arm,
                    a.skill_id,
                    a.autonomy_level,
                    a.actual_outcome,
                    a.student_confidence,
                    a.score,
                    a.time_taken,
                    a.timestamp
                FROM attempts a
                JOIN users u ON a.user_id = u.id;
            """
            # SQLite does not have native sha256 function by default, fallback to simple hashing in Python
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT
                    u.id, u.study_arm, a.skill_id, a.autonomy_level,
                    a.actual_outcome, a.student_confidence, a.score,
                    a.time_taken, a.created_at
                FROM attempts a
                JOIN users u ON a.user_id = u.id;
                """
            )
            rows = cursor.fetchall()
            if not rows:
                return False

            data = []
            for r in rows:
                pid = hashlib.sha256(str(r["id"]).encode("utf-8")).hexdigest()[:10]
                data.append({
                    "participant_id": pid,
                    "study_arm": r["study_arm"],
                    "skill_id": r["skill_id"],
                    "autonomy_level": r["autonomy_level"],
                    "actual_outcome": r["actual_outcome"],
                    "student_confidence": r["student_confidence"],
                    "score": r["score"],
                    "time_taken": r["time_taken"],
                    "timestamp": r["created_at"],
                })

            export_df = pd.DataFrame(data)
            export_df.to_csv(output_path, index=False)
            return True
        except Exception:
            return False
        finally:
            self._close_conn_if_needed(conn)

    def get_instructor_cohort_analytics(self) -> Dict[str, Any]:
        """Aggregate student cohort performance and at-risk metrics for instructors and faculty."""
        conn = self.get_connection()
        try:
            cur = conn.cursor()
            # Check if attempts table exists
            has_attempts = False
            try:
                cur.execute("SELECT 1 FROM attempts LIMIT 1")
                has_attempts = True
            except sqlite3.OperationalError:
                has_attempts = False

            # 1. Enrolled students
            cur.execute("SELECT id, full_name, email, study_arm FROM users WHERE role = 'student'")
            students = cur.fetchall()

            student_stats = []
            at_risk_count = 0
            total_attempts = 0

            for s in students:
                s_id = s["id"]
                tot_att, succ_rate, avg_lvl = 0, 0.0, 0.0
                if has_attempts:
                    try:
                        cur.execute("""
                            SELECT 
                                COUNT(id) as total_attempts,
                                COALESCE(AVG(actual_outcome), 0.0) as success_rate,
                                COALESCE(AVG(autonomy_level), 0.0) as avg_level
                            FROM attempts
                            WHERE user_id = ?
                        """, (s_id,))
                        att_row = cur.fetchone()
                        if att_row:
                            tot_att = att_row["total_attempts"]
                            succ_rate = round(att_row["success_rate"] * 100, 1)
                            avg_lvl = round(att_row["avg_level"], 1)
                    except Exception:
                        pass

                total_attempts += tot_att
                # At-risk: either >= 2 attempts with success rate < 50%, or 0 attempts
                is_at_risk = (tot_att >= 2 and succ_rate < 50.0) or (tot_att == 0)
                if is_at_risk:
                    at_risk_count += 1

                student_stats.append({
                    "id": s_id,
                    "name": s["full_name"],
                    "email": s["email"],
                    "study_arm": s["study_arm"],
                    "total_attempts": tot_att,
                    "success_rate": succ_rate,
                    "avg_level": avg_lvl,
                    "is_at_risk": is_at_risk
                })

            # 2. Class-wide Core Skills Performance (S1 - S6)
            skill_rows = {}
            if has_attempts:
                try:
                    cur.execute("""
                        SELECT 
                            skill_id,
                            COUNT(id) as total_attempts,
                            COALESCE(AVG(actual_outcome), 0.0) as skill_success_rate,
                            COALESCE(AVG(autonomy_level), 0.0) as skill_avg_level
                        FROM attempts
                        GROUP BY skill_id
                    """)
                    skill_rows = {r["skill_id"]: r for r in cur.fetchall()}
                except Exception:
                    pass

            skill_analytics = []
            skill_names = {
                info["id"]: (code, info["name"])
                for code, info in SKILL_MAP.items()
            }
            for sid, (code, sname) in skill_names.items():
                sdata = skill_rows.get(sid)
                skill_analytics.append({
                    "id": sid,
                    "code": code,
                    "name": sname,
                    "total_attempts": sdata["total_attempts"] if sdata else 0,
                    "success_rate": round(sdata["skill_success_rate"] * 100, 1) if sdata else 0.0,
                    "avg_level": round(sdata["skill_avg_level"], 1) if sdata else 0.0
                })

            class_avg_competence = round(
                sum(s["success_rate"] for s in student_stats) / max(len(student_stats), 1), 1
            )
            class_avg_level = round(
                sum(s["avg_level"] for s in student_stats) / max(len(student_stats), 1), 1
            )

            return {
                "total_students": len(students),
                "total_attempts": total_attempts,
                "at_risk_count": at_risk_count,
                "class_avg_competence": class_avg_competence,
                "class_avg_level": class_avg_level,
                "student_roster": student_stats,
                "skills_breakdown": skill_analytics
            }
        finally:
            self._close_conn_if_needed(conn)
