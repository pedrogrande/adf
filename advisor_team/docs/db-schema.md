# Database Schema — Advisor Team

PostgreSQL schema for the Strategic Innovation System. All tables include `user_id` for future multi-tenancy.

---

## Connection

```
postgresql+psycopg://ai:ai@localhost:5532/ai
```

Environment variable: `ADVISOR_DB_URL`

---

## Phase 1 Tables

### `opportunities`

Opportunities surfaced by the Scout agent. Advisory-only — requires Telegram approval before `status='approved'`.

```sql
CREATE TABLE opportunities (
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
    approved_by TEXT,  -- Telegram username
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_opportunities_user_status ON opportunities(user_id, status);
CREATE INDEX idx_opportunities_discovered ON opportunities(discovered_at DESC);
```

### `idea_backlog`

Opportunities parked by the human via the Focus Guardian's 'park for later' recommendation. Separate lifecycle from `opportunities` (which are validated/approved items).

```sql
CREATE TABLE idea_backlog (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL DEFAULT 'default',
    title TEXT NOT NULL,
    description TEXT,
    source_url TEXT,
    signal_strength TEXT CHECK (signal_strength IN ('weak', 'moderate', 'strong')),
    origin_opportunity_id UUID REFERENCES opportunities(id),  -- NULL if parked before Scout approval
    guardian_questions TEXT[],   -- Socratic questions surfaced at time of parking
    parked_at TIMESTAMPTZ DEFAULT NOW(),
    review_after DATE,           -- Optional: remind to revisit on this date
    status TEXT DEFAULT 'parked' CHECK (status IN ('parked', 'promoted', 'archived')),
    promoted_at TIMESTAMPTZ,     -- Set when status → 'promoted' (moved to opportunities)
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_idea_backlog_user_status ON idea_backlog(user_id, status);
CREATE INDEX idx_idea_backlog_review_after ON idea_backlog(review_after) WHERE review_after IS NOT NULL;
```

### `focus_assessments`

Weekly focus assessments from the Guardian agent. Advisory-only — sent to Telegram for review.

```sql
CREATE TABLE focus_assessments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL DEFAULT 'default',
    assessment_date DATE NOT NULL DEFAULT CURRENT_DATE,
    assessment_type TEXT DEFAULT 'weekly_review'
        CHECK (assessment_type IN ('opportunity_gate', 'weekly_review')),
    opportunity_id UUID REFERENCES opportunities(id),  -- set when assessment_type = 'opportunity_gate'
    active_priorities JSONB,        -- [{title, rank, notes}]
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

CREATE INDEX idx_focus_assessments_user_date ON focus_assessments(user_id, assessment_date DESC);
```

### `priorities`

User's active priorities. Populated by the user (not agents). Read by Guardian to detect drift.

```sql
CREATE TABLE priorities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL DEFAULT 'default',
    title TEXT NOT NULL,
    description TEXT,
    rank INTEGER NOT NULL,
    status TEXT DEFAULT 'active' CHECK (status IN ('active', 'paused', 'completed', 'dropped')),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_priorities_user_status ON priorities(user_id, status);
```

---

## Phase 2 Tables (Planned)

### `strategies`

Strategic recommendations from the Synthesis agent.

```sql
-- Planned for Phase 2
CREATE TABLE strategies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL DEFAULT 'default',
    opportunity_id UUID REFERENCES opportunities(id),
    title TEXT NOT NULL,
    description TEXT,
    decision_domain TEXT,  -- market_positioning, product_roadmap, partnership, etc.
    rationale TEXT,
    assumptions TEXT[],
    risks TEXT[],
    status TEXT DEFAULT 'proposed',
    approved_at TIMESTAMPTZ,
    approved_by TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

### `monetization_assessments`

Revenue viability assessments from the Monetization agent.

```sql
-- Planned for Phase 2
CREATE TABLE monetization_assessments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL DEFAULT 'default',
    opportunity_id UUID REFERENCES opportunities(id),
    strategy_id UUID REFERENCES strategies(id),
    revenue_model TEXT,
    unit_economics TEXT,
    market_size_estimate TEXT,
    viability_score INTEGER CHECK (viability_score BETWEEN 1 AND 10),
    concerns TEXT[],
    status TEXT DEFAULT 'proposed',
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

---

## Phase 3 Tables (Planned)

### `pipeline_items`

Track ideas through the innovation pipeline stages.

```sql
-- Planned for Phase 3
CREATE TABLE pipeline_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL DEFAULT 'default',
    opportunity_id UUID REFERENCES opportunities(id),
    strategy_id UUID REFERENCES strategies(id),
    stage TEXT DEFAULT 'scout' CHECK (stage IN ('scout', 'assess', 'validate', 'pilot', 'scale', 'harvest', 'killed')),
    entered_stage_at TIMESTAMPTZ DEFAULT NOW(),
    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

### `assumption_backlogs`

Assumptions to test, from the Design Thinking agent.

```sql
-- Planned for Phase 3
CREATE TABLE assumption_backlogs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL DEFAULT 'default',
    opportunity_id UUID REFERENCES opportunities(id),
    assumption TEXT NOT NULL,
    priority TEXT CHECK (priority IN ('critical', 'high', 'medium', 'low')),
    test_method TEXT,
    test_result TEXT,
    status TEXT DEFAULT 'untested',
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

---

## Agent Session Tables

Per-agent session storage, created via `make_storage(table_name)`:

```python
# In shared.py
def make_storage(table_name: str) -> PostgresStorage:
    return PostgresStorage(db_url=DB_URL, table_name=table_name)

# Usage
scout_storage = make_storage("scout_sessions")
guardian_storage = make_storage("guardian_sessions")
```

Tables are created automatically by Agno's `PostgresStorage` on first run.

---

## User Memory Table

Persistent facts about the user:

```sql
-- Created by PostgresMemoryDb
CREATE TABLE advisor_user_memory (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL DEFAULT 'default',
    memory TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

---

## Migrations

Migrations are managed manually (no Alembic yet). To apply schema changes:

```bash
# Connect to PostgreSQL
psql -h localhost -p 5532 -U ai -d ai

# Run schema file
\i advisor_team/schema.sql
```

---

## Indexes Summary

| Table | Index | Purpose |
|-------|-------|---------|
| `opportunities` | `idx_opportunities_user_status` | Filter by user + status |
| `opportunities` | `idx_opportunities_discovered` | Sort by discovery date |
| `focus_assessments` | `idx_focus_assessments_user_date` | Latest assessment per user |
| `priorities` | `idx_priorities_user_status` | Active priorities per user |

---

## Future Considerations

- **Soft deletes**: Add `deleted_at` column if needed
- **Audit log**: Consider a separate `audit_log` table for all state changes
- **Full-text search**: Add `tsvector` columns for opportunity/strategy search
- **Vector embeddings**: Add `embedding` column for semantic similarity (Phase 2+)