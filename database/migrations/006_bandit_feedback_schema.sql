-- Migration 006: Add missing columns to explanation_feedback for Part B Multi-Modality Deck
-- Ensures schema compatibility across legacy and fresh SQLite databases

ALTER TABLE explanation_feedback ADD COLUMN skill_code TEXT DEFAULT 'S1';
ALTER TABLE explanation_feedback ADD COLUMN modality TEXT DEFAULT 'procedural';
ALTER TABLE explanation_feedback ADD COLUMN clicked_helpful INTEGER NOT NULL DEFAULT 1;
ALTER TABLE explanation_feedback ADD COLUMN unassisted_success INTEGER DEFAULT NULL;
