-- Migration 008: Create `document_instance` schema for S7
-- Idempotent: safe to run multiple times.
-- Applies to: postgresql+psycopg://ai:ai@localhost:5532/ai
-- Depends on: 001_users, 002_design_system, 003_template_definition

SET search_path TO public;

CREATE TABLE IF NOT EXISTS public.document_instance (
    id UUID NOT NULL DEFAULT gen_random_uuid(),
    system_id UUID NOT NULL,
    template_id UUID NOT NULL,
    instance_label TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'not_started',
    completion_percentage INTEGER NOT NULL DEFAULT 0,
    readiness_checklist_passed BOOLEAN NOT NULL DEFAULT FALSE,
    open_decisions_count INTEGER NOT NULL DEFAULT 0,
    template_version_at_creation TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by UUID NOT NULL,
    completed_at TIMESTAMPTZ,
    locked_at TIMESTAMPTZ,

    CONSTRAINT document_instance_pkey PRIMARY KEY (id),
    CONSTRAINT document_instance_fk_system FOREIGN KEY (system_id) REFERENCES public.design_system(id),
    CONSTRAINT document_instance_fk_template FOREIGN KEY (template_id) REFERENCES public.template_definition(id),
    CONSTRAINT document_instance_fk_created_by FOREIGN KEY (created_by) REFERENCES public.users(id),
    CONSTRAINT document_instance_status_check CHECK (status IN ('not_started', 'in_progress', 'complete', 'locked')),
    CONSTRAINT document_instance_completion_percentage_check CHECK (completion_percentage >= 0 AND completion_percentage <= 100),
    CONSTRAINT document_instance_open_decisions_count_check CHECK (open_decisions_count >= 0),
    CONSTRAINT document_instance_system_template_label_unique UNIQUE (system_id, template_id, instance_label)
);

CREATE INDEX IF NOT EXISTS document_instance_system_id_idx ON public.document_instance (system_id);
CREATE INDEX IF NOT EXISTS document_instance_template_id_idx ON public.document_instance (template_id);
CREATE INDEX IF NOT EXISTS document_instance_status_idx ON public.document_instance (status);
CREATE INDEX IF NOT EXISTS document_instance_created_by_idx ON public.document_instance (created_by);
