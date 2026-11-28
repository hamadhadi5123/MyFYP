"""
Multilingual Language Detector for DataMind AI Co-Pilot.
Detects user query language with high precision across:
- Roman Urdu (Pakistani Urdu transliterated into Latin/English script)
- Urdu script (اردو / Arabic script)
- English (standard data science queries)
"""

import re
from typing import Set

# Common English stopwords and technical keywords that should NEVER be counted as Roman Urdu
ENGLISH_COMMON: Set[str] = {
    "the", "is", "in", "to", "do", "no", "so", "me", "he", "be", "or", "on", "at",
    "by", "for", "with", "from", "as", "an", "are", "was", "were", "has", "have",
    "had", "will", "would", "can", "could", "should", "it", "its", "this", "that",
    "these", "those", "mean", "median", "mode", "code", "data", "dataframe", "column",
    "pandas", "python", "what", "how", "why", "where", "when", "which", "who", "please",
    "check", "my", "work", "solution", "error", "bug", "line", "test", "run", "verify",
    "null", "none", "nan", "impute", "imputation", "missing", "values", "value"
}

# Distinct Roman Urdu words that almost never appear in English data science queries
DISTINCT_ROMAN_URDU_WORDS: Set[str] = {
    # Pronouns & demonstratives
    "ye", "yeh", "wo", "woh", "iss", "uss", "mera", "meri", "mere",
    "aap", "aapka", "aapki", "apka", "apki", "hum", "ham", "mujhe", "mujhy", "tum", "tumhe",
    # Question markers
    "kya", "kia", "kyun", "kyu", "kion", "kaise", "kese", "kahan", "kidhar",
    "kab", "kitna", "kitne", "kitni", "kaun", "kon",
    # Verbs and auxiliaries
    "hai", "hain", "hein", "hoga", "hogi", "hoge", "tha", "thi", "karein", "karen", "karo",
    "karna", "karta", "karti", "karte", "diya", "dia", "liya", "lia", "hota", "hoti", "hotay",
    "samjhao", "samjhain", "batao", "batayein", "daikho", "dekho", "chahiye", "chahta", "chahti",
    "aata", "aati", "aaye", "gaya", "gaye", "kare", "kaho", "bol", "jawab", "sawal", "bhai", "yaar",
    "krna", "kren", "btao", "smjh", "smjhao", "rakhein", "rakho", "dein", "dain", "dalo",
    # Particles, conjunctions & adverbs
    "mein", "mai", "aur", "bhi", "tou", "nahi", "nhn", "wala", "wali", "wale", "bohat",
    "zyada", "shukriya", "theek", "thik", "kuch", "sirf", "pehla", "pehli", "pehle",
    "jagah", "waja", "wajah", "farq", "behtar", "sahi", "galat", "acha", "achi", "karna"
} - ENGLISH_COMMON


class LanguageDetector:
    """Detects if a user query is in Roman Urdu, Urdu script, or English."""

    @classmethod
    def detect(cls, text: str) -> str:
        """
        Returns:
            'ur': Urdu script (Perso-Arabic)
            'roman_urdu': Roman Urdu (Latin script transliteration)
            'en': English (default)
        """
        if not text or not text.strip():
            return "en"

        # 1. Check for Urdu / Arabic script
        if re.search(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]", text):
            return "ur"

        # 2. Extract alphabetical words
        words = set(re.findall(r"[a-zA-Z]+", text.lower()))
        if not words:
            return "en"

        ur_matches = words.intersection(DISTINCT_ROMAN_URDU_WORDS)
        en_matches = words.intersection(ENGLISH_COMMON)

        # 3. Disambiguate Roman Urdu vs English
        if len(ur_matches) >= 1:
            # Strong Roman Urdu signals
            strong_signals = {
                "kya", "kia", "kyun", "kyu", "kion", "kaise", "kese", "yeh", "hai",
                "hain", "hein", "batao", "samjhao", "karna", "karte", "karein", "mein"
            }
            if words.intersection(strong_signals):
                return "roman_urdu"

            if len(ur_matches) >= len(en_matches) or len(ur_matches) >= 2:
                return "roman_urdu"

        return "en"

    @classmethod
    def is_roman_urdu(cls, text: str) -> bool:
        return cls.detect(text) == "roman_urdu"

    @classmethod
    def is_urdu_script(cls, text: str) -> bool:
        return cls.detect(text) == "ur"
