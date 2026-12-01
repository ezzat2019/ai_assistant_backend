-- Safe migration: refresh_tokens currently has 0 rows in ai_assistant_db.
-- Existing JWT-jti refresh tokens (if any in other envs) become invalid; users must re-login.
-- Run:
--   psql -h 127.0.0.1 -U postgres -d ai_assistant_db -f sql/migrations/001_user_sessions_refresh_tokens.sql

BEGIN;

-- Preserve legacy table only if it has data (safety for other environments)
DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM information_schema.tables
        WHERE table_schema = 'public' AND table_name = 'refresh_tokens'
    ) THEN
        IF (SELECT COUNT(*) FROM public.refresh_tokens) = 0 THEN
            DROP TABLE public.refresh_tokens;
        ELSE
            ALTER TABLE public.refresh_tokens RENAME TO refresh_tokens_legacy_jwt;
            RAISE NOTICE 'Renamed refresh_tokens -> refresh_tokens_legacy_jwt (had data)';
        END IF;
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS public.user_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id BIGINT NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    device_name VARCHAR(255),
    user_agent TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_used_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    idle_expires_at TIMESTAMPTZ NOT NULL,
    absolute_expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ,
    revoke_reason VARCHAR(255)
);

CREATE INDEX IF NOT EXISTS idx_user_sessions_user_id
    ON public.user_sessions (user_id);

CREATE INDEX IF NOT EXISTS idx_user_sessions_user_active
    ON public.user_sessions (user_id)
    WHERE revoked_at IS NULL;

CREATE TABLE IF NOT EXISTS public.refresh_tokens (
    id BIGSERIAL PRIMARY KEY,
    session_id UUID NOT NULL REFERENCES public.user_sessions(id) ON DELETE CASCADE,
    token_hash CHAR(64) NOT NULL,
    parent_id BIGINT REFERENCES public.refresh_tokens(id) ON DELETE SET NULL,
    replaced_by_id BIGINT REFERENCES public.refresh_tokens(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ NOT NULL,
    used_at TIMESTAMPTZ,
    CONSTRAINT refresh_tokens_token_hash_key UNIQUE (token_hash)
);

CREATE INDEX IF NOT EXISTS idx_refresh_tokens_session_id
    ON public.refresh_tokens (session_id);

CREATE INDEX IF NOT EXISTS idx_refresh_tokens_parent_id
    ON public.refresh_tokens (parent_id);

COMMIT;
