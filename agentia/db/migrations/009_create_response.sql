-- Migration 009: Create `response` schema for S8
-- Idempotent: safe to run multiple times.
-- Applies to: postgresql+psycopg://ai:ai@localhost:5532/ai
-- Depends on: 001_users, 002_design_system, 003_template_definition, 004_design_system_status, 005_template_dependency, 006_template_section, 007_template_question, 008_document_instance

SET search_path TO public;

CREATE TABLE IF NOT EXISTS public.response (
    id UUID NOT NULL DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL,
    question_id UUID NOT NULL,
    response_text TEXT,
    response_structured JSONB,
    is_auto_populated BOOLEAN NOT NULL DEFAULT FALSE,
    source_response_id UUID,
    current_version INTEGER NOT NULL DEFAULT 1,
    responded_by UUID NOT NULL,
    responded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    is_flagged BOOLEAN NOT NULL DEFAULT FALSE,
    flag_reason TEXT,

    CONSTRAINT response_pkey PRIMARY KEY (id),
    CONSTRAINT response_fk_document FOREIGN KEY (document_id) REFERENCES public.document_instance(id),
    CONSTRAINT response_fk_question FOREIGN KEY (question_id) REFERENCES public.template_question(id),
    CONSTRAINT response_fk_responded_by FOREIGN KEY (responded_by) REFERENCES public.users(id),
    CONSTRAINT response_fk_source_response FOREIGN KEY (source_response_id) REFERENCES public.response(id),
    CONSTRAINT response_version_check CHECK (current_version >= 1),
    CONSTRAINT response_auto_populated_source_check CHECK (is_auto_populated = FALSE OR source_response_id IS NOT NULL),
    CONSTRAINT response_content_check CHECK (response_text IS NOT NULL OR response_structured IS NOT NULL),
    CONSTRAINT response_question_document_uniqueness UNIQUE (document_id, question_id)
);

CREATE INDEX IF NOT EXISTS response_document_id_idx ON public.response (document_id);
CREATE INDEX IF NOT EXISTS response_question_id_idx ON public.response (question_id);
CREATE INDEX IF NOT EXISTS response_responded_by_idx ON public.response (responded_by);
CREATE INDEX IF NOT EXISTS response_is_auto_populated_idx ON public.response (is_auto_populated);
CREATE INDEX IF NOT EXISTS response_is_flagged_idx ON public.response (is_flagged);
