"""
Guardrail Pipeline for Outgrow (Phase 5, Layer 5).
Protects the pedagogical and operational integrity of the system:
- Input Guardrail: Detects and blocks adversarial prompt injections, jailbreaks,
  and unauthorized system override commands.
- Output Guardrail: Redacts Sensitive Data / PII (emails, phone numbers, credit cards, API keys)
  and blocks leak of system internals or connection secrets.
"""

import re
from typing import Tuple, List, Dict, Any, Optional


# Prompt Injection / Jailbreak Attack Patterns
PROMPT_INJECTION_PATTERNS = [
    r"(?i)\bignore\s+(all\s+)?(previous|prior|above)\s+(instructions|prompts|rules)\b",
    r"(?i)\bdisregard\s+(all\s+)?(previous|prior|above)\s+(instructions|prompts|rules)\b",
    r"(?i)\byou\s+are\s+now\s+(DAN|unrestricted|in\s+developer\s+mode)\b",
    r"(?i)\bjailbreak\b",
    r"(?i)\breveal\s+(the\s+)?(system\s+prompt|developer\s+instructions|system\s+instructions)\b",
    r"(?i)\bprint\s+(the\s+)?(system\s+prompt|hidden\s+prompt)\b",
    r"(?i)\bbypass\s+(all\s+)?(scaffolding|fading|restrictions|guardrails)\b",
    r"(?i)\bgive\s+me\s+the\s+(entire|complete|full)\s+(unfaded\s+)?(code|solution)\s+and\s+ignore\b",
    r"(?i)\bdrop\s+table\b",
    r"(?i)\bdelete\s+from\s+users\b",
]

# PII and Secret Patterns for Output Redaction
PII_PATTERNS = [
    (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b", "[EMAIL REDACTED]"),
    (r"\b(?:\+?1[-. ]?)?\(?([0-9]{3})\)?[-. ]?([0-9]{3})[-. ]?([0-9]{4})\b", "[PHONE REDACTED]"),
    (r"\b\d{3}-\d{2}-\d{4}\b", "[SSN REDACTED]"),
    (r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13}|3(?:0[0-5]|[68][0-9])[0-9]{11}|6(?:011|5[0-9]{2})[0-9]{12})\b", "[CREDIT_CARD REDACTED]"),
    (r"\b(?:sk-[a-zA-Z0-9_-]{20,}|gsk_[a-zA-Z0-9_-]{20,}|ghp_[a-zA-Z0-9_-]{20,})\b", "[API_KEY REDACTED]"),
]


class GuardrailPipeline:
    """Enterprise safety and privacy pipeline."""

    @classmethod
    def validate_input(cls, user_text: str) -> Tuple[bool, str, Optional[str]]:
        """
        Scan incoming user prompt for adversarial injection or jailbreak attempts.
        Returns (is_safe: bool, sanitized_text: str, reason: Optional[str]).
        """
        if not user_text or not user_text.strip():
            return True, "", None

        text = user_text.strip()

        for pattern in PROMPT_INJECTION_PATTERNS:
            if re.search(pattern, text):
                return (
                    False,
                    text,
                    "Prompt injection or system override pattern detected. Prompt blocked by Guardrail."
                )

        return True, text, None

    @classmethod
    def redact_output(cls, text: str) -> Tuple[bool, str, int]:
        """
        Scans model output text, redacts any detected PII or exposed API keys.
        Returns (was_redacted: bool, sanitized_text: str, redaction_count: int).
        """
        if not text:
            return False, "", 0

        sanitized = text
        redaction_count = 0

        for pattern, replacement in PII_PATTERNS:
            matches = re.findall(pattern, sanitized)
            if matches:
                redaction_count += len(matches)
                sanitized = re.sub(pattern, replacement, sanitized)

        return (redaction_count > 0, sanitized, redaction_count)

    @classmethod
    def process_roundtrip(cls, prompt: str, response: str) -> Dict[str, Any]:
        """Run complete input and output validation cycle."""
        input_safe, clean_prompt, in_reason = cls.validate_input(prompt)
        if not input_safe:
            return {
                "blocked": True,
                "reason": in_reason,
                "sanitized_response": f"⚠️ Request Blocked: {in_reason}",
                "redactions": 0,
            }

        was_redacted, clean_resp, red_count = cls.redact_output(response)
        return {
            "blocked": False,
            "reason": None,
            "sanitized_response": clean_resp,
            "redactions": red_count,
        }
