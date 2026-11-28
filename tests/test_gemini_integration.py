"""
Test Google Gemini integration and Settings provider handling.
"""
import pytest
from ai.llm_client import LLMClient, KeyringVault, DEFAULT_GEMINI_ENDPOINT, DEFAULT_GEMINI_MODEL
from services.app_service import AppService


def test_gemini_client_defaults():
    client = LLMClient(provider="gemini")
    assert client.provider == "gemini"
    assert client.model == DEFAULT_GEMINI_MODEL
    assert DEFAULT_GEMINI_ENDPOINT == "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"


def test_app_service_provider_switching():
    service = AppService(":memory:")
    # Can get and set active provider
    service.set_active_provider("gemini")
    assert service.get_active_provider() == "gemini"
    service.set_active_provider("groq")
    assert service.get_active_provider() == "groq"
    service.set_active_provider("offline")
    assert service.get_active_provider() == "offline"


def test_llm_client_offline_fallback():
    client = LLMClient(provider="offline")
    res = client.generate("System", "User")
    assert res.success is False
    assert res.model == "offline_fallback"
