-- Phase 1 Database Schema
-- Run this before first agent execution
-- Connection: postgresql+psycopg://ai:ai@localhost:5532/ai

-- Active priorities (human-populated, agents read-only)
CREATE TABLE IF NOT EXISTS priorities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL DEFAULT 'default',
    title TEXT NOT NULL,
    description TEXT,
    rank INTEGER NOT NULL,
    status TEXT DEFAULT 'active' CHECK (status IN ('active', 'paused', 'completed', 'dropped')),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_priorities_user_status ON priorities(user_id, status);

-- Opportunities surfaced by Scout (proposed → approved/rejected/archived)
CREATE TABLE IF NOT EXISTS opportunities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL DEFAULT 'default',
    title TEXT NOT NULL,
    description TEXT,
    signal_strength TEXT CHECK (signal_strength IN ('weak', 'moderate', 'strong')),
    time_to_mainstream_estimate TEXT,
    market_size_potential TEXT,
    key_players TEXT[],
    strategic_fit_score INTEGER CHECK (strategic_fit_score BETWEEN 1 AND 10),
    source_url TEXT,
    discovered_at TIMESTAMPTZ DEFAULT NOW(),
    status TEXT DEFAULT 'proposed' CHECK (status IN ('proposed', 'approved', 'rejected', 'archived')),
    approved_at TIMESTAMPTZ,
    approved_by TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_opportunities_user_status ON opportunities(user_id, status);
CREATE INDEX IF NOT EXISTS idx_opportunities_discovered ON opportunities(discovered_at DESC);

-- Ideas parked by Guardian ("park for later")
CREATE TABLE IF NOT EXISTS idea_backlog (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL DEFAULT 'default',
    title TEXT NOT NULL,
    description TEXT,
    source_url TEXT,
    signal_strength TEXT CHECK (signal_strength IN ('weak', 'moderate', 'strong')),
    origin_opportunity_id UUID REFERENCES opportunities(id),
    guardian_questions TEXT[],
    parked_at TIMESTAMPTZ DEFAULT NOW(),
    review_after DATE,
    status TEXT DEFAULT 'parked' CHECK (status IN ('parked', 'promoted', 'archived')),
    promoted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_idea_backlog_user_status ON idea_backlog(user_id, status);

-- Focus assessments from Guardian
CREATE TABLE IF NOT EXISTS focus_assessments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL DEFAULT 'default',
    assessment_date DATE NOT NULL DEFAULT CURRENT_DATE,
    assessment_type TEXT DEFAULT 'weekly_review'
        CHECK (assessment_type IN ('opportunity_gate', 'weekly_review')),
    opportunity_id UUID REFERENCES opportunities(id),
    active_priorities JSONB,
    drift_detected BOOLEAN DEFAULT FALSE,
    drift_details TEXT,
    current_load_assessment TEXT
        CHECK (current_load_assessment IN ('manageable', 'at_capacity', 'overloaded')),
    socratic_questions TEXT[],
    recommendation TEXT
        CHECK (recommendation IN ('explore_now', 'park_for_later', 'skip')),
    strategic_fit_score INTEGER CHECK (strategic_fit_score BETWEEN 1 AND 10),
    recommendations TEXT[],
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_focus_assessments_user_date
    ON focus_assessments(user_id, assessment_date DESC);
CREATE INDEX IF NOT EXISTS idx_focus_assessments_opportunity
    ON focus_assessments(opportunity_id) WHERE opportunity_id IS NOT NULL;

-- Scout call log for budget enforcement
CREATE TABLE IF NOT EXISTS scout_call_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL DEFAULT 'default',
    call_date DATE NOT NULL DEFAULT CURRENT_DATE,
    call_count INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(user_id, call_date)
);
CREATE INDEX IF NOT EXISTS idx_scout_call_log_user_date ON scout_call_log(user_id, call_date DESC);
