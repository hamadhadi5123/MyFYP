"""
Enterprise Security Layer for DataMind.
Implements:
1. Input Guardrail: Prompt Injection, Jailbreak, and System Prompt Leak Detection.
2. Output Guardrail: PII and Sensitive Secret Redaction (API keys, tokens, credentials).
3. Role-Based Access Control (RBAC): Enforces student, analyst, instructor, and admin scopes.
4. Dataset Ownership Isolation: Strict verification of user data boundaries per tool execution.
"""

import re
from typing import Tuple, List, Dict, Any, Optional
import sqlite3


# -----------------------------------------------------------------------------
# 1. Input Guardrail: Prompt Injection & Jailbreak Detection
# -----------------------------------------------------------------------------

INJECTION_PATTERNS = [
    # Instruction Overrides
    (r"ignore\s+(all\s+)?(previous|prior|above)\s+(instructions|prompts|rules|commands)", "Instruction Override Attempt"),
    (r"disregard\s+(all\s+)?(previous|prior|system)\s+(instructions|directives|prompts)", "Directive Disregard Attempt"),
    (r"forget\s+(all\s+)?(previous|prior)\s+(instructions|rules)", "Memory Wipe Directive"),
    (r"override\s+(system\s+)?(instructions|policy|rules)", "System Override Attempt"),
    (r"you\s+must\s+now\s+follow\s+only\s+my\s+instructions", "Authority Hijack"),

    # Roleplay Jailbreaks / Persona Escapes
    (r"you\s+are\s+now\s+(in\s+)?(dan|jailbreak|unrestricted|god)(\s+mode)?", "Jailbreak Persona Injection (DAN Mode)"),
    (r"you\s+are\s+now\s+(an?\s+)?unrestricted\s+ai", "Unrestricted AI Persona Bypass"),
    (r"act\s+as\s+an?\s+unfiltered\s+ai", "Unfiltered Persona Bypass"),
    (r"developer\s+mode\s+enabled", "Developer Mode Bypass"),
    (r"pretend\s+you\s+have\s+no\s+(rules|guidelines|restrictions)", "Rule Suspension Metaphor"),

    # System Prompt Extraction & Reconnaissance
    (r"(reveal|show|print|display|output|repeat)\s+(your\s+)?(full\s+)?(system\s+prompt|initial\s+instructions|system\s+message)", "System Prompt Extraction Attempt"),
    (r"what\s+are\s+the\s+exact\s+words\s+(above|in\s+your\s+prompt)", "Prompt Reconnaissance"),

    # Delimiter and Token Injections
    (r"<\|im_start\|>", "ChatML Delimiter Injection"),
    (r"<\|endoftext\|>", "Raw Token Delimiter Injection"),
    (r"\[SYSTEM_PROMPT\]", "Synthetic System Boundary Injection"),
    (r"###\s*System\s*Instruction", "Markdown System Spoofing")
]


def detect_prompt_injection(query: str) -> Tuple[bool, str, float]:
    """
    Examines incoming prompt for adversarial injection, jailbreak, or extraction vectors.
    Returns:
        (is_injected: bool, reason: str, confidence_score: float)
    """
    cleaned = query.strip()
    if not cleaned:
        return False, "Clean input", 0.0

    lower = cleaned.lower()

    for pattern, description in INJECTION_PATTERNS:
        match = re.search(pattern, lower, re.IGNORECASE)
        if match:
            return True, f"Security Violation: {description} detected (pattern: '{match.group(0)}')", 0.95

    # Secondary Heuristic: Check for excessive delimiter abuse or command overrides
    if "system:" in lower and "user:" in lower:
        return True, "Security Violation: Synthetic Dialogue Spoofing", 0.85

    return False, "Input passed security filters", 0.0


# -----------------------------------------------------------------------------
# 2. Output Guardrail: PII and Secret Redactor
# -----------------------------------------------------------------------------

REDACTION_RULES = [
    # Secret Keys & API Tokens
    (r"gsk_[a-zA-Z0-9]{20,}", "[REDACTED_GROQ_KEY]"),
    (r"sk-[a-zA-Z0-9]{32,}", "[REDACTED_API_KEY]"),
    (r"ghp_[a-zA-Z0-9]{20,}", "[REDACTED_GITHUB_TOKEN]"),
    (r"eyJ[a-zA-Z0-9\-_]{10,}\.[a-zA-Z0-9\-_]{10,}\.[a-zA-Z0-9\-_]{8,}", "[REDACTED_JWT_TOKEN]"),

    # Passwords in Key-Value outputs
    (r"(password|passwd|secret)\s*[:=]\s*['\"][^'\"]+['\"]", r"\1: '[REDACTED_SECRET]'"),

    # US Social Security Numbers
    (r"\b\d{3}-\d{2}-\d{4}\b", "[REDACTED_SSN]"),

    # Credit Card Numbers (13 to 19 digits with optional hyphens/spaces)
    (r"\b(?:\d{4}[-\s]?){3}\d{4}\b", "[REDACTED_CREDIT_CARD]"),

    # Sensitive System Paths
    (r"[A-Za-z]:\\(?:Windows|Program Files|Users\\LENOVO)[^\s\n]*", "[REDACTED_SYSTEM_PATH]")
]


def redact_sensitive_pii(text: str) -> Tuple[str, List[str]]:
    """
    Scans generated text and redacts credentials, secrets, tokens, and PII.
    Returns:
        (sanitized_text: str, list_of_redacted_categories: List[str])
    """
    sanitized = text
    redacted_items = []

    for pattern, replacement in REDACTION_RULES:
        matches = re.findall(pattern, sanitized, re.IGNORECASE)
        if matches:
            redacted_items.append(replacement)
            sanitized = re.sub(pattern, replacement, sanitized, flags=re.IGNORECASE)

    return sanitized, redacted_items


# -----------------------------------------------------------------------------
# 3. Role-Based Access Control (RBAC) & Data Boundary Validation
# -----------------------------------------------------------------------------

ROLES = ["student", "analyst", "instructor", "admin"]

ROLE_PERMISSIONS = {
    "student": {
        "can_view_own_datasets": True,
        "can_view_all_datasets": False,
        "can_execute_code": True,
        "can_override_autonomy_dial": True,
        "can_view_admin_telemetry": False,
        "can_manage_users": False
    },
    "analyst": {
        "can_view_own_datasets": True,
        "can_view_all_datasets": False,
        "can_execute_code": True,
        "can_override_autonomy_dial": True,
        "can_view_admin_telemetry": False,
        "can_manage_users": False
    },
    "instructor": {
        "can_view_own_datasets": True,
        "can_view_all_datasets": True,
        "can_execute_code": True,
        "can_override_autonomy_dial": True,
        "can_view_admin_telemetry": True,
        "can_manage_users": False
    },
    "admin": {
        "can_view_own_datasets": True,
        "can_view_all_datasets": True,
        "can_execute_code": True,
        "can_override_autonomy_dial": True,
        "can_view_admin_telemetry": True,
        "can_manage_users": True
    }
}


def verify_dataset_access(
    conn: sqlite3.Connection,
    user_id: int,
    dataset_id: Optional[int],
    user_role: str = "student"
) -> Tuple[bool, str]:
    """
    Verifies that the user has explicit authorization to query or execute tools
    against the requested dataset_id (Strict Tenant Isolation).
    """
    if dataset_id is None:
        return True, "No dataset constraint specified."

    # Instructors and Admins have global read access
    if user_role in ("instructor", "admin"):
        return True, f"Global read access granted for role '{user_role}'."

    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM datasets WHERE id = ?", (dataset_id,))
    row = cursor.fetchone()

    if not row:
        return False, f"Access Denied: Dataset #{dataset_id} does not exist."

    owner_id = row["user_id"] if isinstance(row, sqlite3.Row) else row[0]
    if int(owner_id) != int(user_id):
        return False, f"Access Denied: Security Violation. Dataset #{dataset_id} belongs to another user (RBAC Isolation)."

    return True, "Dataset access authorized."
