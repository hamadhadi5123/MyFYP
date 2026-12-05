"""
Enterprise Multi-Provider LLM Client for Outgrow (Phase 3 & Phase 5).
Features:
- Secure Keyring API key vault storage (zero plaintext secrets in git or .env).
- Providers: Groq (Llama 3.3 70B Versatile), Ollama local instance, Offline Rule-based engine.
- Latency and token usage tracking for observability tracing.
- Structured response object.
"""

import os
import time
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass
import requests
import keyring


SERVICE_NAME = "outgrow"
KEY_GROQ = "groq_api_key"
KEY_GEMINI = "gemini_api_key"

DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
DEFAULT_GROQ_ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"

DEFAULT_GEMINI_MODEL = "gemini-1.5-flash"
DEFAULT_GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"

DEFAULT_OLLAMA_ENDPOINT = "http://localhost:11434/v1/chat/completions"


@dataclass
class LLMResult:
    content: str
    model: str
    latency_ms: int
    tokens_in: int
    tokens_out: int
    success: bool
    error: Optional[str] = None


class KeyringVault:
    """Secure credential management using OS-native Keyring."""

    @classmethod
    def _resolve_key_name(cls, provider: str) -> str:
        if provider == "groq":
            return KEY_GROQ
        if provider == "gemini":
            return KEY_GEMINI
        return f"{provider}_api_key"

    @classmethod
    def get_api_key(cls, provider: str = "gemini") -> Optional[str]:
        """Fetch API key from OS keyring, falling back to environment variable."""
        key_name = cls._resolve_key_name(provider)
        try:
            val = keyring.get_password(SERVICE_NAME, key_name)
            if val and len(val.strip()) > 5:
                return val.strip()
        except Exception:
            pass

        # Fallback to environment variable
        if provider == "gemini":
            return os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if provider == "groq":
            return os.getenv("GROQ_API_KEY")
        return os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY")

    @classmethod
    def set_api_key(cls, key: str, provider: str = "gemini") -> bool:
        """Store API key into OS keyring."""
        key_name = cls._resolve_key_name(provider)
        try:
            keyring.set_password(SERVICE_NAME, key_name, key.strip())
            return True
        except Exception:
            return False

    @classmethod
    def delete_api_key(cls, provider: str = "gemini") -> bool:
        """Remove key from OS keyring."""
        key_name = cls._resolve_key_name(provider)
        try:
            keyring.delete_password(SERVICE_NAME, key_name)
            return True
        except Exception:
            return False


class LLMClient:
    """Master LLM orchestrator for Outgrow."""

    def __init__(self, provider: str = "gemini", model: Optional[str] = None):
        self.provider = provider
        if provider == "gemini":
            self.model = model or DEFAULT_GEMINI_MODEL
        elif provider == "groq":
            self.model = model or DEFAULT_GROQ_MODEL
        else:
            self.model = model or "llama3"

    @property
    def has_api_key(self) -> bool:
        key = KeyringVault.get_api_key(self.provider)
        return bool(key and len(key) > 5)

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 2048,
        temperature: float = 0.2,
        timeout: int = 25,
    ) -> LLMResult:
        """
        Execute completion with precise latency, token estimation, and error isolation.
        """
        start_time = time.time()
        api_key = KeyringVault.get_api_key(self.provider)

        # Estimate input tokens heuristically if API doesn't report
        approx_in_tokens = int((len(system_prompt) + len(user_prompt)) / 3.8)

        # If offline or missing key
        if self.provider == "offline" or (self.provider in ("groq", "gemini") and not api_key):
            latency = int((time.time() - start_time) * 1000)
            return LLMResult(
                content="",
                model="offline_fallback",
                latency_ms=latency,
                tokens_in=approx_in_tokens,
                tokens_out=0,
                success=False,
                error=f"Cloud API key for '{self.provider}' not configured or offline mode active."
            )

        headers = {
            "Content-Type": "application/json"
        }
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        if self.provider == "gemini":
            endpoint = DEFAULT_GEMINI_ENDPOINT
        elif self.provider == "groq":
            endpoint = DEFAULT_GROQ_ENDPOINT
        else:
            endpoint = DEFAULT_OLLAMA_ENDPOINT

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "max_tokens": max_tokens,
            "temperature": temperature
        }

        try:
            resp = requests.post(endpoint, headers=headers, json=payload, timeout=timeout)
            latency = int((time.time() - start_time) * 1000)

            if resp.status_code == 200:
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
                usage = data.get("usage", {})
                tokens_in = usage.get("prompt_tokens", approx_in_tokens)
                tokens_out = usage.get("completion_tokens", int(len(content) / 3.8))

                return LLMResult(
                    content=content,
                    model=self.model,
                    latency_ms=latency,
                    tokens_in=tokens_in,
                    tokens_out=tokens_out,
                    success=True,
                    error=None
                )
            else:
                return LLMResult(
                    content="",
                    model=self.model,
                    latency_ms=latency,
                    tokens_in=approx_in_tokens,
                    tokens_out=0,
                    success=False,
                    error=f"HTTP {resp.status_code}: {resp.text[:120]}"
                )
        except Exception as ex:
            latency = int((time.time() - start_time) * 1000)
            return LLMResult(
                content="",
                model=self.model,
                latency_ms=latency,
                tokens_in=approx_in_tokens,
                tokens_out=0,
                success=False,
                error=f"Connection failure: {str(ex)}"
            )
