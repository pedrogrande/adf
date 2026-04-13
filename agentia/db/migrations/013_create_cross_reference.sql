-- Migration 013: Create `cross_reference` schema for S12
-- Idempotent: safe to run multiple times.
-- Applies to: postgresql+psycopg://ai:ai@localhost:5532/ai
-- Depends on: 001_users, 002_design_system, 003_template_definition, 004_design_system_status, 005_template_dependency, 006_template_section, 007_template_question, 008_document_instance, 009_response, 010_response_history, 011_readiness_check, 012_open_decision

SET search_path TO public;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'cross_reference_type') THEN
        CREATE TYPE public.cross_reference_type AS ENUM ('populates', 'constrains', 'validates', 'informs');
    END IF;
END
$$;

CREATE TABLE IF NOT EXISTS public.cross_reference (
    id UUID NOT NULL DEFAULT gen_random_uuid(),
    source_document_id UUID NOT NULL,
    source_question_id UUID NOT NULL,
    target_document_id UUID NOT NULL,
    target_question_id UUID NOT NULL,
    reference_type public.cross_reference_type NOT NULL DEFAULT 'informs',
    is_auto_generated BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT cross_reference_pkey PRIMARY KEY (id),
    CONSTRAINT cross_reference_fk_source_document FOREIGN KEY (source_document_id) REFERENCES public.document_instance(id),
    CONSTRAINT cross_reference_fk_source_question FOREIGN KEY (source_question_id) REFERENCES public.template_question(id),
    CONSTRAINT cross_reference_fk_target_document FOREIGN KEY (target_document_id) REFERENCES public.document_instance(id),
    CONSTRAINT cross_reference_fk_target_question FOREIGN KEY (target_question_id) REFERENCES public.template_question(id),
    CONSTRAINT cross_reference_no_self_reference CHECK (NOT (source_document_id = target_document_id AND source_question_id = target_question_id))
);

CREATE INDEX IF NOT EXISTS cross_reference_source_document_id_idx ON public.cross_reference (source_document_id);
CREATE INDEX IF NOT EXISTS cross_reference_source_question_id_idx ON public.cross_reference (source_question_id);
CREATE INDEX IF NOT EXISTS cross_reference_target_document_id_idx ON public.cross_reference (target_document_id);
CREATE INDEX IF NOT EXISTS cross_reference_target_question_id_idx ON public.cross_reference (target_question_id);
CREATE INDEX IF NOT EXISTS cross_reference_reference_type_idx ON public.cross_reference (reference_type);
CREATE INDEX IF NOT EXISTS cross_reference_created_at_idx ON public.cross_reference (created_at);
