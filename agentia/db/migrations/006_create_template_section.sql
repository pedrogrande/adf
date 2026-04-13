-- Migration 006: Create `template_section` schema for S5
-- Idempotent: safe to run multiple times.
-- Applies to: postgresql+psycopg://ai:ai@localhost:5532/ai
-- Depends on: 004_create_template_definition.sql

SET search_path TO public;

CREATE TABLE IF NOT EXISTS public.template_section (
    id UUID NOT NULL DEFAULT gen_random_uuid(),
    template_id UUID NOT NULL,
    section_number TEXT NOT NULL,
    section_title TEXT NOT NULL,
    section_description TEXT,
    ordering INTEGER NOT NULL,
    section_role TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT template_section_pkey PRIMARY KEY (id),
    CONSTRAINT template_section_fk_template FOREIGN KEY (template_id) REFERENCES public.template_definition(id),
    CONSTRAINT template_section_section_role_check CHECK (section_role IN ('standard', 'identity_card', 'register_table', 'readiness_checklist', 'open_decisions')),
    CONSTRAINT template_section_ordering_check CHECK (ordering >= 1),
    CONSTRAINT template_section_template_ordering_unique UNIQUE (template_id, ordering),
    CONSTRAINT template_section_template_section_number_unique UNIQUE (template_id, section_number)
);

CREATE INDEX IF NOT EXISTS template_section_template_id_idx
    ON public.template_section (template_id);

CREATE INDEX IF NOT EXISTS template_section_section_role_idx
    ON public.template_section (section_role);
