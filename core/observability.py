"""
Enterprise Observability, Tracing, and Audit Logging Engine for DataMind.
Tracks end-to-end execution lifecycle:
1. Unique Distributed Trace IDs per analytical exchange.
2. Latency Benchmarking (in milliseconds).
3. Tool Execution Audits (which analytical functions were dispatched).
4. Guardrail Trigger Telemetry (Input injections caught, PII redacted).
5. Token and Cost Estimation.
"""

import time
import uuid
import sqlite3
from typing import Optional, List, Dict, Any


class ObservabilityTracer:
    """Records diagnostic execution traces and security audits into SQLite."""

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self._ensure_table()

    def _ensure_table(self) -> None:
        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS audit_traces (
                    trace_id TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    conversation_id INTEGER,
                    skill_code TEXT NOT NULL,
                    autonomy_level INTEGER NOT NULL,
                    query TEXT NOT NULL,
                    latency_ms REAL NOT NULL,
                    guardrail_status TEXT NOT NULL,
                    tools_executed TEXT NOT NULL,
                    cache_hit INTEGER NOT NULL DEFAULT 0,
                    token_estimate INTEGER NOT NULL DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)

    def start_trace(self) -> str:
        """Generate a new distributed trace UUID."""
        return str(uuid.uuid4())

    def log_trace(
        self,
        trace_id: str,
        user_id: int,
        query: str,
        skill_code: str,
        autonomy_level: int,
        latency_ms: float,
        guardrail_status: str,
        tools_executed: List[str],
        conversation_id: Optional[int] = None,
        cache_hit: bool = False,
        token_estimate: int = 0
    ) -> str:
        """Persist execution trace into SQLite audit table."""
        tools_str = ",".join(tools_executed) if tools_executed else "none"
        with self.conn:
            self.conn.execute("""
                INSERT INTO audit_traces (
                    trace_id, user_id, conversation_id, skill_code, autonomy_level,
                    query, latency_ms, guardrail_status, tools_executed,
                    cache_hit, token_estimate
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                trace_id, user_id, conversation_id, skill_code, autonomy_level,
                query, latency_ms, guardrail_status, tools_str,
                1 if cache_hit else 0, token_estimate
            ))
        return trace_id

    def get_recent_traces(self, user_id: Optional[int] = None, limit: int = 20) -> List[Dict[str, Any]]:
        """Retrieve recent traces for audit inspection."""
        cursor = self.conn.cursor()
        if user_id:
            cursor.execute("""
                SELECT * FROM audit_traces WHERE user_id = ? ORDER BY created_at DESC LIMIT ?
            """, (user_id, limit))
        else:
            cursor.execute("""
                SELECT * FROM audit_traces ORDER BY created_at DESC LIMIT ?
            """, (limit,))
        return [dict(r) for r in cursor.fetchall()]
