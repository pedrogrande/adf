-- Migration 016: Create `audit_event` table for S15
-- Idempotent: safe to run multiple times.
-- Applies to: postgresql+psycopg://ai:ai@localhost:5532/ai
-- Depends on: 001_create_users.sql, 002_create_design_system.sql, 003_alter_design_system_status.sql, 004_create_template_definition.sql, 005_create_template_dependency.sql, 006_create_template_section.sql, 007_create_template_question.sql, 008_create_document_instance.sql, 009_create_response.sql, 010_create_response_history.sql, 011_create_readiness_check.sql, 012_create_open_decision.sql, 013_create_cross_reference.sql, 014_create_generated_document.sql, 015_create_collaborator.sql

SET search_path TO public;

CREATE TABLE IF NOT EXISTS public.audit_event (
    id UUID NOT NULL DEFAULT gen_random_uuid(),
    event_type TEXT NOT NULL,
    resource_type TEXT,
    resource_id UUID,
    performed_by UUID,
    performed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    details JSONB,

    CONSTRAINT audit_event_pkey PRIMARY KEY (id),
    CONSTRAINT audit_event_event_type_not_blank CHECK (event_type <> ''),
    CONSTRAINT audit_event_fk_performed_by FOREIGN KEY (performed_by) REFERENCES public.users (id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS audit_event_event_type_idx ON public.audit_event (event_type);
CREATE INDEX IF NOT EXISTS audit_event_resource_idx ON public.audit_event (resource_type, resource_id);
CREATE INDEX IF NOT EXISTS audit_event_performed_by_idx ON public.audit_event (performed_by);
CREATE INDEX IF NOT EXISTS audit_event_performed_at_idx ON public.audit_event (performed_at);

-- Enforce append-only / immutable event log
REVOKE UPDATE, DELETE ON public.audit_event FROM public;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger WHERE tgname = 'prevent_audit_event_update_delete') THEN
        CREATE OR REPLACE FUNCTION prevent_audit_event_update_delete() RETURNS trigger AS $function$
        BEGIN
            RAISE EXCEPTION 'audit_event is append-only';
        END;
        $function$ LANGUAGE plpgsql;

        CREATE TRIGGER prevent_audit_event_update_delete
            BEFORE UPDATE OR DELETE ON public.audit_event
            FOR EACH ROW EXECUTE FUNCTION prevent_audit_event_update_delete();
    END IF;
END$$;
