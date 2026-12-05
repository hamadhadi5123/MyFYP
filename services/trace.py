"""
Observability Trace Logger for Outgrow (Phase 5, Layer 8).
Logs all LLM requests, latencies, tokens, leak detection verdicts, and fallback events
into the persistent `llm_traces` database table.
"""

import time
import hashlib
from typing import Dict, Any, List, Optional
import sqlite3
from database.connection import get_db_connection


class TraceLogger:
    """Manages audit logging and telemetry queries for LLM observability."""

    @staticmethod
    def _ensure_table(conn: sqlite3.Connection) -> None:
        """Create llm_traces table lazily on fresh databases."""
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS llm_traces (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts REAL NOT NULL,
                user_id INTEGER,
                level INTEGER NOT NULL,
                model TEXT NOT NULL,
                prompt_hash TEXT NOT NULL,
                tokens_in INTEGER DEFAULT 0,
                tokens_out INTEGER DEFAULT 0,
                latency_ms INTEGER DEFAULT 0,
                leak_detected INTEGER DEFAULT 0,
                regenerated INTEGER DEFAULT 0,
                fallback_used INTEGER DEFAULT 0,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

    @staticmethod
    def compute_hash(text: str) -> str:
        """Return truncated SHA-256 hash of a prompt string."""
        return hashlib.sha256(text.encode("utf-8", errors="ignore")).hexdigest()[:16]

    @classmethod
    def log_interaction(
        cls,
        user_id: Optional[int],
        level: int,
        model: str,
        prompt: str,
        tokens_in: int = 0,
        tokens_out: int = 0,
        latency_ms: int = 0,
        leak_detected: bool = False,
        regenerated: bool = False,
        fallback_used: bool = False,
        conn: Optional[sqlite3.Connection] = None,
    ) -> int:
        """
        Record an interaction trace into SQLite.
        Returns the inserted trace row ID.
        """
        prompt_hash = cls.compute_hash(prompt)
        ts = time.time()
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True

        try:
            with conn:
                cls._ensure_table(conn)
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO llm_traces (
                        ts, user_id, level, model, prompt_hash,
                        tokens_in, tokens_out, latency_ms,
                        leak_detected, regenerated, fallback_used
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        ts,
                        user_id,
                        int(level),
                        str(model),
                        prompt_hash,
                        int(tokens_in),
                        int(tokens_out),
                        int(latency_ms),
                        1 if leak_detected else 0,
                        1 if regenerated else 0,
                        1 if fallback_used else 0,
                    ),
                )
                return cursor.lastrowid
        finally:
            if should_close:
                conn.close()

    @classmethod
    def get_recent_traces(
        cls, limit: int = 50, conn: Optional[sqlite3.Connection] = None
    ) -> List[Dict[str, Any]]:
        """Retrieve recent traces ordered by newest first."""
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True

        try:
            cls._ensure_table(conn)
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, ts, user_id, level, model, prompt_hash,
                       tokens_in, tokens_out, latency_ms,
                       leak_detected, regenerated, fallback_used, created_at
                FROM llm_traces
                ORDER BY id DESC
                LIMIT ?;
                """,
                (limit,),
            )
            rows = cursor.fetchall()
            return [dict(r) for r in rows]
        finally:
            if should_close:
                conn.close()

    @classmethod
    def get_summary_metrics(
        cls, conn: Optional[sqlite3.Connection] = None
    ) -> Dict[str, Any]:
        """Aggregate high-level observability metrics across all traces."""
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True

        try:
            cls._ensure_table(conn)
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT
                    COUNT(*) as total_traces,
                    AVG(latency_ms) as avg_latency_ms,
                    SUM(tokens_in) as total_tokens_in,
                    SUM(tokens_out) as total_tokens_out,
                    SUM(leak_detected) as total_leaks,
                    SUM(regenerated) as total_regenerated,
                    SUM(fallback_used) as total_fallbacks
                FROM llm_traces;
                """
            )
            row = cursor.fetchone()
            if not row or row["total_traces"] == 0:
                return {
                    "total_traces": 0,
                    "avg_latency_ms": 0.0,
                    "total_tokens_in": 0,
                    "total_tokens_out": 0,
                    "total_leaks": 0,
                    "total_regenerated": 0,
                    "total_fallbacks": 0,
                    "leak_prevention_rate": 100.0,
                }

            total = row["total_traces"]
            leaks = row["total_leaks"] or 0
            leak_rate = (leaks / total) * 100.0 if total > 0 else 0.0

            return {
                "total_traces": total,
                "avg_latency_ms": round(row["avg_latency_ms"] or 0.0, 1),
                "total_tokens_in": row["total_tokens_in"] or 0,
                "total_tokens_out": row["total_tokens_out"] or 0,
                "total_leaks": leaks,
                "total_regenerated": row["total_regenerated"] or 0,
                "total_fallbacks": row["total_fallbacks"] or 0,
                "leak_prevention_rate": round(100.0 - leak_rate, 2),
            }
        finally:
            if should_close:
                conn.close()
