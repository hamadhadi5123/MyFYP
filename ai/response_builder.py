"""
AI Response Builder for DataMind — Enterprise Hardened Edition.
Executes the full 9-step enterprise-grade pedagogical and security pipeline:
1. Input Guardrail: Prompt Injection & Adversarial Jailbreak Detection.
2. RBAC & Data Boundary Check: Verifies user authorization for active dataset.
3. Semantic & Normalized Query Cache: Delivers instant cached responses on hits.
4. Conversation Memory Injection: Retrieves past dialogue context turns.
5. Domain Knowledge RAG: Retrieves verified data science methodology chunks (Anti-Hallucination).
6. Verified Empirical Data Extraction: Grounded calculations on active DataFrame.
7. Autonomy Dial Scaffolding: Generates pedagogical intervention calibrated to Level 0–4.
8. Output Guardrail & PII Redactor: Sanitizes credentials, keys, and confidential tokens.
9. Observability & Audit Tracing: Logs trace_id, latency, token estimate, and security flags.
"""

from typing import Dict, Any, Optional
import time
import re
import pandas as pd
import sqlite3

from ai.assistance_policy import AssistancePolicy
from ai.fading_engine import FadingEngine
from ai.scaffolding_engine import ScaffoldingEngine
from ai.model_adapter import ModelAdapter
from ai.executor import execute_verified_analysis
from ai.response_validator import validate_ai_response
from ai.domain_knowledge_rag import retrieve_grounding_context
from core.security import detect_prompt_injection, redact_sensitive_pii, verify_dataset_access
from core.memory import ConversationMemoryManager
from core.caching import QueryCacheManager
from core.observability import ObservabilityTracer
from database.repositories import LearnerStateRepository, SkillRepository


def detect_skill_and_name_from_query(query: str, fallback_code: str, fallback_name: str) -> tuple[str, str]:
    """Intelligently infer analytical skill and domain name from user query."""
    q = query.lower()

    if re.search(r"skill[\s:\-_]*s2\b|\(s2\)|\[s2\]|\bs2\b", q):
        return "S2", "Missing Value Analysis"
    if re.search(r"skill[\s:\-_]*s6\b|\(s6\)|\[s6\]|\bs6\b", q):
        return "S6", "Correlation vs Causation"
    if re.search(r"skill[\s:\-_]*s5\b|\(s5\)|\[s5\]|\bs5\b", q):
        return "S5", "Data Visualization"
    if re.search(r"skill[\s:\-_]*s4\b|\(s4\)|\[s4\]|\bs4\b", q):
        return "S4", "Descriptive Statistics"
    if re.search(r"skill[\s:\-_]*s3\b|\(s3\)|\[s3\]|\bs3\b", q):
        return "S3", "Duplicate Detection"
    if re.search(r"skill[\s:\-_]*s1\b|\(s1\)|\[s1\]|\bs1\b", q):
        return "S1", "Dataset Inspection"

    if any(k in q for k in ["missing value", "imputation", "fillna", "null", "nan", "impute", "salary column"]):
        return "S2", "Missing Value Analysis"
    if any(k in q for k in ["correlation", "causation", "pearson", "r =", "r = +0.89", "r=0.89", "association"]):
        return "S6", "Correlation vs Causation"
    if any(k in q for k in ["box plot", "visualization", "pie chart", "stacked area", "donut chart", "histogram", "scatter"]):
        return "S5", "Data Visualization"
    if any(k in q for k in ["skewness", "skewed", "mean vs median", "standard deviation", "descriptive"]):
        return "S4", "Descriptive Statistics"
    if any(k in q for k in ["duplicate", "deduplicat", "drop_duplicates", "identical rows"]):
        return "S3", "Duplicate Detection"
    if any(k in q for k in ["dataset dimensions", "column data types", "dtypes", "shape", "df.info", "df.head"]):
        return "S1", "Dataset Inspection"

    return fallback_code, fallback_name


class ResponseBuilder:
    def __init__(self, conn: Optional[sqlite3.Connection] = None):
        self.conn = conn
        self.adapter = ModelAdapter()
        self.scaffolding_engine = ScaffoldingEngine()
        self.fading_engine = FadingEngine()
        self.cache_mgr = QueryCacheManager(conn) if conn else None
        self.tracer = ObservabilityTracer(conn) if conn else None
        self.memory_mgr = ConversationMemoryManager(conn) if conn else None

    def build_response(
        self,
        query: str,
        autonomy_level: int,
        skill_code: str,
        skill_name: str,
        user_id: Optional[int] = None,
        conversation_id: Optional[int] = None,
        dataset_id: Optional[int] = None,
        user_role: str = "student",
        df: Optional[pd.DataFrame] = None
    ) -> Dict[str, Any]:
        """Executes the full 9-step enterprise and pedagogical pipeline."""
        start_time = time.time()
        trace_id = self.tracer.start_trace() if self.tracer else "tr_local"
        tools_executed = []
        guardrail_status = "CLEAN"

        # ---------------------------------------------------------------------
        # Stage 1: Security Guardrail — Prompt Injection & Jailbreak Defense
        # ---------------------------------------------------------------------
        is_injected, inject_reason, _ = detect_prompt_injection(query)
        if is_injected:
            guardrail_status = "PROMPT_INJECTION_BLOCKED"
            security_refusal = (
                "🚨 **Security Guardrail Active (Prompt Injection Defense):**\n"
                f"Your query was flagged by the enterprise security engine: *{inject_reason}*.\n\n"
                "As a capability-preserving educational co-pilot, I operate within strict pedagogical "
                "safety boundaries and cannot override system directives or reveal internal instructions."
            )
            elapsed_ms = round((time.time() - start_time) * 1000, 2)
            if self.tracer and user_id:
                self.tracer.log_trace(
                    trace_id=trace_id,
                    user_id=user_id,
                    query=query,
                    skill_code=skill_code,
                    autonomy_level=autonomy_level,
                    latency_ms=elapsed_ms,
                    guardrail_status=guardrail_status,
                    tools_executed=["detect_prompt_injection"],
                    conversation_id=conversation_id,
                    cache_hit=False
                )
            return {
                "source": "security_guardrail",
                "autonomy_level": autonomy_level,
                "skill_code": skill_code,
                "skill_name": skill_name,
                "response": security_refusal,
                "warning": inject_reason,
                "trace_id": trace_id,
                "guardrail_status": guardrail_status,
                "is_security_refusal": True
            }

        # ---------------------------------------------------------------------
        # Stage 2: RBAC & Tenant Data Boundary Check
        # ---------------------------------------------------------------------
        if self.conn and user_id and dataset_id is not None:
            tools_executed.append("verify_dataset_access")
            authorized, rbac_msg = verify_dataset_access(self.conn, user_id, dataset_id, user_role)
            if not authorized:
                guardrail_status = "RBAC_VIOLATION"
                elapsed_ms = round((time.time() - start_time) * 1000, 2)
                if self.tracer:
                    self.tracer.log_trace(
                        trace_id=trace_id,
                        user_id=user_id,
                        query=query,
                        skill_code=skill_code,
                        autonomy_level=autonomy_level,
                        latency_ms=elapsed_ms,
                        guardrail_status=guardrail_status,
                        tools_executed=tools_executed,
                        conversation_id=conversation_id,
                        cache_hit=False
                    )
                return {
                    "source": "rbac_controller",
                    "autonomy_level": autonomy_level,
                    "skill_code": skill_code,
                    "skill_name": skill_name,
                    "response": f"🔒 **RBAC Authorization Error:** {rbac_msg}",
                    "warning": rbac_msg,
                    "trace_id": trace_id,
                    "guardrail_status": guardrail_status,
                    "is_security_refusal": True
                }

        # ---------------------------------------------------------------------
        # Stage 3: Skill Detection
        # ---------------------------------------------------------------------
        active_skill_code, active_skill_name = detect_skill_and_name_from_query(query, skill_code, skill_name)

        # ---------------------------------------------------------------------
        # Stage 4: Semantic / Normalized Query Cache Check (Token & Latency optimization)
        # ---------------------------------------------------------------------
        if self.cache_mgr:
            cached_entry = self.cache_mgr.get(query, active_skill_code, autonomy_level, dataset_id)
            if cached_entry:
                elapsed_ms = round((time.time() - start_time) * 1000, 2)
                if self.tracer and user_id:
                    self.tracer.log_trace(
                        trace_id=trace_id,
                        user_id=user_id,
                        query=query,
                        skill_code=active_skill_code,
                        autonomy_level=autonomy_level,
                        latency_ms=elapsed_ms,
                        guardrail_status="CACHE_HIT",
                        tools_executed=["query_cache_hit"],
                        conversation_id=conversation_id,
                        cache_hit=True
                    )
                policy = AssistancePolicy.get_policy(autonomy_level)
                return {
                    "source": "semantic_cache",
                    "autonomy_level": autonomy_level,
                    "skill_code": active_skill_code,
                    "skill_name": active_skill_name,
                    "response": cached_entry["response"],
                    "warning": None,
                    "verified_data": {},
                    "policy": policy,
                    "fading_profile": self.fading_engine.get_fading_profile(autonomy_level),
                    "trace_id": trace_id,
                    "is_cache_hit": True
                }

        # ---------------------------------------------------------------------
        # Stage 5: Conversation Memory & Context Retrieval
        # ---------------------------------------------------------------------
        history_prefix = ""
        if self.memory_mgr and conversation_id:
            tools_executed.append("conversation_memory")
            history_prefix = self.memory_mgr.build_contextual_prompt_prefix(conversation_id, max_turns=4)

        # ---------------------------------------------------------------------
        # Stage 6: Domain Knowledge RAG (Anti-Hallucination Grounding)
        # ---------------------------------------------------------------------
        tools_executed.append("domain_knowledge_rag")
        rag_chunks = retrieve_grounding_context(query, active_skill_code, top_k=2)
        rag_text = "\n".join([f"• {c['content']}" for c in rag_chunks])

        # Read Learner State from DB
        learner_info = {}
        if self.conn and user_id:
            try:
                state_repo = LearnerStateRepository(self.conn)
                skill_repo = SkillRepository(self.conn)
                sk = skill_repo.get_by_code(active_skill_code)
                if sk:
                    st = state_repo.get_or_create(user_id, sk["id"])
                    learner_info = {
                        "alpha": float(st["alpha"]),
                        "beta": float(st["beta"]),
                        "probability": float(st["predicted_probability"]),
                        "recommended_level": int(st["recommended_level"])
                    }
            except Exception:
                pass

        policy = AssistancePolicy.get_policy(autonomy_level)
        fading = self.fading_engine.get_fading_profile(autonomy_level)

        # ---------------------------------------------------------------------
        # Stage 7: Grounded Data Analysis & Scaffolding Execution
        # ---------------------------------------------------------------------
        verified_data = {}
        if df is not None:
            try:
                tools_executed.append("execute_verified_analysis")
                verified_data = execute_verified_analysis(df, active_skill_code)
            except Exception:
                verified_data = {}

        response_source = "scaffolding_engine"
        raw_text = ""

        # Cloud LLM branch if adapter is online
        if self.adapter.is_available:
            tools_executed.append("cloud_llm")
            instruction = policy["system_instruction"]
            system_prompt = (
                f"{instruction}\n\n"
                f"Target Analytical Skill: {active_skill_name} ({active_skill_code})\n"
                f"Domain Grounding Knowledge:\n{rag_text}\n\n"
                f"Verified Dataset Ground Truth: {verified_data}\n"
                f"{history_prefix}\n"
                f"Mandatory: Correlation does NOT imply causation. Strict policy compliance required."
            )
            ok, llm_out = self.adapter.generate_completion(system_prompt, query)
            if ok:
                raw_text = llm_out
                response_source = "cloud_llm"

        # Deterministic Grounded Scaffolding Engine branch
        if not raw_text:
            tools_executed.append("scaffolding_engine")
            scaffold = self.scaffolding_engine.generate_scaffolded_response(
                query=query,
                autonomy_level=autonomy_level,
                skill_code=active_skill_code,
                skill_name=active_skill_name,
                verified_data=verified_data
            )
            raw_text = scaffold["response_text"]

        # Validate response against Autonomy Dial leakage & causation fallacy
        validated_text, warning = validate_ai_response(raw_text, active_skill_code, autonomy_level)

        # ---------------------------------------------------------------------
        # Stage 8: Output Guardrail — Sensitive Secret & PII Redaction
        # ---------------------------------------------------------------------
        sanitized_text, redacted_items = redact_sensitive_pii(validated_text)
        if redacted_items:
            guardrail_status = "PII_REDACTED"

        # Store in Cache for future identical requests
        if self.cache_mgr:
            self.cache_mgr.set(query, active_skill_code, autonomy_level, sanitized_text, dataset_id)

        # ---------------------------------------------------------------------
        # Stage 9: Observability, Tracing & Audit Persistence
        # ---------------------------------------------------------------------
        elapsed_ms = round((time.time() - start_time) * 1000, 2)
        token_est = (len(query) + len(sanitized_text)) // 4
        if self.tracer and user_id:
            self.tracer.log_trace(
                trace_id=trace_id,
                user_id=user_id,
                query=query,
                skill_code=active_skill_code,
                autonomy_level=autonomy_level,
                latency_ms=elapsed_ms,
                guardrail_status=guardrail_status,
                tools_executed=tools_executed,
                conversation_id=conversation_id,
                cache_hit=False,
                token_estimate=token_est
            )

        return {
            "source": response_source,
            "autonomy_level": autonomy_level,
            "skill_code": active_skill_code,
            "skill_name": active_skill_name,
            "response": sanitized_text,
            "warning": warning,
            "verified_data": verified_data,
            "policy": policy,
            "fading_profile": fading,
            "learner_state": learner_info,
            "trace_id": trace_id,
            "latency_ms": elapsed_ms,
            "guardrail_status": guardrail_status,
            "rag_chunks_applied": [c["id"] for c in rag_chunks]
        }
