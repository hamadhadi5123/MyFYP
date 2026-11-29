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
        self._mem_conn: Optional[sqlite3.Connection] = None
        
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

    # -------------------------------------------------------------------------
    # Dataset Management
    # -------------------------------------------------------------------------
    def upload_dataset(self, file_path_or_name: str, df: Optional[pd.DataFrame] = None) -> Tuple[bool, str, Optional[int]]:
        """Upload and register a dataset for the active user."""
        user = self.get_current_user()
        if not user:
            return False, "User not authenticated.", None

        conn = self.get_connection()
        try:
            repo = DatasetRepository(conn)
            p = Path(file_path_or_name)
            name = p.stem

            if df is None:
                if p.exists():
                    df = pd.read_csv(p)
                else:
                    return False, f"File {file_path_or_name} not found.", None

            # Persist dataset to storage directory
            stored_file = config.UPLOADS_DIR / f"{user['id']}_{int(time.time())}_{p.name}"
            df.to_csv(stored_file, index=False)

            row_cnt, col_cnt = df.shape
            dataset_id = repo.create_dataset(
                user_id=user["id"],
                name=name,
                original_filename=p.name,
                stored_path=str(stored_file),
                file_type="csv",
                row_count=row_cnt,
                column_count=col_cnt,
            )

            # Set as active dataset
            self.active_dataframe = df
            self.active_dataset_meta = {
                "id": dataset_id,
                "name": name,
                "rows": row_cnt,
                "cols": col_cnt,
                "path": str(stored_file),
            }
            return True, f"Dataset '{name}' loaded ({row_cnt} rows, {col_cnt} cols).", dataset_id
        except Exception as ex:
            return False, f"Upload failed: {str(ex)}", None
        finally:
            self._close_conn_if_needed(conn)

    def list_user_datasets(self) -> List[Dict[str, Any]]:
        """List all datasets owned by active user."""
        user = self.get_current_user()
        if not user:
            return []
        conn = self.get_connection()
        try:
            repo = DatasetRepository(conn)
            return repo.get_all_for_user(user["id"])
        finally:
            self._close_conn_if_needed(conn)

    def set_active_dataset_by_id(self, dataset_id: int) -> bool:
        """Switch active dataset by ID."""
        user = self.get_current_user()
        if not user:
            return False
        conn = self.get_connection()
        try:
            repo = DatasetRepository(conn)
            record = repo.get_by_id(dataset_id, user["id"])
            if not record:
                return False

            stored_path = record["stored_path"]
            if Path(stored_path).exists():
                self.active_dataframe = pd.read_csv(stored_path)
                self.active_dataset_meta = record
                return True
            return False
        except Exception:
            return False
        finally:
            self._close_conn_if_needed(conn)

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
            prob = float(state.get("p_success", state.get("predicted_prob", 0.50)))
            level = int(state.get("current_level", 0))

            if is_control:
                level = config.CONTROL_FIXED_LEVEL

            # Calculate live consecutive success streak from attempts history
            streak = 0
            history = controller.attempt_repo.get_history_for_user(user_id, skill_info["id"])
            for att in reversed(history):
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
        2. Dataset Grounding RAG Context
        3. Model Routing (Local Fast vs Cloud 70B)
        4. Prompt Builder with Pedagogical Contracts
        5. Semantic Explanation Cache
        6. LLM Completion via Keyring Vault
        7. Response Validator & Anti-Leak Check
        8. Observability Telemetry Logging (llm_traces)
        """
        start_t = time.time()
        user = self.get_current_user()
        user_id = user["id"] if user else 1

        dial = self.get_dial_state(skill_code)
        level = dial["level"]

        # If modality not specified, query Bandit (Part B)
        if not modality:
            modality, _ = ExplanationBandit.select_modality(user_id, skill_code)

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

        # Layer 2: Dataset Grounding Context
        df, _ = self.get_active_dataset()
        df_context = DatasetContext.generate_context_prompt(df) if df is not None else ""
        df_sig = DatasetContext.compute_signature(df) if df is not None else "no_df"

        # Layer 6: Explanation Cache Check
        cached_resp = ExplanationCache.get(skill_code, modality, df_sig, query=clean_prompt)
        if cached_resp and level in (0, 1):
            latency = int((time.time() - start_t) * 1000)
            return {
                "response": cached_resp,
                "level": level,
                "modality": modality,
                "validator_passed": True,
                "cache_hit": True,
                "latency_ms": latency,
            }

        # Layer 1: Prompt Builder
        system_prompt = PromptBuilder.build_system_prompt(
            autonomy_level=level,
            skill_code=skill_code,
            dataset_summary=df_context,
            modality=modality,
        )

        user_content = clean_prompt
        if student_code:
            user_content += f"\n\n### Student-Submitted Code:\n```python\n{student_code}\n```"

        # Layer 7: Model Router
        active_provider = self.get_active_provider()
        has_key = bool(KeyringVault.get_api_key(active_provider)) if active_provider in ("gemini", "groq") else (active_provider == "ollama")

        target_route = ModelRouter.route(
            query=clean_prompt,
            skill_code=skill_code,
            autonomy_level=level,
            has_cloud_key=has_key,
        )

        # Layer 3 & 4: LLM Generation
        # Prioritize active configured LLM provider (Groq/Gemini/Ollama) for student tutor queries
        if target_route == "cloud_reasoning" or active_provider == "ollama" or (has_key and active_provider in ("groq", "gemini")):
            provider_to_use = active_provider
        else:
            provider_to_use = "offline"

        llm = LLMClient(provider=provider_to_use)
        res = llm.generate(system_prompt=system_prompt, user_prompt=user_content)

        raw_output = res.content
        fallback_used = not res.success

        if fallback_used:
            # Fallback to robust pedagogical rules engine
            raw_output = self._generate_pedagogical_fallback(skill_code, level, modality, query=clean_prompt)

        # Layer 7: Response Validation (Anti-Leak)
        validator = ResponseValidator()
        val_result = validator.validate(
            text=raw_output,
            autonomy_level=level,
            task_type=skill_code,
            has_code_block=("```" in raw_output),
        )

        final_text = val_result.cleaned_text if val_result.passed else val_result.suggested_redaction
        leak_detected = val_result.leak_detected

        # Layer 5: Output PII Guardrail Redaction
        _, sanitized_text, _ = GuardrailPipeline.redact_output(final_text)

        # Layer 6: Cache Update if passed
        if not leak_detected and not fallback_used:
            ExplanationCache.set(skill_code, modality, sanitized_text, df_sig, query=clean_prompt)

        latency = int((time.time() - start_t) * 1000)

        # Layer 8: Observability Trace Logging
        TraceLogger.log_interaction(
            user_id=user_id,
            level=level,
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
            "level": level,
            "modality": modality,
            "validator_passed": not leak_detected,
            "cache_hit": False,
            "latency_ms": latency,
        }

    def _generate_pedagogical_fallback(self, skill_code: str, level: int, modality: str, query: str = "") -> str:
        """Deterministic offline rule-based scaffolding fallback."""
        lang = LanguageDetector.detect(query)
        if lang == "roman_urdu":
            if level == 0:
                return (
                    f"### [Level 0: Direct Instruction — {modality.title()}]\n"
                    f"{skill_code} ke liye verified complete Pandas solution yeh hai:\n\n"
                    f"```python\n# Step 1: Summary statistic calculate karein\n"
                    f"med_val = df['TargetCol'].median()\n"
                    f"# Step 2: Missing values impute karein\n"
                    f"df['TargetCol'] = df['TargetCol'].fillna(med_val)\n```\n"
                    f"Ghaur karein ke `.fillna()` original series shape barqarar rakhta hai aur missing values ko substitute karta hai."
                )
            elif level == 1:
                return (
                    f"### [Level 1: Subgoal Plan — {modality.title()}]\n"
                    f"Is analytical objective ko solve karne ke liye in structured subgoals par amal karein:\n"
                    f"1. **Subgoal A:** Missing values ka rate aur distribution skewness check karein taake mean ki jagah median chun sakein.\n"
                    f"2. **Subgoal B:** `df['TargetCol'].median()` calculate karein.\n"
                    f"3. **Subgoal C:** `.fillna()` ke zariye calculated median apply karein."
                )
            elif level == 2:
                return (
                    f"### [Level 2: Faded Syntax Skeleton — {modality.title()}]\n"
                    f"Neeche diye gaye skeleton me missing hissa mukammal karein:\n\n"
                    f"```python\n# Blanks ko fill karein:\n"
                    f"df['TargetCol'] = df['TargetCol'].fillna(df['TargetCol'].___())\n```"
                )
            elif level == 3:
                return (
                    f"### [Level 3: Check My Work]\n"
                    f"Aapka logic qareeb hai! Method call ko ghaur se check karein. Yaad rahe ke pandas series operations naya object return karti hain jab tak wapis assign na karein (`df['Col'] = ...`)."
                )
            else:
                return (
                    f"### [Level 4: Independent Practice]\n"
                    f"Aap is task par independently kaam kar rahe hain. Neeche diye gaye workspace me apna Python solution likhein aur evaluate karne ke liye submit karein."
                )
        elif lang == "ur":
            if level == 0:
                return (
                    f"### [Level 0: Direct Instruction — {modality.title()}]\n"
                    f"{skill_code} کے لیے تصدیق شدہ مکمل حل:\n\n"
                    f"```python\n# Step 1: Summary statistic\n"
                    f"med_val = df['TargetCol'].median()\n"
                    f"# Step 2: Imputation\n"
                    f"df['TargetCol'] = df['TargetCol'].fillna(med_val)\n```"
                )
            elif level == 1:
                return (
                    f"### [Level 1: Subgoal Plan — {modality.title()}]\n"
                    f"اس مسئلے کو حل کرنے کے لیے درج ذیل مراحل پر عمل کریں:\n"
                    f"1. **مرحلہ اول:** مسنگ ویلیوز کی شرح اور ڈسٹری بیوشن چیک کریں۔\n"
                    f"2. **مرحلہ دوم:** `df['TargetCol'].median()` کے ذریعے میڈین نکالیں۔\n"
                    f"3. **مرحلہ سوم:** `.fillna()` کی مدد سے مسنگ ویلیوز فل کریں۔"
                )
            elif level == 2:
                return (
                    f"### [Level 2: Faded Syntax Skeleton — {modality.title()}]\n"
                    f"خالی جگہوں کو پر کر کے کوڈ مکمل کریں:\n\n"
                    f"```python\n# Fill in the blanks:\n"
                    f"df['TargetCol'] = df['TargetCol'].fillna(df['TargetCol'].___())\n```"
                )
            elif level == 3:
                return (
                    f"### [Level 3: Check My Work]\n"
                    f"آپ کی لاجک قریب ہے۔ پینڈاز اسائنمنٹ کو چیک کریں تاکہ ویلیوز کالم میں محفوظ ہو سکیں۔"
                )
            else:
                return (
                    f"### [Level 4: Independent Practice]\n"
                    f"آپ آزادانہ مشق کر رہے ہیں۔ ورک اسپیس میں کوڈ لکھ کر سبمٹ کریں۔"
                )

        if level == 0:
            return (
                f"### [Level 0: Direct Instruction — {modality.title()}]\n"
                f"For {skill_code}, here is the verified complete Pandas solution:\n\n"
                f"```python\n# Step 1: Calculate summary statistic\n"
                f"med_val = df['TargetCol'].median()\n"
                f"# Step 2: Impute missing values\n"
                f"df['TargetCol'] = df['TargetCol'].fillna(med_val)\n```\n"
                f"Notice that `.fillna()` preserves the original series shape while substituting missing entries."
            )
        elif level == 1:
            return (
                f"### [Level 1: Subgoal Plan — {modality.title()}]\n"
                f"To solve this analytical objective, execute these structured subgoals:\n"
                f"1. **Subgoal A:** Identify the missing rate and check distribution skewness to pick median over mean.\n"
                f"2. **Subgoal B:** Calculate `df['TargetCol'].median()`.\n"
                f"3. **Subgoal C:** Apply the calculated median via `.fillna()`."
            )
        elif level == 2:
            return (
                f"### [Level 2: Faded Syntax Skeleton — {modality.title()}]\n"
                f"Complete the missing parts in the skeleton below:\n\n"
                f"```python\n# Fill in the blanks:\n"
                f"df['TargetCol'] = df['TargetCol'].fillna(df['TargetCol'].___())\n```"
            )
        elif level == 3:
            return (
                f"### [Level 3: Check My Work]\n"
                f"Your logic is close! Inspect the method call carefully. Remember that pandas series operations return a new object unless assigned back (`df['Col'] = ...`) or inplace modified."
            )
        else:
            return (
                f"### [Level 4: Independent Practice]\n"
                f"You are working independently on this verified task. Write and submit your complete Python solution in the workspace below for evaluation."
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
        """Generate perspective card content for a given modality."""
        cards = {
            "procedural": (
                "**Procedural Mechanics:**\n"
                "1. Compute the non-missing median: `m = df['col'].median()`\n"
                "2. Identify boolean mask: `df['col'].isna()`\n"
                "3. Substitute missing values: `df['col'] = df['col'].fillna(m)`"
            ),
            "formulaic": (
                "**Mathematical Formulation:**\n"
                "$$\\text{median}(X) = \\arg\\min_c \\sum_{i=1}^n |x_i - c|$$\n"
                "The sample median minimizes $L_1$ loss, providing optimal resilience against extreme outlier distortions compared to the sample mean."
            ),
            "analogical": (
                "**Conceptual Analogy:**\n"
                "Imagine a group of 9 people standing in a line ordered by height. The median is the person standing exactly in the center (#5). Even if a 10-foot giant enters the room, the center person hardly moves, whereas the average height gets thrown completely off."
            ),
            "visual": (
                "**Tabular State Transition:**\n"
                "```text\n"
                "Before: [22,  NaN,  28,  30,  NaN]  -> Median = 28\n"
                "After:  [22,  28*,  28,  30,  28*]  (* Imputed values)\n"
                "```"
            ),
            "causal": (
                "**Causal Mechanics & Failure Modes:**\n"
                "Why not mean imputation? If the data has positive skewness (e.g. income), mean imputation causes synthetic inflation of lower values, shifting the variance artificially downward and distorting downstream linear regression models."
            ),
        }
        return cards.get(modality, cards["procedural"])

    # -------------------------------------------------------------------------
    # Tasks & Safe Code Execution (Phase 3 & Phase 4)
    # -------------------------------------------------------------------------
    def get_current_task(self, skill_code: str = "S1") -> Dict[str, Any]:
        """Fetch or generate active interactive transfer probe."""
        if self.active_probe is None or self.active_probe.get("skill_code") != skill_code:
            self.active_probe = ProbeGenerator.generate_probe(skill_code)
            # Set active df to probe df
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
        target_column: Optional[str] = None
    ) -> CodeRunResult:
        """Execute student code in subprocess sandbox."""
        df, _ = self.get_active_dataset()
        if df is None:
            df = pd.DataFrame({"A": [1, 2, 3]})

        result = UserCodeRunner.evaluate_code(
            code_str=code_str,
            df=df,
            expected_scalar=expected_scalar,
            target_column=target_column,
        )

        # Update active dataframe if execution succeeded
        if result.success and result.resulting_df is not None:
            self.active_dataframe = result.resulting_df

        return result

    def submit_task_attempt(
        self,
        skill_code: str,
        code_str: str,
        confidence: int = 3,
        modality_used: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Evaluate task attempt, update Autonomy Dial, and update Bandit rewards.
        """
        task = self.get_current_task(skill_code)
        run_res = self.run_student_code(
            code_str=code_str,
            expected_scalar=task.get("expected_scalar"),
            target_column=task.get("target_column"),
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
                "dial_update": {"level": 0, "probability": 0.0, "is_promoted": False, "is_demoted": False},
                "new_dial": {"level": 0, "probability": 0.0},
            }

        conn = self.get_connection()
        try:
            skill_info = SKILL_MAP.get(skill_code.upper(), SKILL_MAP["S1"])
            controller = AutonomyController(
                conn,
                fading_enabled=not is_control,
                control_fixed_level=config.CONTROL_FIXED_LEVEL,
            )

            # Record attempt in Learner Model
            dial_record = controller.record_attempt(
                user_id=user_id,
                skill_id=skill_info["id"],
                actual_outcome=1 if run_res.is_correct else 0,
                autonomy_level=self.get_dial_state(skill_code)["level"],
                student_confidence=confidence,
                score=1.0 if run_res.is_correct else 0.0,
                time_taken=round(run_res.execution_time_ms / 1000.0, 2),
                evidence_type="independent_attempt",
            )

            # Part B: Update Bandit Reward if modality was used
            if modality_used:
                ExplanationBandit.update_reward(
                    user_id=user_id,
                    skill_code=skill_code,
                    modality=modality_used,
                    success=run_res.is_correct,
                    conn=conn,
                )

            # Refresh active probe if correct
            if run_res.is_correct:
                self.active_probe = None

            return {
                "success": run_res.success,
                "is_correct": run_res.is_correct,
                "error": run_res.error,
                "stdout": run_res.stdout,
                "dial_update": dial_record,
                "new_dial": self.get_dial_state(skill_code),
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
                1: ("S1", "Missing Value Imputation"),
                2: ("S2", "Outlier Detection & IQR"),
                3: ("S3", "Correlation vs Causation"),
                4: ("S4", "Encoding Categorical Variables"),
                5: ("S5", "Train-Test Split & Leakage"),
                6: ("S6", "Feature Scaling & Normalization")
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
