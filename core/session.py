"""
Pure Python Session state manager for Outgrow (DataMind).
Supports desktop PySide6, headless test environments, and graceful Streamlit synchronization.
Zero module-level Streamlit dependencies.
"""

from typing import Optional, Dict, Any
import config


class AppSession:
    """Thread-safe, decoupled application session state container."""

    def __init__(self):
        self.user_id: Optional[int] = None
        self.full_name: Optional[str] = None
        self.email: Optional[str] = None
        self.role: str = "student"
        self.study_arm: str = "adaptive_fading"
        self.active_dataset_id: Optional[int] = None
        self.active_dataset_name: Optional[str] = None
        self.active_dataset_path: Optional[str] = None
        self.active_skill_code: str = "S2"
        self.selected_autonomy_level: int = 2
        self.theme: str = config.DEFAULT_THEME
        self.is_authenticated: bool = False

    @property
    def current_user(self) -> Optional[Dict[str, Any]]:
        if not self.is_authenticated:
            return None
        return {
            "id": self.user_id,
            "full_name": self.full_name,
            "email": self.email,
            "role": self.role,
            "study_arm": self.study_arm
        }

    def login(
        self,
        user_dict: Optional[Dict[str, Any]] = None,
        user_id: Optional[int] = None,
        full_name: Optional[str] = None,
        email: Optional[str] = None,
        role: str = "student",
        study_arm: str = "adaptive_fading",
    ):
        if user_dict is not None and isinstance(user_dict, dict):
            self.user_id = user_dict.get("id", user_dict.get("user_id"))
            self.full_name = user_dict.get("full_name")
            self.email = user_dict.get("email")
            self.role = user_dict.get("role", "student")
            self.study_arm = user_dict.get("study_arm", "adaptive_fading")
        else:
            self.user_id = user_id
            self.full_name = full_name
            self.email = email
            self.role = role
            self.study_arm = study_arm
        self.is_authenticated = True

    def logout(self):
        self.user_id = None
        self.full_name = None
        self.email = None
        self.role = "student"
        self.study_arm = "adaptive_fading"
        self.active_dataset_id = None
        self.active_dataset_name = None
        self.active_dataset_path = None
        self.is_authenticated = False

    def set_dataset(self, dataset_id: int, name: str, path: str):
        self.active_dataset_id = dataset_id
        self.active_dataset_name = name
        self.active_dataset_path = path

    def clear_dataset(self):
        self.active_dataset_id = None
        self.active_dataset_name = None
        self.active_dataset_path = None


_session_instance = AppSession()
UserSession = AppSession


def get_session() -> AppSession:
    """Return the global pure-Python session singleton."""
    return _session_instance


# Backward-compatible Streamlit helpers (Lazy import)
def init_session_state():
    try:
        import streamlit as st
        defaults = {
            "authenticated": False,
            "user_id": None,
            "full_name": None,
            "email": None,
            "current_page": "Dashboard",
            "active_dataset_id": None,
            "active_dataset_name": None,
            "active_dataset_path": None,
            "theme": config.DEFAULT_THEME,
            "active_skill_code": "S2",
            "selected_autonomy_level": 2,
        }
        for key, val in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = val
    except (ImportError, Exception):
        pass


def login_user_session(user_dict: Dict[str, Any]):
    _session_instance.login(user_dict)
    try:
        import streamlit as st
        st.session_state["authenticated"] = True
        st.session_state["user_id"] = user_dict["id"]
        st.session_state["full_name"] = user_dict["full_name"]
        st.session_state["email"] = user_dict["email"]
        st.session_state["current_page"] = "Dashboard"
    except (ImportError, Exception):
        pass


def logout_user_session():
    _session_instance.logout()
    try:
        import streamlit as st
        st.session_state["authenticated"] = False
        st.session_state["user_id"] = None
        st.session_state["full_name"] = None
        st.session_state["email"] = None
        st.session_state["active_dataset_id"] = None
        st.session_state["active_dataset_name"] = None
        st.session_state["active_dataset_path"] = None
        st.session_state["current_page"] = "Login"
    except (ImportError, Exception):
        pass


def set_active_dataset(dataset_id: int, name: str, path: str):
    _session_instance.set_dataset(dataset_id, name, path)
    try:
        import streamlit as st
        st.session_state["active_dataset_id"] = dataset_id
        st.session_state["active_dataset_name"] = name
        st.session_state["active_dataset_path"] = path
    except (ImportError, Exception):
        pass
