-- Migration 004: Add study arm, user roles, and explanation feedback tables
ALTER TABLE users ADD COLUMN study_arm TEXT NOT NULL DEFAULT 'treatment';
ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'student';

CREATE TABLE IF NOT EXISTS explanation_feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    skill_code TEXT NOT NULL,
    modality TEXT NOT NULL,
    clicked_helpful INTEGER NOT NULL DEFAULT 1,
    unassisted_success INTEGER DEFAULT NULL,
    timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS assessment_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    participant_id TEXT NOT NULL,
    assessment_type TEXT NOT NULL,
    skill_id INTEGER,
    score REAL NOT NULL,
    total_score REAL NOT NULL,
    assessed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS audit_traces (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    trace_id TEXT NOT NULL UNIQUE,
    user_id INTEGER,
    query_text TEXT,
    autonomy_level INTEGER,
    skill_code TEXT,
    guardrail_status TEXT,
    sanitized_status TEXT,
    latency_ms REAL,
    tokens_estimated INTEGER,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
