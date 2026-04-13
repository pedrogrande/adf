-- Migration 007: Create `template_question` schema for S6
-- Idempotent: safe to run multiple times.
-- Applies to: postgresql+psycopg://ai:ai@localhost:5532/ai
-- Depends on: 006_create_template_section.sql

SET search_path TO public;

CREATE TABLE IF NOT EXISTS public.template_question (
    id UUID NOT NULL DEFAULT gen_random_uuid(),
    section_id UUID NOT NULL,
    component_label TEXT NOT NULL,
    question_text TEXT NOT NULL,
    question_order INTEGER NOT NULL,
    response_type TEXT NOT NULL,
    is_required BOOLEAN NOT NULL DEFAULT FALSE,
    is_readiness_check BOOLEAN NOT NULL DEFAULT FALSE,
    is_identity_card_field BOOLEAN NOT NULL DEFAULT FALSE,
    guidance_text TEXT,
    cross_ref_source_question_id UUID,
    cross_ref_population_rule TEXT,
    template_version TEXT NOT NULL,
    deprecated_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT template_question_pkey PRIMARY KEY (id),
    CONSTRAINT template_question_fk_section FOREIGN KEY (section_id) REFERENCES public.template_section(id),
    CONSTRAINT template_question_fk_cross_ref FOREIGN KEY (cross_ref_source_question_id) REFERENCES public.template_question(id),
    CONSTRAINT template_question_response_type_check CHECK (response_type IN ('long_text', 'short_text', 'boolean', 'select', 'table_row', 'checklist_item')),
    CONSTRAINT template_question_question_order_check CHECK (question_order >= 1),
    CONSTRAINT template_question_section_order_unique UNIQUE (section_id, question_order),
    CONSTRAINT template_question_section_component_label_unique UNIQUE (section_id, component_label)
);

CREATE INDEX IF NOT EXISTS template_question_section_id_idx
    ON public.template_question (section_id);

CREATE INDEX IF NOT EXISTS template_question_response_type_idx
    ON public.template_question (response_type);

CREATE INDEX IF NOT EXISTS template_question_is_readiness_check_idx
    ON public.template_question (is_readiness_check);

CREATE INDEX IF NOT EXISTS template_question_is_identity_card_field_idx
    ON public.template_question (is_identity_card_field);
