-- Migration 002: Add password_salt and username columns safely to users table
ALTER TABLE users ADD COLUMN password_salt TEXT NOT NULL DEFAULT '';
ALTER TABLE users ADD COLUMN username TEXT DEFAULT NULL;
