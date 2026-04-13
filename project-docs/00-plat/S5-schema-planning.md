# Schema Planning: S5 — `template_section`

**Date:** 2026-03-24
**Schema index:** Schema 5 of 15
**Status:** Draft

---

## 1. Context

S5 models section-level structure within each template definition (S3). It is required by S4 (`template_dependency`) for `section_complete` dependency paths, and by S6 (`template_question`) for linking questions to sections.

Existing artifacts:
- schema index: `design-docs/agentic-system-design/00-platform-design/schema/S0-platform-schemas.md`
- schema spec: `design-docs/agentic-system-design/00-platform-design/schema/S5-template-section-schema.md`
- S4 planning already notes dependency on S5: `project-docs/00-plat/S4-schema-planning.md`
- no migration yet in `agentia/db/migrations/` for S5
- no SQLAlchemy table module yet in `agentia/db/schema/` for S5
- no tests yet for S5

Dependencies:
- requires S3 `template_definition` to exist
- must be implemented before finalizing S4 `required_section_id` FK constraint in dependency logic (or use deferred constraint during rollout)

## 2. Table Definition

### Table: `template_section`

| Field | Type | Notes |
| :-- | :-- | :-- |
| `id` | UUID PK, NOT NULL DEFAULT `gen_random_uuid()` |  |
| `template_id` | UUID NOT NULL FK → `public.template_definition(id)` | section belongs to template |
| `section_number` | TEXT NOT NULL | e.g. `"2"`, `"2.1"` |
| `section_title` | TEXT NOT NULL | |
| `section_description` | TEXT NULL | guidance text below heading |
| `ordering` | INTEGER NOT NULL | ordering within this template |
| `section_role` | TEXT NOT NULL | CHECK in `('standard','identity_card','register_table','readiness_checklist','open_decisions')` |
| `created_at` | TIMESTAMPTZ NOT NULL DEFAULT `now()` |  |
| `updated_at` | TIMESTAMPTZ NOT NULL DEFAULT `now()` |  |

### Constraints

- PK `template_section_pkey` on `id`
- FK `template_section_fk_template` on `template_id` to `public.template_definition(id)`
- CHECK `template_section_section_role_check` on allowed `section_role` values
- optional CHECK `template_section_number_not_empty` if non-empty required
- optional FK integrity: ensure `ordering >= 1` and unique per template via composite unique constraint `UNIQUE(template_id, ordering)` or `UNIQUE(template_id, section_number)` (recommended for idempotence)

### Indexes

- index on `template_id`
- index on `ordering` (or unique composite index if enforced)

## 3. Implementation files

1. Migration: `agentia/db/migrations/005_create_template_section.sql` (or next available migration number, possibly 006 if S4 is being added in parallel)
2. SQLAlchemy table module: `agentia/db/schema/template_section.py`
3. Tests: `agentia/tests/test_s5_template_section.py`
4. Schema spec doc: `design-docs/agentic-system-design/00-platform-design/schema/S5-template-section-schema.md` (existing source)
5. Planning doc: current file `project-docs/00-plat/S5-schema-planning.md`

## 4. Migration guidance

- use `SET search_path TO public;`
- `CREATE TABLE IF NOT EXISTS public.template_section (...)` with constraints & defaults
- include explicit `schema='public'` relationship in SQLAlchemy module
- create indexes `IF NOT EXISTS`
- mix `ALTER TABLE ... ADD CONSTRAINT IF NOT EXISTS` for incremental idempotency
- if S4 is being rolled out before S5 is fully deployed, align with local migration ordering: create S5 migration before any S4 migration that adds `required_section_id` FK.

## 5. SQLAlchemy Core table module

`agentia/db/schema/template_section.py` should mirror the migration.

Pattern from existing modules:
- `import sqlalchemy as sa`
- `from agentia.db.schema.users import metadata`
- `template_section_table = sa.Table(..., schema='public')`
- columns with `nullable`/`server_default`

`section_role` could be `sa.Text()` with allowed values enforced in migration, not duplicated in Python model.

## 6. Test plan and acceptance criteria

Common test scaffolding is in existing files (`agentia/tests/test_s3_template_definition.py`).

### Test cases in `agentia/tests/test_s5_template_section.py`

1. table exists (`SELECT to_regclass('public.template_section')`).
2. all expected columns exist (`information_schema.columns`).
3. `template_id` FK references `public.template_definition(id)`.
4. `section_role` accepts known values and rejects invalid values.
5. `section_number`/`section_title` requiredness enforced by NOT NULL.
6. `ordering` can be inserted as positive integer; check rejection of `0`/negative if enforced.
7. default `created_at` and `updated_at` values set by `now()`.
8. insert row with references: create template_definition row, then template_section row with that template_id.
9. optional unique constraint validation for per-template `section_number` or `ordering` (if implemented).
10. migration idempotency: `agentia.migrate.run()` can be run twice.

### Acceptance criteria

AC-1: `public.template_section` exists in DB.
AC-2: includes expected columns with correct nullability and defaults.
AC-3: PK, template FK, and section_role CHECK exist and enforce values.
AC-4: `template_section_table` object exists in `agentia/db/schema/template_section.py` with `schema='public'`.
AC-5: section insertion respects per-template relationship and rejects missing template.
AC-6: if unique constraint inserted, duplicate (template_id, ordering/section_number) is rejected.
AC-7: migration is repeatable and idempotent.

## 7. Integration notes

- S5 is required by S4 reference `required_section_id` for `section_complete` dependencies.
- S6 will reference `template_section.id`; coordinate ordering of migrations so S5 migration runs before S6 migration.
- S4 planning already flagged the need for `DEFERRABLE` semantics to avoid cross-migration FK ordering issues; keep that in mind if S4 migration is created concurrently.

## 8. Rollout strategy (parallel with S4)

1. Implement and test S5 first; ensure migration number precedes S4 migration that creates `required_section_id` FK.
2. Implement S4 in parallel, using `template_section` as dependency target.
3. Add S6 migration after S5 and S4 due to section dependency.
4. Run full integration tests with S3+S4+S5 hooks.

## 9. Developer checklist (pre-handoff)

- Migration SQL uses explicit `public.<table>` naming.
- SQLAlchemy model has `schema='public'` on `sa.Table()`.
- No import errors in `agentia/db/schema/template_section.py`.
- `SELECT to_regclass('public.template_section')` returns table name, not NULL.
- `pytest agentia/tests/test_s5_template_section.py` passes.

## 10. Clarifications (if needed)

1. Should `section_role` use native Postgres ENUM or TEXT + CHECK? Current style leans CHECK.
2. Should ordering constraints be strict (`>=1`) and unique per template?
3. Should there be a unique constraint on `(template_id, section_number)` or `(template_id, ordering)`? (Recommended for stable UI sorting.)
4. Should `section_description` be required for all role types or optional? Current spec says TEXT (null allowed).
5. Should `section_role` include extension values (future) and should this be an updatable list at app level?
