"""
Dynamic Model Router for Outgrow (Phase 5, Layer 7).
Routes user queries and scaffolding generation between:
- 'local_fast': Fast local rule-based / lightweight Ollama model for simple syntax lookups and L0 templates.
- 'cloud_reasoning': High-capacity 70B reasoning model (Groq Llama 3.3 70B) for multi-step diagnosis and causal synthesis.
"""

from typing import Dict, Any, Optional
import re


class ModelRouter:
    """Intelligently routes analytical tasks based on cognitive complexity and dial level."""

    REASONING_KEYWORDS = [
        "why", "cause", "compare", "tradeoff", "interpret",
        "underfitting", "overfitting", "diagnose", "variance", "bias",
        "multivariate", "heteroscedasticity", "distributional",
        # Multilingual & Roman Urdu reasoning keywords
        "kyun", "kyu", "kion", "waja", "wajah", "farq", "muqabla",
        "samjhao", "samjhayein", "samjhana", "samajh",
        "کیوں", "وجہ", "فرق", "سمجھاؤ", "وضاحت"
    ]

    @classmethod
    def route(
        cls,
        query: str,
        skill_code: str = "S1",
        autonomy_level: int = 0,
        has_cloud_key: bool = True
    ) -> str:
        """
        Determine execution target: 'cloud_reasoning' or 'local_fast'.
        """
        if not has_cloud_key:
            return "local_fast"

        # Level 3 (Check My Work - diagnostic debugging) requires deep semantic analysis
        if autonomy_level == 3:
            return "cloud_reasoning"

        text = query.lower()
        # Complex multi-step reasoning keywords
        if any(re.search(rf"\b{kw}\b", text) for kw in cls.REASONING_KEYWORDS):
            return "cloud_reasoning"

        # Long questions (> 30 words) or multi-sentence queries
        words = text.split()
        if len(words) > 30:
            return "cloud_reasoning"

        # S4 (Group aggregation) and S6 (Feature scaling) conceptual questions
        if skill_code in ("S4", "S6") and ("which" in text or "should" in text):
            return "cloud_reasoning"

        # Otherwise, fast local engine handles direct syntax and faded templates efficiently
        return "local_fast"
