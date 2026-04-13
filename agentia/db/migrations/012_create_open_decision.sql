-- Migration 012: Create `open_decision` schema for S11
-- Idempotent: safe to run multiple times.
-- Applies to: postgresql+psycopg://ai:ai@localhost:5532/ai
-- Depends on: 001_users, 002_design_system, 003_template_definition, 004_design_system_status, 005_template_dependency, 006_template_section, 007_template_question, 008_document_instance, 009_response, 010_response_history, 011_readiness_check

SET search_path TO public;

CREATE TABLE IF NOT EXISTS public.open_decision (
    id UUID NOT NULL DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL,
    question_id UUID,
    description TEXT NOT NULL,
    impact_if_unresolved TEXT,
    owner_id UUID NOT NULL,
    target_resolution_date DATE,
    status TEXT NOT NULL DEFAULT 'open',
    resolution TEXT,
    resolved_by UUID,
    resolved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT open_decision_pkey PRIMARY KEY (id),
    CONSTRAINT open_decision_fk_document FOREIGN KEY (document_id) REFERENCES public.document_instance(id),
    CONSTRAINT open_decision_fk_question FOREIGN KEY (question_id) REFERENCES public.template_question(id),
    CONSTRAINT open_decision_fk_owner FOREIGN KEY (owner_id) REFERENCES public.users(id),
    CONSTRAINT open_decision_fk_resolved_by FOREIGN KEY (resolved_by) REFERENCES public.users(id),
    CONSTRAINT open_decision_status_enum CHECK (status IN ('open', 'resolved', 'deferred', 'cancelled')),
    CONSTRAINT open_decision_document_question_description_unique UNIQUE (document_id, question_id, description)
);

CREATE INDEX IF NOT EXISTS open_decision_document_id_idx ON public.open_decision (document_id);
CREATE INDEX IF NOT EXISTS open_decision_question_id_idx ON public.open_decision (question_id);
CREATE INDEX IF NOT EXISTS open_decision_owner_id_idx ON public.open_decision (owner_id);
CREATE INDEX IF NOT EXISTS open_decision_status_idx ON public.open_decision (status);
CREATE INDEX IF NOT EXISTS open_decision_created_at_idx ON public.open_decision (created_at);
