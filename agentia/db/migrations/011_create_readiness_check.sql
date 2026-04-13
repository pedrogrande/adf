-- Migration 011: Create `readiness_check` schema for S10
-- Idempotent: safe to run multiple times.
-- Applies to: postgresql+psycopg://ai:ai@localhost:5532/ai
-- Depends on: 001_users, 002_design_system, 003_template_definition, 004_design_system_status, 005_template_dependency, 006_template_section, 007_template_question, 008_document_instance, 009_response, 010_response_history

SET search_path TO public;

CREATE TABLE IF NOT EXISTS public.readiness_check (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL,
    question_id UUID NOT NULL,
    status TEXT NOT NULL DEFAULT 'unchecked',
    notes TEXT,
    checked_by UUID,
    checked_at TIMESTAMPTZ,

    CONSTRAINT readiness_check_fk_document FOREIGN KEY (document_id) REFERENCES public.document_instance(id),
    CONSTRAINT readiness_check_fk_question FOREIGN KEY (question_id) REFERENCES public.template_question(id),
    CONSTRAINT readiness_check_fk_checked_by FOREIGN KEY (checked_by) REFERENCES public.users(id),
    CONSTRAINT readiness_check_status_enum CHECK (status IN ('unchecked', 'pass', 'fail', 'not_applicable')),
    CONSTRAINT readiness_check_document_question_unique UNIQUE (document_id, question_id)
);

CREATE INDEX IF NOT EXISTS readiness_check_document_id_idx ON public.readiness_check (document_id);
CREATE INDEX IF NOT EXISTS readiness_check_question_id_idx ON public.readiness_check (question_id);
CREATE INDEX IF NOT EXISTS readiness_check_checked_by_idx ON public.readiness_check (checked_by);
CREATE INDEX IF NOT EXISTS readiness_check_status_idx ON public.readiness_check (status);
