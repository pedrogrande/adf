# Librarian Phase 1 — Developer Handoff

**Date:** 2026-04-09 | **From:** Agno Agent Designer
**Status:** READY TO IMPLEMENT — all three phase plans reviewed and approved

---

## Review Summary

| Plan | Verdict | Notes |
|---|---|---|
| `librarian-phase-1.md` | **APPROVED** | One minor: use `PDFReader` not `PDFKnowledgeBase` in Step 3 |
| `librarian-phase-2.md` | **APPROVED** | Three minors: expand Team model/instructions placeholder; specify Curator trigger hook in ingestion.py Step 4; approval poll runs at Team invocation start |
| `librarian-phase-3.md` | **APPROVED** (after fix) | Critical fixed: invalid Python module path corrected to `from librarian.librarian import ...` |

Review documents are co-located with each plan in `advisor_team/docs/phase-plans/`.

---

## Phase 1 Implementation Brief

### What to build

5 deliverables. Full spec: `advisor_team/docs/phase-plans/librarian-phase-1.md`

| # | Path | Notes |
|---|---|---|
| D1 | `advisor_team/shared.py` (append only) | Add `librarian_knowledge` — do not modify existing content |
| D2 | `advisor_team/librarian/schema.sql` | Run against PostgreSQL to create `document_registry` and `ingestion_queue` |
| D3 | `advisor_team/librarian/models.py` | Copy Pydantic models from design spec (all enums + DocumentRecord + IngestionResult) |
| D4 | `advisor_team/librarian/watcher.py` | `watchdog` service — queue only, no agent calls |
| D5 | `advisor_team/librarian/ingestion.py` | Agno `Workflow` with 5 Steps |

**Delivery sequence**: D1, D2, D3 first. Then D4 and D5 independently.

---

## Critical Constraints

These are non-negotiable and must be respected in every file:

1. **DB connection**: `postgresql+psycopg://ai:ai@localhost:5532/ai` (port **5532**, not 5432). Import `DB_URL` from `shared.py` — do not redeclare.

2. **Source files are read-only**: Never write to any file under `/Users/peteargent/knowledge`. Inferred metadata lives in the registry only. `LocalFileSystemTools` must be initialised with `enable_write_file=False`.

3. **shared.py is append-only**: Import `DB_URL` and `make_storage` from the existing `shared.py`. The `librarian_knowledge` addition must be appended after the existing `__all__` list, and `librarian_knowledge` must be added to `__all__`.

4. **Step 3 PDF fix**: Use `PDFReader` (consistent with MarkdownReader pattern), not `PDFKnowledgeBase`. Import: `from agno.document.reader.pdf import PDFReader`. Call: `librarian_knowledge.insert(path=Path(file_path), reader=PDFReader())`.

5. **Failed ingestion**: Any unhandled exception in any Step must set `ingestion_queue.status='failed'` with `error_message=str(e)`. Never silently skip.

---

## Pydantic Models Reference (for D3)

Get full definitions from:
`adhd_project_files/agno-agent-designs/librarian-team-design.md` — section "Output Schemas"

Models required: `AIInvolvementLevel`, `AuthorType`, `EpistemicStatus`, `LifecycleState`, `ContentType`, `DocumentRecord`, `IngestionResult`

---

## Acceptance Criteria (all must pass before Phase 2 begins)

| AC | Pass condition |
|---|---|
| AC-1.1 | Both tables exist after running `schema.sql`; columns and constraints match spec |
| AC-1.2 | Watcher detects new `.md` in `/Users/peteargent/knowledge` within 5 seconds; inserts one `ingestion_queue` row with `status='pending'` |
| AC-1.3 | `.DS_Store`, `.tmp`, hidden files ignored — no queue rows created |
| AC-2.1 | `.md` with no frontmatter in `work-product/exploratory/` → `author_type='ai_collaborated'`, `epistemic_status='exploratory'`, `ai_involvement_level=2`, tag `"ai_involvement_unconfirmed"` |
| AC-2.2 | `.md` with `ai_involvement_level: 4` in frontmatter → `author_type='ai_verified'`, `ai_involvement_level=4` |
| AC-2.3 | `.pdf` in `external/reference/` → `author_type='external'`, `epistemic_status='reference'`, `vector_indexed=true` |
| AC-2.4 | Corrupt/zero-byte file → `ingestion_queue.status='failed'` with non-empty `error_message`; no partial registry entry |
| AC-2.5 | No-frontmatter document → non-empty `frontmatter_fields_inferred` list in registry |
| AC-2.6 | Re-dropping a modified file updates the existing registry row; no duplicate |

---

## Key Reference Files

| File | Role |
|---|---|
| `advisor_team/docs/phase-plans/librarian-phase-1.md` | Full implementation spec |
| `adhd_project_files/agno-agent-designs/librarian-team-design.md` | Master design — Pydantic models, frontmatter templates, design decisions |
| `advisor_team/shared.py` | Existing DB connection — append `librarian_knowledge` here |
| `advisor_team/AGENTS.md` | Project context, tech stack, architecture decisions |
