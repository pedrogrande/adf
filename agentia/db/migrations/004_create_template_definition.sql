-- Migration 004: Create `template_definition` table
-- Idempotent: safe to run multiple times.
-- Applies to: postgresql+psycopg://ai:ai@localhost:5532/ai
-- Depends on: 001_create_users.sql

SET search_path TO public;

CREATE TABLE IF NOT EXISTS public.template_definition (
    id                      UUID        NOT NULL DEFAULT gen_random_uuid(),
    template_type           TEXT        NOT NULL,
    title                   TEXT        NOT NULL,
    description             TEXT,
    version                 TEXT        NOT NULL,
    ordering                INTEGER     NOT NULL,
    allows_multiple_instances BOOLEAN   NOT NULL DEFAULT FALSE,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT template_definition_pkey
        PRIMARY KEY (id),

    CONSTRAINT template_definition_type_check
        CHECK (template_type IN ('design', 'architecture', 'agent_spec', 'data_schema', 'workflow', 'infrastructure', 'test_acceptance')),

    CONSTRAINT template_definition_ordering_check
        CHECK (ordering >= 1 AND ordering <= 7),

    CONSTRAINT template_definition_title_not_empty_check
        CHECK (trim(title) <> ''),

    CONSTRAINT template_definition_version_not_empty_check
        CHECK (trim(version) <> ''),

    CONSTRAINT template_definition_allows_multiple_instances_check
        CHECK (
            (template_type = 'agent_spec' AND allows_multiple_instances = TRUE)
            OR (template_type <> 'agent_spec' AND allows_multiple_instances = FALSE)
        )
);

-- Ensure allows_multiple_instances rule is idempotently enforced on existing schema.
ALTER TABLE public.template_definition
    DROP CONSTRAINT IF EXISTS template_definition_allows_multiple_instances_check;
ALTER TABLE public.template_definition
    ADD CONSTRAINT template_definition_allows_multiple_instances_check
    CHECK (
        (template_type = 'agent_spec' AND allows_multiple_instances = TRUE)
        OR (template_type <> 'agent_spec' AND allows_multiple_instances = FALSE)
    );

CREATE UNIQUE INDEX IF NOT EXISTS template_definition_ordering_idx
    ON public.template_definition (ordering);
