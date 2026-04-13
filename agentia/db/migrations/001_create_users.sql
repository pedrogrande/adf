-- Migration 001: Create `users` table
-- Idempotent: safe to run multiple times.
-- Applies to: postgresql+psycopg://ai:ai@localhost:5532/ai

SET search_path TO public;

CREATE TABLE IF NOT EXISTS public.users (
    id               UUID        NOT NULL DEFAULT gen_random_uuid(),
    email            TEXT        NOT NULL,
    display_name     TEXT        NOT NULL,
    hashed_password  TEXT,
    auth_provider    TEXT,
    auth_provider_id TEXT,
    is_active        BOOLEAN     NOT NULL DEFAULT TRUE,
    deactivated_at   TIMESTAMPTZ,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_active_at   TIMESTAMPTZ,

    CONSTRAINT users_pkey
        PRIMARY KEY (id),

    CONSTRAINT users_email_key
        UNIQUE (email),

    CONSTRAINT users_email_lowercase_check
        CHECK (email = lower(email)),

    CONSTRAINT users_auth_method_check
        CHECK (hashed_password IS NOT NULL OR auth_provider IS NOT NULL),

    CONSTRAINT users_oauth_provider_id_check
        CHECK (auth_provider IS NULL OR auth_provider_id IS NOT NULL)
);

-- Partial unique index: one OAuth identity maps to at most one account.
-- NULL auth_provider rows (password-only users) are excluded from this index,
-- so multiple password-only rows are permitted.
CREATE UNIQUE INDEX IF NOT EXISTS users_oauth_key
    ON public.users (auth_provider, auth_provider_id)
    WHERE auth_provider IS NOT NULL;

-- Partial index for deactivated-user admin queries.
-- Most users are active, so a full boolean index has near-zero selectivity.
CREATE INDEX IF NOT EXISTS users_is_active_idx
    ON public.users (id)
    WHERE is_active = FALSE;
