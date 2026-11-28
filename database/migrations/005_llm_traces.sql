-- Migration 005: LLM Observability & Trace Logger Table (Phase 5)
CREATE TABLE IF NOT EXISTS llm_traces (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    user_id INTEGER,
    level INTEGER,
    model TEXT,
    prompt_hash TEXT,
    tokens_in INTEGER DEFAULT 0,
    tokens_out INTEGER DEFAULT 0,
    latency_ms INTEGER DEFAULT 0,
    leak_detected INTEGER DEFAULT 0,
    regenerated INTEGER DEFAULT 0,
    fallback_used INTEGER DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_llm_traces_user ON llm_traces(user_id);
CREATE INDEX IF NOT EXISTS idx_llm_traces_level ON llm_traces(level);
