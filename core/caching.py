"""
Semantic and Normalized Query Caching for DataMind.
Reduces token costs and latency by caching responses to identical or normalized analytical queries:
1. Canonical query normalization (stripping punctuation, casing, stop-words).
2. Key hashing over (normalized_query, skill_code, autonomy_level, dataset_id).
3. Persistent SQLite storage with hit counters and telemetry.
"""

import hashlib
import re
import sqlite3
from typing import Optional, Dict, Any


def normalize_query(query: str) -> str:
    """Standardizes query text for normalized cache matching."""
    text = query.lower().strip()
    # Strip common punctuation
    text = re.sub(r"[?!.,;:_]", " ", text)
    # Collapse multiple whitespaces
    return re.sub(r"\s+", " ", text).strip()


class QueryCacheManager:
    """Manages persistent caching of analytical co-pilot responses."""

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self._ensure_table()

    def _ensure_table(self) -> None:
        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS query_cache (
                    cache_key TEXT PRIMARY KEY,
                    skill_code TEXT NOT NULL,
                    autonomy_level INTEGER NOT NULL,
                    dataset_id INTEGER,
                    normalized_query TEXT NOT NULL,
                    response_text TEXT NOT NULL,
                    hits INTEGER NOT NULL DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_accessed TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

    def _generate_key(
        self,
        query: str,
        skill_code: str,
        autonomy_level: int,
        dataset_id: Optional[int] = None
    ) -> str:
        norm = normalize_query(query)
        raw = f"{norm}|{skill_code}|{autonomy_level}|{dataset_id or 'none'}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def get(
        self,
        query: str,
        skill_code: str,
        autonomy_level: int,
        dataset_id: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        """Look up response from cache."""
        key = self._generate_key(query, skill_code, autonomy_level, dataset_id)
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM query_cache WHERE cache_key = ?
        """, (key,))
        row = cursor.fetchone()
        if not row:
            return None

        # Increment hit count
        with self.conn:
            self.conn.execute("""
                UPDATE query_cache
                SET hits = hits + 1, last_accessed = CURRENT_TIMESTAMP
                WHERE cache_key = ?
            """, (key,))

        return {
            "cache_key": key,
            "response": row["response_text"] if isinstance(row, sqlite3.Row) else row[5],
            "hits": (row["hits"] if isinstance(row, sqlite3.Row) else row[6]) + 1,
            "is_cache_hit": True
        }

    def set(
        self,
        query: str,
        skill_code: str,
        autonomy_level: int,
        response_text: str,
        dataset_id: Optional[int] = None
    ) -> str:
        """Store response in cache."""
        key = self._generate_key(query, skill_code, autonomy_level, dataset_id)
        norm = normalize_query(query)
        with self.conn:
            self.conn.execute("""
                INSERT INTO query_cache
                (cache_key, skill_code, autonomy_level, dataset_id, normalized_query, response_text, hits)
                VALUES (?, ?, ?, ?, ?, ?, 1)
                ON CONFLICT(cache_key) DO UPDATE SET
                    response_text = excluded.response_text,
                    last_accessed = CURRENT_TIMESTAMP
            """, (key, skill_code, autonomy_level, dataset_id, norm, response_text))
        return key
