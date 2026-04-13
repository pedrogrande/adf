-- Migration 005: Create `template_dependency` schema for S4
-- Idempotent: safe to run multiple times.
-- Applies to: postgresql+psycopg://ai:ai@localhost:5532/ai
-- Depends on: 004_create_template_definition.sql

SET search_path TO public;

CREATE TABLE IF NOT EXISTS public.template_dependency (
    id UUID NOT NULL DEFAULT gen_random_uuid(),
    template_id UUID NOT NULL,
    depends_on_template_id UUID NOT NULL,
    dependency_type TEXT NOT NULL,
    required_section_id UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT template_dependency_pkey PRIMARY KEY (id),
    CONSTRAINT template_dependency_fk_template FOREIGN KEY (template_id) REFERENCES public.template_definition(id),
    CONSTRAINT template_dependency_fk_depends_on FOREIGN KEY (depends_on_template_id) REFERENCES public.template_definition(id),
    CONSTRAINT template_dependency_dependency_type_check CHECK (dependency_type IN ('must_complete', 'section_complete', 'informs')),
    CONSTRAINT template_dependency_section_check CHECK (
        (dependency_type <> 'section_complete' AND required_section_id IS NULL)
        OR (dependency_type = 'section_complete' AND required_section_id IS NOT NULL)
    )
);

-- Only add required_section foreign key if template_section exists/can be resolved by migration ordering.
ALTER TABLE public.template_dependency
    DROP CONSTRAINT IF EXISTS template_dependency_req_section_fk;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema = 'public' AND table_name = 'template_section') THEN
        ALTER TABLE public.template_dependency
            ADD CONSTRAINT template_dependency_req_section_fk
            FOREIGN KEY (required_section_id) REFERENCES public.template_section(id);
    END IF;
END
$$;

CREATE INDEX IF NOT EXISTS template_dependency_template_id_idx
    ON public.template_dependency (template_id);

CREATE INDEX IF NOT EXISTS template_dependency_depends_on_template_id_idx
    ON public.template_dependency (depends_on_template_id);

CREATE INDEX IF NOT EXISTS template_dependency_dependency_type_idx
    ON public.template_dependency (dependency_type);

CREATE UNIQUE INDEX IF NOT EXISTS template_dependency_edge_uniq_idx
    ON public.template_dependency (template_id, depends_on_template_id, dependency_type, required_section_id);
