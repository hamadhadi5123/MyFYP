"""
Provider-independent LLM Model Adapter for DataMind.
Supports cloud endpoints (Groq / OpenAI / custom HTTP) with graceful offline fallback.
"""

import os
import json
from typing import Dict, Any, Optional, Tuple
import requests
from dotenv import load_dotenv

load_dotenv()


class ModelAdapter:
    def __init__(self):
        self.api_key = os.getenv("LLM_API_KEY") or os.getenv("GROQ_API_KEY") or os.getenv("OPENAI_API_KEY")
        # Groq deprecated llama-3.1-70b-versatile; updated to active llama-3.3-70b-versatile
        self.model = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
        self.endpoint = os.getenv("LLM_ENDPOINT", "https://api.groq.com/openai/v1/chat/completions")

    @property
    def is_available(self) -> bool:
        return bool(self.api_key and len(self.api_key) > 5)

    def generate_completion(self, system_prompt: str, user_prompt: str, max_tokens: int = 800) -> Tuple[bool, str]:
        """
        Attempt cloud LLM completion. If unavailable or error, returns (False, error_or_fallback).
        """
        if not self.is_available:
            return False, "Cloud LLM API key not configured. Using pedagogical rule-based tutor engine."

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "max_tokens": max_tokens,
            "temperature": 0.3
        }

        try:
            resp = requests.post(self.endpoint, headers=headers, json=payload, timeout=12)
            if resp.status_code == 200:
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
                return True, content
            else:
                return False, f"API Error ({resp.status_code}): {resp.text[:100]}"
        except Exception as ex:
            return False, f"Network error during model call: {str(ex)}"
