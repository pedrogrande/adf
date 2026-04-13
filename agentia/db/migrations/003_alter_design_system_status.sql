-- Migration 003: Update `design_system` schema for S2
-- Idempotent: safe to run multiple times.
-- Applies to: postgresql+psycopg://ai:ai@localhost:5532/ai
-- Depends on: 002_create_design_system.sql

SET search_path TO public;

-- Add status column if missing, with default 'draft'.
ALTER TABLE public.design_system
    ADD COLUMN IF NOT EXISTS status TEXT NOT NULL DEFAULT 'draft';

-- Drop legacy is_active column.
ALTER TABLE public.design_system
    DROP COLUMN IF EXISTS is_active;

-- Re-create status check constraint if missing or stale.
ALTER TABLE public.design_system
    DROP CONSTRAINT IF EXISTS design_system_status_check;
ALTER TABLE public.design_system
    ADD CONSTRAINT design_system_status_check
    CHECK (status IN ('draft','in_progress','in_review','complete'));

-- Ensure name non-empty constraint is present.
ALTER TABLE public.design_system
    DROP CONSTRAINT IF EXISTS design_system_name_not_empty_check;
ALTER TABLE public.design_system
    ADD CONSTRAINT design_system_name_not_empty_check
    CHECK (trim(name) <> '');

-- Optional: index for status-based queries.
CREATE INDEX IF NOT EXISTS design_system_status_idx
    ON public.design_system (status);
