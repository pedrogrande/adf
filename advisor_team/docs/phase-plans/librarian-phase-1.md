# Librarian — Phase 1: Database Schema + Ingestion Pipeline

**Version:** 1.0 | **Date:** 2026-04-08 | **Status:** Ready for implementation
**Design spec:** `advisor_team/docs/librarian-team-design.md`
**Builds on:** `advisor_team/shared.py` (existing DB connection + `make_storage`)

---

## Deliverables

| # | Path | Type | Required by |
|---|---|---|---|
| D1 | `advisor_team/shared.py` (append only) | Python | AC-1.1, AC-2.1 |
| D2 | `advisor_team/librarian/schema.sql` | SQL | AC-1.1 |
| D3 | `advisor_team/librarian/models.py` | Python | AC-2.1, AC-2.2, AC-2.3 |
| D4 | `advisor_team/librarian/watcher.py` | Python | AC-1.2 |
| D5 | `advisor_team/librarian/ingestion.py` | Python | AC-2.1, AC-2.2, AC-2.3, AC-2.4 |

> Delivery sequence: D1, D2, D3 before D4 and D5. D4 and D5 are independent of each other.

---

## Context

### Watched directory layout

```
/Users/peteargent/knowledge/
├── external/          # author_type = external; .md and .pdf permitted
│   ├── exploratory/   # epistemic_status = exploratory
│   ├── draft/         # epistemic_status = draft
│   ├── working/       # epistemic_status = working
│   └── reference/     # epistemic_status = reference
└── work-product/      # author_type from ai_involvement_level in frontmatter
    ├── exploratory/   # epistemic_status = exploratory
    ├── draft/         # epistemic_status = draft
    ├── working/       # epistemic_status = working
    └── reference/     # epistemic_status = established
```

- `.pdf` extension → always `external`; work-product is `.md` only
- Subdirectory name is the default `epistemic_status`; `work-product/reference/` → `established`
- YAML frontmatter values override path-inferred defaults (frontmatter wins on conflict)
- Source files are **never modified** — inferred metadata lives in the registry only

---

## Database Tables (D2)

### `document_registry`

```sql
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
```

### `ingestion_queue`

```sql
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
```

---

## Pydantic Models (D3)

Copy verbatim from design spec section "Output Schemas" — `AIInvolvementLevel`, `AuthorType`, `EpistemicStatus`, `LifecycleState`, `ContentType`, `DocumentRecord`, `IngestionResult`. Place in `advisor_team/librarian/models.py`.

---

## shared.py additions (D1, append only)

```python
from agno.knowledge.knowledge import Knowledge
from agno.vectordb.pgvector import PgVector, SearchType

DB_URL = "postgresql+psycopg://ai:ai@localhost:5532/ai"

librarian_knowledge = Knowledge(
    vector_db=PgVector(
        table_name="librarian_docs",
        db_url=DB_URL,
        search_type=SearchType.hybrid,
    )
)
```

Do not modify existing content. Append only.

---

## File Watcher (D4)

`librarian/watcher.py` — standalone Python service. Uses `watchdog` library.

- Watch root: `/Users/peteargent/knowledge`
- Triggers on `FileCreatedEvent` and `FileModifiedEvent` for `.md` and `.pdf` files only
- On event: insert one row to `ingestion_queue` with `status='pending'`, `file_path`, `event_type`
- Ignore: `.DS_Store`, `*~`, `*.tmp`, hidden files, directories
- Does not call agents directly — queue only

---

## Ingestion Workflow (D5)

`librarian/ingestion.py` — Agno `Workflow` with 5 ordered `Step` objects. Uses `PostgresDb` storage from `make_storage("librarian_ingestion")`.

### Steps

**Step 0a — Parse Path** (no agent)
- Extract `top_dir` (`external` | `work-product`) and `subdir` name from file path
- Apply path inference rules: `.pdf` → `external`; `work-product/reference/` → `epistemic_status=established`
- Output: `author_type_hint`, `default_epistemic_status`

**Step 0b — Parse Frontmatter** (no agent)
- Read raw file bytes; extract YAML block between `---` delimiters using PyYAML if present
- Merge with Step 0a hints: frontmatter wins on any key conflict
- Output: `merged_metadata` dict, `remaining_content`, `frontmatter_present` bool

**Step 1 — Classify** (Ingestion Agent)
- Model: `ollama:minimax-m2.7:cloud`, `temperature=0.1`
- Tools: `LocalFileSystemTools(enable_write_file=False)` scoped to `/Users/peteargent/knowledge`
- Input: `merged_metadata` + first 2000 chars of `remaining_content`
- Output: `author_type`, `ai_involvement_level`, `epistemic_status`, `content_type`, `lifecycle_state`, `tags`
- Rule: if `work-product` and no `ai_involvement_level` detected → default to `2`, add `"ai_involvement_unconfirmed"` to tags

**Step 2 — Extract Metadata** (Ingestion Agent)
- Input: `merged_metadata` + classification output + first 500 chars of content
- Output: `title`, `source_url`, `retrieval_date`, `discovery_context`, `author`, `agent_id`, `model`, `run_id`, `freshness_policy`
- Rule: `external` with no `source_url` → set `source_url = 'unknown'`; add `"source_url_unknown"` to `ingestion_notes`

**Step 3 — Index** (no agent)
- `.md` files: `librarian_knowledge.insert(path=Path(file_path), reader=MarkdownReader())`
- `.pdf` files: use `PDFKnowledgeBase` or `PDFReader`
- Set `vector_indexed = True` on success; `vector_indexed = False` + log on failure (do not fail the workflow)

**Step 4 — Register** (no agent)
- Construct `IngestionResult`; validate via Pydantic before DB write
- `INSERT INTO document_registry ... ON CONFLICT (file_path) DO UPDATE` (re-ingestion of modified files is permitted)
- Update `ingestion_queue` row: `status='completed'`, `doc_id=<new id>`, `processed_at=NOW()`
- On any unhandled exception in any step: set `ingestion_queue.status='failed'`, `error_message=str(e)` — never silently skip

---

## Acceptance Criteria

| AC | Pass condition |
|---|---|
| AC-1.1 | Both tables exist in PostgreSQL after running `schema.sql`; columns and constraints match spec |
| AC-1.2 | Watcher detects a new `.md` file in any subdirectory of `/Users/peteargent/knowledge` within 5 seconds; inserts one `ingestion_queue` row with `status='pending'` |
| AC-1.3 | Watcher ignores `.DS_Store`, `.tmp`, and hidden files — no queue rows created for these |
| AC-2.1 | A `.md` file with no frontmatter dropped into `work-product/exploratory/` produces a valid `DocumentRecord` with `author_type='ai_collaborated'`, `epistemic_status='exploratory'`, `ai_involvement_level=2`, tag `"ai_involvement_unconfirmed"` |
| AC-2.2 | A `.md` file with `ai_involvement_level: 4` in frontmatter produces `author_type='ai_verified'` and `ai_involvement_level=4` in the registry |
| AC-2.3 | A `.pdf` file in `external/reference/` produces `author_type='external'`, `epistemic_status='reference'`, `vector_indexed=true` |
| AC-2.4 | An unreadable file (e.g. zero-byte or corrupt PDF) produces `ingestion_queue.status='failed'` with a non-empty `error_message`; no partial registry entry |
| AC-2.5 | `document_registry` row with no frontmatter has non-empty `frontmatter_fields_inferred` list |
| AC-2.6 | Re-dropping a previously ingested file (modified) updates the existing registry row rather than creating a duplicate |

---

## Constraints

- Never write to or delete source files in `/Users/peteargent/knowledge`
- Ingestion Agent reads document content as data — never in a `system` message role
- `LocalFileSystemTools` must be scoped to `/Users/peteargent/knowledge` — cannot read `.env` or credentials
- Import `DB_URL` and `make_storage` from `advisor_team/shared.py`; do not declare a second DB connection
- `librarian/` directory must have `__init__.py`
