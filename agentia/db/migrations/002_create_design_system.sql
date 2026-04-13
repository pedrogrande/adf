-- Migration 002: Create `design_system` table
-- Idempotent: safe to run multiple times.
-- Applies to: postgresql+psycopg://ai:ai@localhost:5532/ai
-- Depends on: 001_create_users.sql

SET search_path TO public;

CREATE TABLE IF NOT EXISTS public.design_system (
    id          UUID        NOT NULL DEFAULT gen_random_uuid(),
    owner_id    UUID        NOT NULL,
    name        TEXT        NOT NULL,
    description TEXT,
    is_active   BOOLEAN     NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT design_system_pkey
        PRIMARY KEY (id),

    CONSTRAINT design_system_owner_fk
        FOREIGN KEY (owner_id) REFERENCES public.users (id) ON DELETE RESTRICT,

    CONSTRAINT design_system_name_not_empty_check
        CHECK (trim(name) <> '')
);

-- Index for fast owner lookup (list all systems belonging to a user)
CREATE INDEX IF NOT EXISTS design_system_owner_id_idx
    ON public.design_system (owner_id);

-- Legacy partial index on is_active is no longer valid after S2 migration.
-- Any existing index is dropped by later migrations and replaced with status index.
DROP INDEX IF EXISTS design_system_is_active_idx;
