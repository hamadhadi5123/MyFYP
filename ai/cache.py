"""
Explanation Cache for Outgrow (Phase 5, Layer 6).
Provides semantic and normalized caching for pedagogical explanations.
Keyed by (skill_code, modality, dataset_signature).
Reduces redundant LLM latency and API token expenditure.
"""

import time
import hashlib
from typing import Optional, Dict, Any
import sqlite3
from database.connection import get_db_connection


class ExplanationCache:
    """Persistent SQLite-backed cache for pedagogical explanations."""

    @classmethod
    def _ensure_cache_table(cls, conn: sqlite3.Connection) -> None:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS explanation_cache (
                    cache_key TEXT PRIMARY KEY,
                    skill_code TEXT NOT NULL,
                    modality TEXT NOT NULL,
                    dataset_sig TEXT NOT NULL,
                    explanation TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    expires_at REAL NOT NULL,
                    hit_count INTEGER DEFAULT 0
                );
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_exp_cache_skill ON explanation_cache(skill_code, modality);"
            )

    @classmethod
    def _make_key(
        cls,
        skill_code: str,
        modality: str,
        dataset_signature: str,
        query: str = "",
        autonomy_level: Optional[int] = None,
        user_role: str = "",
    ) -> str:
        raw = f"v2:{skill_code.strip().upper()}:{modality.strip().lower()}:{dataset_signature.strip()}"
        if autonomy_level is not None:
            raw += f":lvl{int(autonomy_level)}"
        if user_role and user_role.strip():
            raw += f":{user_role.strip().lower()}"
        if query and query.strip():
            raw += f":{query.strip().lower()}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @classmethod
    def get(
        cls,
        skill_code: str,
        modality: str,
        dataset_signature: str = "default",
        conn: Optional[sqlite3.Connection] = None,
        query: str = "",
        autonomy_level: Optional[int] = None,
        user_role: str = "",
    ) -> Optional[str]:
        """Look up cached explanation if valid and not expired."""
        cache_key = cls._make_key(
            skill_code,
            modality,
            dataset_signature,
            query=query,
            autonomy_level=autonomy_level,
            user_role=user_role,
        )
        now = time.time()
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True

        try:
            cls._ensure_cache_table(conn)
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT explanation, expires_at FROM explanation_cache
                WHERE cache_key = ?;
                """,
                (cache_key,),
            )
            row = cursor.fetchone()
            if not row:
                return None

            if row["expires_at"] < now:
                # Expired
                with conn:
                    conn.execute("DELETE FROM explanation_cache WHERE cache_key = ?;", (cache_key,))
                return None

            # Increment hit count
            with conn:
                conn.execute(
                    "UPDATE explanation_cache SET hit_count = hit_count + 1 WHERE cache_key = ?;",
                    (cache_key,),
                )
            return row["explanation"]
        finally:
            if should_close:
                conn.close()

    @classmethod
    def set(
        cls,
        skill_code: str,
        modality: str,
        explanation: str,
        dataset_signature: str = "default",
        ttl_hours: int = 168,  # Default 7 days
        conn: Optional[sqlite3.Connection] = None,
        query: str = "",
        autonomy_level: Optional[int] = None,
        user_role: str = "",
    ) -> None:
        """Store explanation in persistent cache."""
        cache_key = cls._make_key(
            skill_code,
            modality,
            dataset_signature,
            query=query,
            autonomy_level=autonomy_level,
            user_role=user_role,
        )
        now = time.time()
        expires_at = now + (ttl_hours * 3600)
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True

        try:
            cls._ensure_cache_table(conn)
            with conn:
                conn.execute(
                    """
                    INSERT INTO explanation_cache (
                        cache_key, skill_code, modality, dataset_sig, explanation, created_at, expires_at, hit_count
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 0)
                    ON CONFLICT(cache_key) DO UPDATE SET
                        explanation = excluded.explanation,
                        created_at = excluded.created_at,
                        expires_at = excluded.expires_at;
                    """,
                    (cache_key, skill_code.upper(), modality.lower(), dataset_signature, explanation, now, expires_at),
                )
        finally:
            if should_close:
                conn.close()

    @classmethod
    def clear(cls, conn: Optional[sqlite3.Connection] = None) -> int:
        """Clear all cached entries."""
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True

        try:
            cls._ensure_cache_table(conn)
            with conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM explanation_cache;")
                return cursor.rowcount
        finally:
            if should_close:
                conn.close()
