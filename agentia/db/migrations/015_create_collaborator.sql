-- Migration 015: Create `collaborator` table
-- Idempotent: safe to run multiple times.
-- Applies to: postgresql+psycopg://ai:ai@localhost:5532/ai
-- Depends on: 001_create_users.sql, 002_create_design_system.sql

SET search_path TO public;

CREATE TABLE IF NOT EXISTS public.collaborator (
    id          UUID        NOT NULL DEFAULT gen_random_uuid(),
    system_id   UUID        NOT NULL,
    user_id     UUID        NOT NULL,
    role        TEXT        NOT NULL,
    granted_by  UUID        NOT NULL,
    granted_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    revoked_at  TIMESTAMPTZ,

    CONSTRAINT collaborator_pkey
        PRIMARY KEY (id),

    CONSTRAINT collaborator_fk_system
        FOREIGN KEY (system_id)
        REFERENCES public.design_system (id)
        ON DELETE CASCADE,

    CONSTRAINT collaborator_fk_user
        FOREIGN KEY (user_id)
        REFERENCES public.users (id)
        ON DELETE CASCADE,

    CONSTRAINT collaborator_fk_granted_by
        FOREIGN KEY (granted_by)
        REFERENCES public.users (id)
        ON DELETE RESTRICT,

    CONSTRAINT collaborator_role_check
        CHECK (role IN ('owner','editor','reviewer','viewer')),

    CONSTRAINT collaborator_granted_at_check
        CHECK (granted_at IS NOT NULL)
);

CREATE UNIQUE INDEX IF NOT EXISTS collaborator_active_unique
    ON public.collaborator (system_id, user_id)
    WHERE revoked_at IS NULL;

CREATE INDEX IF NOT EXISTS collaborator_system_id_idx
    ON public.collaborator (system_id);

CREATE INDEX IF NOT EXISTS collaborator_user_id_idx
    ON public.collaborator (user_id);

CREATE INDEX IF NOT EXISTS collaborator_role_idx
    ON public.collaborator (role);

CREATE INDEX IF NOT EXISTS collaborator_active_idx
    ON public.collaborator (system_id, user_id)
    WHERE revoked_at IS NULL;
