-- ============================================================
-- Daffo Buddy — UniPilot File MCP
-- Initial Database Schema (Supabase PostgreSQL)
-- Migration: 001_init.sql
-- ============================================================

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ============================================================
-- users
-- One row per Telegram user. Created automatically on /start.
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    telegram_id     BIGINT UNIQUE NOT NULL,
    username        TEXT,
    full_name       TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- knowledge_bases
-- Each user gets exactly one Knowledge Base with a unique
-- human-readable Knowledge ID (e.g. UNI-A8F21).
-- ============================================================
CREATE TABLE IF NOT EXISTS knowledge_bases (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id        UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    knowledge_id    TEXT UNIQUE NOT NULL,       -- e.g. UNI-A8F21
    visibility      TEXT NOT NULL DEFAULT 'private'
                    CHECK (visibility IN ('private', 'shared', 'public')),
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- courses
-- User-defined courses within a knowledge base.
-- ============================================================
CREATE TABLE IF NOT EXISTS courses (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    knowledge_base_id UUID NOT NULL REFERENCES knowledge_bases(id) ON DELETE CASCADE,
    owner_id        UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    course_code     TEXT NOT NULL,              -- e.g. CSE215
    course_name     TEXT NOT NULL,              -- e.g. Data Structures
    semester        TEXT,                       -- e.g. Spring 2025
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (knowledge_base_id, course_code)
);

-- ============================================================
-- files
-- Academic files uploaded via Telegram Bot.
-- Original files live in Telegram; only references stored here.
-- ============================================================
CREATE TABLE IF NOT EXISTS files (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id            UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    knowledge_base_id   UUID NOT NULL REFERENCES knowledge_bases(id) ON DELETE CASCADE,
    course_id           UUID NOT NULL REFERENCES courses(id) ON DELETE CASCADE,

    -- Telegram storage references (do NOT expose bot token to AI)
    telegram_file_id    TEXT NOT NULL,
    telegram_chat_id    BIGINT NOT NULL,
    telegram_message_id BIGINT NOT NULL,

    -- File information
    file_name           TEXT NOT NULL,
    mime_type           TEXT NOT NULL,
    file_size_bytes     BIGINT DEFAULT 0,

    -- Academic metadata
    exam_type           TEXT NOT NULL
                        CHECK (exam_type IN ('midterm', 'final', 'both', 'quiz', 'other')),
    file_category       TEXT NOT NULL
                        CHECK (file_category IN (
                            'lecture_slide', 'class_note', 'previous_question',
                            'assignment', 'lab_report', 'book_reference', 'other'
                        )),
    topic               TEXT,                  -- optional freeform tag

    uploaded_at         TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_files_knowledge_base ON files(knowledge_base_id);
CREATE INDEX IF NOT EXISTS idx_files_course ON files(course_id);
CREATE INDEX IF NOT EXISTS idx_files_exam_type ON files(exam_type);
CREATE INDEX IF NOT EXISTS idx_files_category ON files(file_category);

-- ============================================================
-- oauth_sessions
-- Stores pending OAuth authorize requests (Telegram Approve flow).
-- Short-lived: cleaned up once approved or expired.
-- ============================================================
CREATE TABLE IF NOT EXISTS oauth_sessions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    -- OAuth standard fields
    state           TEXT UNIQUE NOT NULL,       -- random CSRF token
    code            TEXT UNIQUE,                -- auth code (set after Telegram Approve)
    code_challenge  TEXT NOT NULL,              -- PKCE S256 challenge
    client_id       TEXT NOT NULL,              -- e.g. 'chatgpt' or 'gemini'
    redirect_uri    TEXT NOT NULL,
    scope           TEXT DEFAULT 'read',
    -- Which user is authorizing
    knowledge_id    TEXT,                       -- filled when user enters Knowledge ID
    user_id         UUID REFERENCES users(id) ON DELETE CASCADE,
    -- Status
    status          TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'approved', 'denied', 'used')),
    -- Telegram message to update (for Approve/Deny buttons)
    telegram_notify_msg_id BIGINT,
    expires_at      TIMESTAMPTZ NOT NULL,       -- typically now() + 10 minutes
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- access_tokens
-- Issued JWT refresh token hashes + metadata for revocation.
-- (Access tokens are short-lived JWTs; only refresh tokens stored.)
-- ============================================================
CREATE TABLE IF NOT EXISTS access_tokens (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    knowledge_base_id UUID NOT NULL REFERENCES knowledge_bases(id) ON DELETE CASCADE,
    -- Store ONLY the SHA-256 hash of the refresh token
    refresh_token_hash TEXT UNIQUE NOT NULL,
    client_id       TEXT NOT NULL,              -- e.g. 'chatgpt', 'gemini', 'claude'
    scope           TEXT DEFAULT 'read',
    issued_at       TIMESTAMPTZ DEFAULT NOW(),
    expires_at      TIMESTAMPTZ NOT NULL,
    revoked         BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX IF NOT EXISTS idx_tokens_user ON access_tokens(user_id);
CREATE INDEX IF NOT EXISTS idx_tokens_hash ON access_tokens(refresh_token_hash);

-- ============================================================
-- share_permissions
-- Controls who can read a knowledge base (for 'shared' visibility).
-- ============================================================
CREATE TABLE IF NOT EXISTS share_permissions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    knowledge_base_id   UUID NOT NULL REFERENCES knowledge_bases(id) ON DELETE CASCADE,
    shared_with_user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    -- OR a one-time share code (for sharing a link)
    share_code          TEXT UNIQUE,
    permission          TEXT NOT NULL DEFAULT 'read'
                        CHECK (permission IN ('read')),
    expires_at          TIMESTAMPTZ,            -- null = never expires
    created_at          TIMESTAMPTZ DEFAULT NOW()
);
