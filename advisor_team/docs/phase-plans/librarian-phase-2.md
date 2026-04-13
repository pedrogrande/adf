# Librarian — Phase 2: Team, Curator, Retrieval + Telegram Gates

**Version:** 1.0 | **Date:** 2026-04-08 | **Status:** Ready after Phase 1 complete
**Design spec:** `advisor_team/docs/librarian-team-design.md`
**Depends on:** `librarian-phase-1.md` fully passing all ACs

---

## Deliverables

| # | Path | Type | Required by |
|---|---|---|---|
| D1 | `advisor_team/librarian/curator.py` | Python | AC-3.1, AC-3.2, AC-3.3 |
| D2 | `advisor_team/librarian/retrieval.py` | Python | AC-4.1, AC-4.2, AC-4.3 |
| D3 | `advisor_team/librarian/librarian.py` | Python | AC-5.1, AC-5.2 |
| D4 | `advisor_team/librarian/schema.sql` (append) | SQL | AC-3.1 |
| D5 | `advisor_team/bot.py` (append) | Python | AC-3.3 |

> Delivery sequence: D4 before D1. D1 and D2 are independent. D3 after D1 and D2.

---

## Context

- DB connection, `make_storage`, and `librarian_knowledge` are in `advisor_team/shared.py`
- `CurationRecommendation` and `RetrievalResult` models are in `advisor_team/librarian/models.py`
- Telegram bot infrastructure (`bot.py`, `TELEGRAM_CHAT_IDS`) already exists — append handlers, do not rewrite
- Model for all agents: `ollama:minimax-m2.7:cloud`

---

## Database Additions (D4, append to `librarian/schema.sql`)

```sql
CREATE TABLE IF NOT EXISTS curation_recommendations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    doc_id UUID NOT NULL REFERENCES document_registry(doc_id),
    current_state TEXT NOT NULL,
    recommended_state TEXT NOT NULL,
    current_epistemic_status TEXT NOT NULL,
    recommended_epistemic_status TEXT,
    rationale TEXT NOT NULL,
    confidence NUMERIC(3,2) NOT NULL CHECK (confidence BETWEEN 0 AND 1),
    superseded_by UUID REFERENCES document_registry(doc_id),
    requires_human_approval BOOLEAN DEFAULT TRUE,
    approval_token TEXT UNIQUE,
    approved_by TEXT,
    approved_at TIMESTAMPTZ,
    status TEXT DEFAULT 'pending'
        CHECK (status IN ('pending', 'approved', 'rejected', 'applied')),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_curation_pending ON curation_recommendations(status, created_at)
    WHERE status = 'pending';
```

---

## Curator Agent (D1)

`librarian/curator.py` — standalone Agno `Agent`.

- `id="curator-agent"`, `role="Lifecycle reviewer: analyses document_registry and proposes lifecycle and epistemic status changes"`
- Model: `ollama:minimax-m2.7:cloud`, `temperature=0.2`
- Tools: read-only PostgreSQL tool scoped to `document_registry` — no write access
- Storage: `make_storage("curator_sessions")`
- Output schema: `CurationRecommendation`
- **Does not write state changes** — inserts a row to `curation_recommendations` only

### Curation triggers (two modes)

**On-ingestion trigger**: after every successful ingestion, Curator checks if the new document is semantically similar to existing documents that are `active` or `established` — if so, proposes `superseded` for the older document.

**Weekly sweep** (scheduled, run externally via cron or APScheduler):
- Find all `active` documents where `last_reviewed_at < NOW() - freshness_policy_interval`
- Find all `work-product` documents with tag `"ai_involvement_unconfirmed"` — propose Telegram review
- Find pairs where two documents cover the same topic with high overlap — propose `superseded` for the older

### Approval flow

For any `CurationRecommendation` where `requires_human_approval=True`:
1. Set `approval_token = uuid4()`
2. Send Telegram message via `bot.py` with inline approve/reject buttons
3. Button callback sets `status='approved'` or `'rejected'` and records `approved_by`, `approved_at`
4. A separate apply step (in `librarian.py`) reads `approved` rows and executes the state change in `document_registry`

---

## Retrieval Agent (D2)

`librarian/retrieval.py` — standalone Agno `Agent`.

- `id="retrieval-agent"`, `role="Semantic document retrieval with provenance and epistemic context"`
- Model: `ollama:minimax-m2.7:cloud`, `temperature=0.1`
- `knowledge=librarian_knowledge`, `search_knowledge=True`
- Tools: read-only PostgreSQL tool scoped to `document_registry`
- Storage: `make_storage("retrieval_sessions")`
- Output schema: `RetrievalResult`

### Retrieval behaviour

- Every result must include: `doc_id`, `title`, `file_path`, `epistemic_status`, `author_type`, `ai_involvement_level`, `lifecycle_state`
- Include `epistemic_warnings` list if any top-3 result has `epistemic_status` of `exploratory` or `draft`
- `related_doc_ids`: after returning primary results, query `document_registry.related_to` and `tags` overlap for up to 5 additional related documents
- Exclude documents with `lifecycle_state` of `archived` or `superseded` unless query explicitly requests them

---

## Librarian Team Orchestrator (D3)

`librarian/librarian.py` — Agno `Team`.

```python
from agno.team import Team, TeamMode

librarian_team = Team(
    id="librarian",
    name="Librarian",
    mode=TeamMode.coordinate,
    model=...,
    members=[ingestion_workflow, curator_agent, retrieval_agent],
    instructions=[...],
    storage=make_storage("librarian_sessions"),
)
```

- Librarian holds the Telegram messaging tool — subagents do not
- Routes: retrieval queries → Retrieval Agent; lifecycle questions → Curator; ingestion → Ingestion Workflow
- Applies approved `CurationRecommendation` rows (polls `curation_recommendations WHERE status='approved'` and writes the resulting state changes to `document_registry`)
- Sends daily digest (if any) of newly ingested documents via Telegram

---

## Telegram Handlers (D5, append to `bot.py`)

Three new callback handlers — do not modify existing scout/guardian handlers:

| Handler | Trigger | Action |
|---|---|---|
| `librarian_approve_{token}` | Inline button press | Set `curation_recommendations.status='approved'`, record `approved_by` |
| `librarian_reject_{token}` | Inline button press | Set `curation_recommendations.status='rejected'`, record `approved_by` |
| `librarian_query` | `/lib <query>` command | Route query to Retrieval Agent; return formatted `RetrievalResult` |

---

## Acceptance Criteria

| AC | Pass condition |
|---|---|
| AC-3.1 | `curation_recommendations` table exists; Curator inserts a valid row (parseable as `CurationRecommendation`) for a document that has `last_reviewed_at` older than its `freshness_policy` interval |
| AC-3.2 | Curator does **not** write directly to `document_registry` — only to `curation_recommendations`; verified by absence of direct UPDATE on `document_registry` in Curator agent's tool calls |
| AC-3.3 | A `pending` curation recommendation with `requires_human_approval=True` triggers a Telegram message with approve/reject inline buttons; pressing approve sets `status='approved'` in DB |
| AC-4.1 | `/lib <query>` returns a `RetrievalResult` with at least one result including `doc_id`, `epistemic_status`, `author_type`, and `lifecycle_state` |
| AC-4.2 | Results with `epistemic_status='exploratory'` or `'draft'` in the top 3 trigger a non-empty `epistemic_warnings` list in `RetrievalResult` |
| AC-4.3 | Documents with `lifecycle_state='archived'` or `'superseded'` are excluded from results unless the query includes the word "archived" or "superseded" |
| AC-5.1 | Librarian Team correctly routes a retrieval query to Retrieval Agent (observable in session log or debug output) |
| AC-5.2 | An approved `CurationRecommendation` results in an updated `lifecycle_state` in `document_registry` with `last_reviewed_at` timestamp set |

---

## Constraints

- Curator writes to `curation_recommendations` only — structural separation from `document_registry` writes
- State changes to `document_registry` execute only after `curation_recommendations.status='approved'`; this write is performed by the Librarian orchestrator, not Curator
- Document content passed to agents must use `user`/`data` message role — never `system`
- No agent holds both ingestion write tools and curation write tools simultaneously
- Telegram approval token must be UUID — not sequential or guessable
