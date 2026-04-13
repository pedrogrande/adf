-- Librarian Phase 1: Database Schema
-- Creates document_registry and ingestion_queue tables for knowledge base management

-- ── document_registry ─────────────────────────────────────────────────────────
-- Central registry for all ingested documents with full metadata tracking

CREATE TABLE IF NOT EXISTS document_registry (
    doc_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL DEFAULT 'default',
    title TEXT NOT NULL,
    file_path TEXT NOT NULL UNIQUE,
    author_type TEXT NOT NULL CHECK (author_type IN (
        'human', 'ai_verified', 'ai_assisted', 'ai_collaborated',
        'ai_curated', 'agent_autonomous', 'external'
    )),
    ai_involvement_level INTEGER CHECK (ai_involvement_level BETWEEN 1 AND 5),
    ai_involvement_description TEXT,
    ai_session_log TEXT,
    ai_involvement_score TEXT,
    epistemic_status TEXT NOT NULL CHECK (epistemic_status IN (
        'exploratory', 'draft', 'working', 'established', 'reference'
    )),
    content_type TEXT NOT NULL,
    lifecycle_state TEXT NOT NULL DEFAULT 'draft' CHECK (lifecycle_state IN (
        'draft', 'in_progress', 'active', 'under_review',
        'archived', 'superseded', 'evergreen'
    )),
    tags TEXT[] DEFAULT '{}',
    description TEXT,
    author TEXT,
    source_url TEXT,
    retrieval_date TIMESTAMPTZ,
    discovery_context TEXT,
    agent_id TEXT,
    model TEXT,
    run_id TEXT,
    reviewed_by TEXT,
    review_outcome TEXT DEFAULT 'not_reviewed'
        CHECK (review_outcome IN ('approved', 'rejected', 'pending', 'not_reviewed')),
    freshness_policy TEXT DEFAULT 'permanent'
        CHECK (freshness_policy IN (
            'permanent', 'review_after_30_days',
            'review_after_90_days', 'review_after_1_year'
        )),
    superseded_by UUID REFERENCES document_registry(doc_id),
    supersedes UUID REFERENCES document_registry(doc_id),
    related_to UUID[] DEFAULT '{}',
    vector_indexed BOOLEAN DEFAULT FALSE,
    frontmatter_present BOOLEAN DEFAULT FALSE,
    frontmatter_fields_inferred TEXT[] DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    last_indexed_at TIMESTAMPTZ DEFAULT NOW(),
    last_reviewed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_registry_lifecycle ON document_registry(lifecycle_state);
CREATE INDEX IF NOT EXISTS idx_registry_epistemic ON document_registry(epistemic_status);
CREATE INDEX IF NOT EXISTS idx_registry_author_type ON document_registry(author_type);
CREATE INDEX IF NOT EXISTS idx_registry_tags ON document_registry USING GIN(tags);

-- ── ingestion_queue ───────────────────────────────────────────────────────────
-- Queue for file watcher events to be processed by the ingestion workflow

CREATE TABLE IF NOT EXISTS ingestion_queue (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    file_path TEXT NOT NULL,
    event_type TEXT NOT NULL CHECK (event_type IN ('created', 'modified')),
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'processing', 'completed', 'failed')),
    error_message TEXT,
    doc_id UUID REFERENCES document_registry(doc_id),
    enqueued_at TIMESTAMPTZ DEFAULT NOW(),
    processed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_queue_status ON ingestion_queue(status, enqueued_at);