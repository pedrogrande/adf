# Schema Planning: S6 — `template_question`

**Date:** 2026-03-24
**Schema index:** Schema 6 of 15
**Status:** Draft

---

## 1. Context Summary

S6 models every canonical question in every template; it is the source of truth for question text, ordering, response type, and optional cross-question auto-population rules. This schema is foundational for S8 `response`, S10 `readiness_check`, S11 `open_decision`, and S12 `cross_reference`.

Existing artifacts:
- schema index: `design-docs/agentic-system-design/00-platform-design/schema/S0-platform-schemas.md`
- schema spec: `design-docs/agentic-system-design/00-platform-design/schema/S6-template-question-schema.md`
- no migration yet in `agentia/db/migrations/` for S6 (planned)
- no SQLAlchemy table module yet in `agentia/db/schema/` for S6 (planned)
- no tests yet for S6 (planned)

Dependencies:
- requires S3 `template_definition` to exist for template-level context
- requires S5 `template_section` to exist for `section_id` FK
- should be implemented after S5 and before S8/S10/S11/S12


## 2. Table Definition

### Table: `template_question`

| Field | Type | Nullable | Default | Notes |
| :-- | :-- | :-- | :-- | :-- |
| `id` | `UUID` | NOT NULL | `gen_random_uuid()` | PK |
| `section_id` | `UUID` | NOT NULL |  | FK → `public.template_section(id)` |
| `component_label` | `TEXT` | NOT NULL |  | e.g. `"2.1 — Agent Roster"` (transform UI label) |
| `question_text` | `TEXT` | NOT NULL |  | canonical question wording |
| `question_order` | `INTEGER` | NOT NULL |  | position within section |
| `response_type` | `TEXT` | NOT NULL |  | `long_text` / `short_text` / `boolean` / `select` / `table_row` / `checklist_item` |
| `is_required` | `BOOLEAN` | NOT NULL | `FALSE` | required field validator |
| `is_readiness_check` | `BOOLEAN` | NOT NULL | `FALSE` | part of readiness checklist (S10 mapping) |
| `is_identity_card_field` | `BOOLEAN` | NOT NULL | `FALSE` | part of top identity card |
| `guidance_text` | `TEXT` | NULL |  | optional help text for the question |
| `cross_ref_source_question_id` | `UUID` | NULL |  | FK → `public.template_question(id)` when auto-populated |
| `cross_ref_population_rule` | `TEXT` | NULL |  | free-text rule description (optional) |
| `template_version` | `TEXT` | NOT NULL |  | source template version at time of draft |
| `deprecated_at` | `TIMESTAMPTZ` | NULL |  | soft-deprecate question versions |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `now()` | auditing |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `now()` | auditing |

### Constraints

- `template_question_pkey` on (`id`)
- `template_question_fk_section` FK (`section_id`) REFERENCES `public.template_section(id)`
- Response type check: `template_question_response_type_check` on allowed values
- `question_order` >= 1 via check constraint (recommended)
- unique per section on order: `UNIQUE(section_id, question_order)` (recommended)
- optional: `UNIQUE(section_id, component_label)` to avoid duplicate query labels
- `cross_ref_source_question_id` either NULL or a valid existing question
- `deprecated_at` nullable (active when NULL)

### Indexes

- index on `section_id`
- index on `response_type` (optional for lookup)
- index on `is_readiness_check` (optional for checklist fetch)
- index on `is_identity_card_field` (optional for identity card lookup)


## 3. Implementation Files

1. Migration: `agentia/db/migrations/006_create_template_question.sql` (or next available number after S5/S4)
2. SQLAlchemy table module: `agentia/db/schema/template_question.py`
3. Tests: `agentia/tests/test_s6_template_question.py`
4. Design schema spec: `design-docs/agentic-system-design/00-platform-design/schema/S6-template-question-schema.md`
5. Planning doc: this file `project-docs/00-plat/S6-schema-planning.md`


## 4. Migration Guidance

- `SET search_path TO public;`
- `CREATE TABLE IF NOT EXISTS public.template_question (...)` with all fields, defaults, and constraints
- Neutral when dependencies are evolving: add FK constraints with `DEFERRABLE INITIALLY IMMEDIATE` to support rollout when S5 is in previous state
- apply `CREATE INDEX IF NOT EXISTS` for each non-unique index
- include idempotent `ALTER TABLE ... ADD CONSTRAINT IF NOT EXISTS` and `CREATE TYPE IF NOT EXISTS` if using an enum type construct


## 5. SQLAlchemy Core Table Module

`agentia/db/schema/template_question.py` should follow established pattern:
- import `sqlalchemy as sa`
- import `metadata` from `agentia.db.schema.users`
- define `template_question_table = sa.Table('template_question', metadata, ..., schema='public')`
- ensure `server_default=sa.text('gen_random_uuid()')` for `id` and `sa.text('now()')` for timestamps
- define columns with `nullable` properly as in migration


## 6. Test Plan and Acceptance Criteria

### Required tests (`agentia/tests/test_s6_template_question.py`)

1. table exists (`SELECT to_regclass('public.template_question')`)
2. expected columns exist with correct nullability, defaults, and data types
3. `section_id` FK to `public.template_section(id)` enforced
4. `response_type` accepts allowed values and rejects invalid values
5. `question_order` >= 1 constraint enforced
6. uniqueness for (`section_id`, `question_order`) enforced after insert
7. question insertion plus read path:
   - create template_definition row
   - create template_section row with template_id
   - create template_question row with section_id
   - verify lookup by id returns the same values
8. `is_required`/`is_readiness_check`/`is_identity_card_field` default false
9. `deprecated_at` default null; set and query a deprecated row
10. cross-ref behavior: it is possible to insert a question with `cross_ref_source_question_id` pointing to another existing question; ensure FK works
11. reject a question with `cross_ref_source_question_id` set to a non-existent question (FK violation)
12. idempotent migration: run migrations twice (or run file twice) with no errors

### Acceptance Criteria (AC)

AC-1: `public.template_question` table exists and has all schema-defined fields.
AC-2: PK on `id`, required FK to `public.template_section(id)`, and optional FK to self via `cross_ref_source_question_id`.
AC-3: `response_type` value set limited to defined enum list.
AC-4: `question_order` is non-null, `>=1`, and unique per section.
AC-5: boolean flags default to `FALSE` and can be set `TRUE`.
AC-6: `cross_ref_source_question_id` can be null and can reference another question; invalid values rejected.
AC-7: `deprecated_at` is nullable and allows soft deprecation while preserving history.
AC-8: `created_at` and `updated_at` default to `now()` and are non-null.
AC-9: Migration script is idempotent, and `to_regclass('public.template_question')` returns table name after migrate.
AC-10: SQLAlchemy table definition in `agentia/db/schema/template_question.py` matches the DDL shape and imports with no errors.


## 7. Integration Notes

- S8 `response` should include `question_id` FK to this table (already in S8 schema spec), so cross-schema referential integrity is crucial.
- S10 readiness checks and S11 open decisions need `question_id`; will point directly to this table.
- S12 cross-reference also relies on `template_question` as both source and target questions.
- Template-ordering and question-level workflows (section completeness, dependency checks) depend on stable `question_order` semantics and potentially additional unique constraints.


## 8. Developer Checklist (pre-handoff)

- Migration uses explicit `public.template_question` naming in SQL.
- SQLAlchemy model includes `schema='public'`.
- `agentia/db/schema/template_question.py` imports and resolves without module errors.
- `SELECT to_regclass('public.template_question')` returns non-null after migration.
- Pytest file `agentia/tests/test_s6_template_question.py` exists and passes.
- As a milestone, add a minimal seed question record in CI to validate that S8+S10+S11+S12 queries work once those schemas are in place.


## 9. Clarifications (as-needed)

1. Should `response_type` be an enumerated Postgres type (`CREATE TYPE response_type`) or text+CHECK? Existing schema uses CHECK, which is preferred for migration simplicity and sidesteps type migrations.
2. Are `component_label` and `template_version` required to be non-null by business logic? The current spec says required, but verify that old data loads for legacy templates may allow null.
3. Should `cross_ref_population_rule` have structured fields (e.g. JSON) rather than free text for automatic processing? If yes, plan to add a follow-up schema patch.
4. Should cascade deletes be set? (for `template_section` deletion in templates). Prefer `ON DELETE RESTRICT` (default) to preserve history; avoid cascade to avoid accidental mass removal.
5. Template-question lifecycle: we use soft deprecation through `deprecated_at`, not hard delete. Confirm logic in consuming services (S8 responds only to active questions).
