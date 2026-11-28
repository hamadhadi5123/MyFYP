"""
Unit tests for Multilingual Language Detection and Mirroring in DataMind AI Co-Pilot.
Tests:
- Roman Urdu detection
- Urdu script detection
- English detection
- Language-specific system prompt injection
- Query-sensitive explanation cache
- Scaffolding fallback language alignment
"""

import pytest
from ai.language_detector import LanguageDetector
from ai.prompts import PromptBuilder
from ai.router import ModelRouter
from ai.cache import ExplanationCache
from database.connection import get_db_connection
from services.app_service import AppService


def test_language_detector_roman_urdu():
    queries = [
        "ExamScore me missing values ke liye Mean ki jagah Median kyun use karte hain?",
        "is question ka solution kya hai",
        "batao",
        "kese karna hai yeh step?",
        "yeh error aa raha hai",
        "kya median se outliers handle hotay hain?",
        "mujhe samjhao",
        "fillna kaise lagana hai",
    ]
    for q in queries:
        assert LanguageDetector.detect(q) == "roman_urdu", f"Failed on: {q}"
        assert LanguageDetector.is_roman_urdu(q) is True


def test_language_detector_urdu_script():
    queries = [
        "کیوں میڈین استعمال کرتے ہیں؟",
        "اس مسئلے کو کیسے حل کریں؟",
        "مسنگ ویلیوز فل کرنے کا طریقہ بتائیں",
    ]
    for q in queries:
        assert LanguageDetector.detect(q) == "ur", f"Failed on: {q}"
        assert LanguageDetector.is_urdu_script(q) is True


def test_language_detector_english():
    queries = [
        "How do I calculate median in pandas?",
        "Why use fillna with median?",
        "What is the difference between mean and median?",
        "Check my code please",
        "Explain how to use median",
        "Can you verify my solution?",
    ]
    for q in queries:
        assert LanguageDetector.detect(q) == "en", f"Failed on: {q}"


def test_prompt_builder_multilingual_directive():
    prompt = PromptBuilder.build_system_prompt(1, "S1", modality="causal")
    assert "CRITICAL MULTILINGUAL & LANGUAGE-MIRRORING DIRECTIVE" in prompt
    assert "Roman Urdu" in prompt
    assert "English" in prompt
    assert "Urdu script" in prompt


def test_model_router_multilingual_keywords():
    # Roman Urdu reasoning questions should route to cloud reasoning
    route1 = ModelRouter.route("Median kyun use karte hain?", skill_code="S1", autonomy_level=1, has_cloud_key=True)
    assert route1 == "cloud_reasoning"

    route2 = ModelRouter.route("Is ki waja samjhao", skill_code="S1", autonomy_level=1, has_cloud_key=True)
    assert route2 == "cloud_reasoning"


def test_query_sensitive_explanation_cache():
    conn = get_db_connection(":memory:")
    ExplanationCache.clear(conn)

    # Cache for Roman Urdu query
    q_roman = "is ka solution kya hai"
    resp_roman = "Roman Urdu Subgoal Response"
    ExplanationCache.set("S1", "causal", resp_roman, "sigA", conn=conn, query=q_roman)

    # Cache for English query
    q_en = "what is the solution"
    resp_en = "English Subgoal Response"
    ExplanationCache.set("S1", "causal", resp_en, "sigA", conn=conn, query=q_en)

    # Check that they do not overwrite each other
    assert ExplanationCache.get("S1", "causal", "sigA", conn=conn, query=q_roman) == resp_roman
    assert ExplanationCache.get("S1", "causal", "sigA", conn=conn, query=q_en) == resp_en

    # Different query with same skill/modality should miss cache
    assert ExplanationCache.get("S1", "causal", "sigA", conn=conn, query="another question") is None
    conn.close()


def test_pedagogical_fallback_languages():
    svc = AppService()

    # Roman Urdu fallback at Level 1
    fallback_roman = svc._generate_pedagogical_fallback("S1", 1, "causal", query="batao kaise karein")
    assert "Is analytical objective ko solve karne ke liye" in fallback_roman
    assert "Subgoal A" in fallback_roman

    # English fallback at Level 1
    fallback_en = svc._generate_pedagogical_fallback("S1", 1, "causal", query="How to solve this step?")
    assert "To solve this analytical objective" in fallback_en
    assert "Subgoal A" in fallback_en

    # Urdu script fallback at Level 1
    fallback_ur = svc._generate_pedagogical_fallback("S1", 1, "causal", query="کیسے حل کریں؟")
    assert "اس مسئلے کو حل کرنے کے لیے" in fallback_ur
