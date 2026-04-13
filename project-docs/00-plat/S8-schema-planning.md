# Schema Planning: S8 — `response`

**Date:** 2026-03-24
**Schema index:** Schema 8 of 15
**Status:** Draft

---

## 1. Context Summary

S8 models the user-provided and system-provided answer state for each question in each document instance. It is the primary source of truth for answer lookup and in-memory document generation. This schema is foundational for S9 `response_history`, S10 `readiness_check`, S11 `open_decision`, S12 `cross_reference`, and S13 `generated_document`.

Existing artifacts:
- schema index: `design-docs/agentic-system-design/00-platform-design/schema/S0-platform-schemas.md`
- schema spec: `design-docs/agentic-system-design/00-platform-design/schema/S8-response-schema.md`
- no migration yet in `agentia/db/migrations/` for S8
- no SQLAlchemy table module yet in `agentia/db/schema/` for S8
- no tests yet for S8

Dependencies:
- requires S7 `document_instance` to exist (document_id FK)
- requires S6 `template_question` to exist (question_id FK)
- requires S1 `users` to exist (responded_by FK)
- should be implemented after S7 and before S9/S10/S11/S12/S13

## 2. Table Definition

### Table: `response`

| Field | Type | Nullable | Default | Notes |
| :-- | :-- | :-- | :-- | :-- |
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `document_id` | UUID | NOT NULL |  | FK → `public.document_instance(id)` |
| `question_id` | UUID | NOT NULL |  | FK → `public.template_question(id)` |
| `response_text` | TEXT | NULL |  | for `long_text` / `short_text` |
| `response_structured` | JSONB | NULL |  | for `table_row` / `checklist_item` / `select` |
| `is_auto_populated` | BOOLEAN | NOT NULL | FALSE | auto-filled by cross-reference / other logic |
| `source_response_id` | UUID | NULL |  | FK → `public.response(id)` when auto-populated returns source version |
| `current_version` | INTEGER | NOT NULL | 1 | increments on each edit (start at 1) |
| `responded_by` | UUID | NOT NULL |  | FK → `public.users(id)` |
| `responded_at` | TIMESTAMPTZ | NOT NULL | `now()` | last edit timestamp |
| `is_flagged` | BOOLEAN | NOT NULL | FALSE | for review follow-up |
| `flag_reason` | TEXT | NULL |  | optional review note |

### Constraints

- `response_pkey` PRIMARY KEY (`id`)
- `response_fk_document` FOREIGN KEY (`document_id`) REFERENCES `public.document_instance(id)`
- `response_fk_question` FOREIGN KEY (`question_id`) REFERENCES `public.template_question(id)`
- `response_fk_responded_by` FOREIGN KEY (`responded_by`) REFERENCES `public.users(id)`
- `response_fk_source_response` FOREIGN KEY (`source_response_id`) REFERENCES `public.response(id)`
- `response_version_check` CHECK (`current_version >= 1`)
- `response_auto_populated_source_check` CHECK (`is_auto_populated = FALSE OR source_response_id IS NOT NULL`)
- `response_content_check` optional: enforce either `response_text` OR `response_structured` is non-null (consider future strictness depending on `template_question.response_type`)
- `response_question_document_uniqueness` UNIQUE (`document_id`, `question_id`) (current active response per question+document)

### Indexes

- index on `document_id`
- index on `question_id`
- index on `responded_by`
- index on `is_auto_populated`
- index on `is_flagged`

## 3. Implementation Files

1. Migration: `agentia/db/migrations/009_create_response.sql` (or next available after S7/S8 sequence)
2. SQLAlchemy table module: `agentia/db/schema/response.py`
3. Tests: `agentia/tests/test_s8_response.py`
4. Design schema spec: `design-docs/agentic-system-design/00-platform-design/schema/S8-response-schema.md`
5. Planning doc: `project-docs/00-plat/S8-schema-planning.md`

## 4. Migration Guidance

- `SET search_path TO public;`
- `CREATE TABLE IF NOT EXISTS public.response (...)` using explicit `public.` in names
- Add all constraints in migration, keeping DDL authoritative
- Check idempotency: `CREATE TABLE IF NOT EXISTS`, `CREATE INDEX IF NOT EXISTS`, `ALTER TABLE ... ADD CONSTRAINT IF NOT EXISTS`
- Use `DEFERRABLE INITIALLY IMMEDIATE` for FK constraints if necessary to ease rollout with concurrent migrations.

## 5. SQLAlchemy Core Table Module

`agentia/db/schema/response.py`

- imports `sqlalchemy as sa` and `metadata` from any existing schema module (`agentia.db.schema.users`), as pattern
- defines `response_table = sa.Table('response', metadata, ..., schema='public')`
- columns:
  - id: `sa.UUID(as_uuid=True)` nullable=False, server_default=sa.text('gen_random_uuid()')
  - document_id: `sa.UUID(as_uuid=True)` nullable=False
  - question_id: `sa.UUID(as_uuid=True)` nullable=False
  - response_text: `sa.Text()` nullable=True
  - response_structured: `sa.JSON()` or `sa.dialects.postgresql.JSONB` nullable=True
  - is_auto_populated: `sa.Boolean()` nullable=False, server_default=sa.text('FALSE')
  - source_response_id: UUID nullable=True
  - current_version: `sa.Integer()` nullable=False, server_default=sa.text('1')
  - responded_by: UUID nullable=False
  - responded_at: `sa.DateTime(timezone=True)` nullable=False, server_default=sa.text('now()')
  - is_flagged: `sa.Boolean()` nullable=False, server_default=sa.text('FALSE')
  - flag_reason: `sa.Text()` nullable=True
- schema='public'

## 6. Test Plan and Acceptance Criteria

### Test cases (`agentia/tests/test_s8_response.py`)

1. table exists via `SELECT to_regclass('public.response')`
2. expected columns exist and nullability matches spec
3. `document_id` FK reference to `public.document_instance(id)` enforced
4. `question_id` FK reference to `public.template_question(id)` enforced
5. `responded_by` FK to `public.users(id)` enforced
6. `source_response_id` FK to `public.response(id)` enforced and nullable
7. `current_version` default 1, and check rejects values < 1
8. `responded_at` default now, non-null
9. `is_auto_populated` default false
10. `is_auto_populated=true` requires `source_response_id` non-null (check constraint)
11. unique constraint on (`document_id`, `question_id`) enforced
12. `is_flagged` default false, `flag_reason` text can be inserted when flagged
13. optional: `response_text` and `response_structured` cannot both be null (if implemented as check)
14. insert and update path for versioning behavior (simulate edit: increment `current_version`, create row or update row + push S9 record)
15. migration idempotency: running migration twice no error and `to_regclass` returns table name

### Acceptance criteria

AC-1: `public.response` exists with required fields.
AC-2: PK and FKs as specified: document, question, user, and source response.
AC-3: `current_version` check enforces >= 1.
AC-4: `is_auto_populated` check enforces source reference constraint.
AC-5: one active response per (document_id, question_id) via unique constraint.
AC-6: correct defaults: `gen_random_uuid()`, `now()`, `FALSE`, `1`.
AC-7: nullable/required for fields in direct line with schema spec.
AC-8: `response` object is queryable in SQLAlchemy via `agentia/db/schema/response.py` and imports without error.
AC-9: migration file is idempotent and uses explicit `public.` names.
AC-10: full schema pipeline verification (S6+S7+S8+S9+S10) can be referenced in at least one integration test or migration smoke query.

## 7. Integration Notes

- S8 is the API data layer for response content, supporting document generation and readiness/open decision calculations.
- `response.document_id` joins to `document_instance`; read-only views in UI and generation engine should key this relationship.
- `response.question_id` joins to `template_question`; required for question text, label and type semantics.
- `response.current_version` is incremented when a response updates; S9 history writes should happen in the same transaction.
- S10 readiness and S11 open_decision rely on `question_id` and document state and should not require `response` to be immutable for lookups.
- Avoid cascade delete for document/question users; prefer RESTRICT to preserve history and audit integrity.

## 8. Developer Checklist (pre-handoff)

- Migration uses explicit `public.response` naming.
- SQLAlchemy model has `schema='public'` as last `sa.Table()` arg.
- `agentia/db/schema/response.py` imports without error.
- Running `agentia.migrate.run()` and then `SELECT to_regclass('public.response')` returns `'public.response'`.
- `pytest agentia/tests/test_s8_response.py` passes.
- Add a minimal seed row in CI for at least one response to support S9/S10/S11 pipeline smoke tests (if possible).

## 9. Clarifications

1. Should we enforce `response_type`-specific storage rule in DB (e.g. require `response_text` for `long_text` and `response_structured` for `table_row`) or leave it to application logic?
2. Should `source_response_id` be restricted to responses with the same `question_id` and/or same `document_id`? (Cross-document transclusion could be useful but requires explicit policy.)
3. If reuse of a `response` row history is required, should `current_version` be managed by DB trigger or application code? For S8 as schema, enforce `>=1`; application increments.
4. Should there be an eventual `response_status` (draft/completed/archived) field, or is that derived from `document_instance.status`?
