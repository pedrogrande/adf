-- Migration 014: Create `generated_document` schema for S13
-- Idempotent: safe to run multiple times.
-- Applies to: postgresql+psycopg://ai:ai@localhost:5532/ai
-- Depends on: 001_users, 002_design_system, 003_template_definition, 004_design_system_status, 005_template_dependency, 006_template_section, 007_template_question, 008_document_instance, 009_response, 010_response_history, 011_readiness_check, 012_open_decision, 013_cross_reference

SET search_path TO public;

CREATE TABLE IF NOT EXISTS public.generated_document (
    id UUID NOT NULL DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL,
    format TEXT NOT NULL,
    content TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    completeness_at_generation INTEGER NOT NULL,
    generated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    generated_by UUID NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    is_current BOOLEAN NOT NULL DEFAULT TRUE,

    CONSTRAINT generated_document_pkey PRIMARY KEY (id),
    CONSTRAINT generated_document_fk_document FOREIGN KEY (document_id) REFERENCES public.document_instance(id),
    CONSTRAINT generated_document_fk_generated_by FOREIGN KEY (generated_by) REFERENCES public.users(id),
    CONSTRAINT generated_document_format_check CHECK (format IN ('markdown', 'pdf', 'docx')),
    CONSTRAINT generated_document_completeness_check CHECK (completeness_at_generation >= 0 AND completeness_at_generation <= 100),
    CONSTRAINT generated_document_version_check CHECK (version >= 1),
    CONSTRAINT generated_document_current_check CHECK (is_current IN (TRUE, FALSE)),
    CONSTRAINT generated_document_content_hash_not_blank CHECK (content_hash <> ''),
    CONSTRAINT generated_document_document_format_version_unique UNIQUE (document_id, format, version)
);

CREATE UNIQUE INDEX IF NOT EXISTS generated_document_current_unique_idx ON public.generated_document (document_id, format) WHERE (is_current);
CREATE INDEX IF NOT EXISTS generated_document_document_id_idx ON public.generated_document (document_id);
CREATE INDEX IF NOT EXISTS generated_document_format_idx ON public.generated_document (format);
CREATE INDEX IF NOT EXISTS generated_document_generated_at_idx ON public.generated_document (generated_at);

-- Enforce document status (document_instance must be complete or locked for generated output)
CREATE OR REPLACE FUNCTION public.generated_document_document_status_check()
RETURNS trigger AS $$
BEGIN
    PERFORM 1
    FROM public.document_instance
    WHERE id = NEW.document_id AND status IN ('complete', 'locked');

    IF NOT FOUND THEN
        RAISE EXCEPTION 'generated_document.document_id % references document_instance with invalid status', NEW.document_id;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS generated_document_status_trigger ON public.generated_document;
CREATE TRIGGER generated_document_status_trigger
    BEFORE INSERT OR UPDATE ON public.generated_document
    FOR EACH ROW EXECUTE FUNCTION public.generated_document_document_status_check();
