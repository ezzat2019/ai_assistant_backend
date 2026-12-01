-- Password reset OTPs (hashed). Safe to run repeatedly.
-- Run:
--   psql -h 127.0.0.1 -U postgres -d ai_assistant_db -f sql/migrations/002_password_reset_tokens.sql

BEGIN;

CREATE TABLE IF NOT EXISTS public.password_reset_tokens (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    code_hash CHAR(64) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ NOT NULL,
    used_at TIMESTAMPTZ,
    attempts INTEGER NOT NULL DEFAULT 0,
    CONSTRAINT password_reset_tokens_attempts_nonneg CHECK (attempts >= 0)
);

CREATE INDEX IF NOT EXISTS idx_password_reset_tokens_user_id
    ON public.password_reset_tokens (user_id);

CREATE INDEX IF NOT EXISTS idx_password_reset_tokens_user_active
    ON public.password_reset_tokens (user_id)
    WHERE used_at IS NULL;

COMMIT;
