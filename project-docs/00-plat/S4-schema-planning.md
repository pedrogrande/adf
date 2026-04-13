# Schema Planning: S4 — `template_dependency`

**Date:** 2026-03-24
**Schema index:** Schema 4 of 15
**Status:** Draft

---

## 1. Context Summary

S4 defines template dependency relationships that represent cross-template sequencing and partial completion requirements in the design workflow.

Existing artifacts in repo:
- schema index: `design-docs/agentic-system-design/00-platform-design/schema/S0-platform-schemas.md` includes `Schema 4: template_dependency`
- schema stub: `design-docs/agentic-system-design/00-platform-design/schema/S4-template-dependency-schema.md`
- no migration exists yet for S4 in `agentia/db/migrations/`
- no SQLAlchemy table exists yet in `agentia/db/schema/`
- no tests exist yet in `agentia/tests/`

S4 depends on S3 `template_definition` and S5 `template_section` (for section-level dependencies), with S3 already implemented.

## 2. Table Definition

### Table: `template_dependency`

| Field | Type | Notes |
| :-- | :-- | :-- |
| `id` | `UUID` PK | default `gen_random_uuid()` |
| `template_id` | `UUID` NOT NULL FK → `template_definition(id)` | row being unlocked |
| `depends_on_template_id` | `UUID` NOT NULL FK → `template_definition(id)` | prerequisite template |
| `dependency_type` | `TEXT` NOT NULL | `must_complete` / `section_complete` / `informs` |
| `required_section_id` | `UUID` NULL FK → `template_section(id)` | required only when dependency_type=`section_complete` |
| `created_at` | `TIMESTAMPTZ` NOT NULL DEFAULT `now()` |
| `updated_at` | `TIMESTAMPTZ` NOT NULL DEFAULT `now()` |

### Constraints

- `template_dependency_pkey` PK (`id`)
- `template_dependency_fk_template` FK (`template_id`) REFERENCES `public.template_definition(id)`
- `template_dependency_fk_depends_on` FK (`depends_on_template_id`) REFERENCES `public.template_definition(id)`
- `template_dependency_dependency_type_check` CHECK (`dependency_type` IN ('must_complete', 'section_complete', 'informs'))
- `template_dependency_section_check` CHECK ((`dependency_type` <> 'section_complete' AND `required_section_id` IS NULL) OR (`dependency_type` = 'section_complete' AND `required_section_id` IS NOT NULL))
- `template_dependency_req_section_fk` FK (`required_section_id`) REFERENCES `public.template_section(id`) (for section_complete paths)
- optional unique constraints to protect cycles/dupe edges:
  - `UNIQUE(template_id, depends_on_template_id, dependency_type, required_section_id)`

### Indexes

- index on `template_id`
- index on `depends_on_template_id`
- index on `dependency_type` (optional, for filter performance)

## 3. Implementation Files

1. `agentia/db/migrations/005_create_template_dependency.sql` (or next migration number)
2. `agentia/db/schema/template_dependency.py`
3. `agentia/tests/test_s4_template_dependency.py`
4. `design-docs/agentic-system-design/00-platform-design/schema/S4-template-dependency-schema.md` (existing; should be used as reference)
5. This planning document: `project-docs/00-plat/S4-schema-planning.md`

## 4. Migration Guidance

- use `SET search_path TO public;`
- `CREATE TABLE IF NOT EXISTS public.template_dependency (...);`
- `CONSTRAINT ...` definitions as above
- idempotent `ALTER TABLE` + `ADD CONSTRAINT IF NOT EXISTS` patterns for check constraints to keep migrations repeatable
- create indexes via `CREATE INDEX IF NOT EXISTS`

## 5. SQLAlchemy Core Table Module

`agentia/db/schema/template_dependency.py` should follow existing style:
- import `sqlalchemy as sa`
- import `metadata` from `agentia.db.schema.users`
- define `template_dependency_table = sa.Table(..., schema='public')`
- column types and defaults matching migration

## 6. Test Plan and Acceptance Criteria

### Required tests (`agentia/tests/test_s4_template_dependency.py`)

1. table exists (`to_regclass('public.template_dependency')`)
2. required columns exist and no extras are missing
3. FK constraints in place for `template_id`, `depends_on_template_id`, `required_section_id`
4. `dependency_type` accepts the three enumerated values
5. `dependency_type` rejects invalid values
6. `required_section_id` null for `must_complete` and `informs`
7. `required_section_id` non-null when `section_complete` and column exists
8. `section_complete` with missing `required_section_id` violates constraint
9. insert+select scenario with both template ids populated, verify row persists
10. unique edge guard (if implemented) rejects duplicate dependencies
11. migration idempotency (`run migrate` twice no failure)
12. reference data: must be able to create template_definition rows first and then dependency row

### Acceptance Criteria (AC)

AC-1: `public.template_dependency` table exists.
AC-2: Schema includes exactly (`id`, `template_id`, `depends_on_template_id`, `dependency_type`, `required_section_id`, `created_at`, `updated_at`).
AC-3: `id` is UUID PK with default `gen_random_uuid()`.
AC-4: `template_id` and `depends_on_template_id` are non-null FK to `public.template_definition(id)`.
AC-5: `dependency_type` is constrained to required enum values.
AC-6: `section_complete` must have `required_section_id` not null; non-section dependencies must have it null.
AC-7: `created_at` and `updated_at` default to `now()`, not null.
AC-8: No broken/incomplete referential integrity: `template_id` and `depends_on_template_id` cannot point to absent templates.
AC-9: SQLAlchemy `template_dependency_table` exists with same columns and schema attribute `public`.
AC-10: migration file is idempotent and can be re-applied safely.

## 7. Integration Notes

- S4 is logically referenced by workflows that evaluate if a template can be started/completed.
- Domain logic may be in service layer (not part of schema): `can_unlock(template_id)` should inspect S4 and template statuses.
- Template section lookup (S5) is needed once `required_section_id` can be populated; if S5 is not yet migrated, the FK may need `DEFERRABLE INITIALLY DEFERRED` or a nullable relationship until S5 exists.

## 8. Clarifying Questions

1. Should `dependency_type` be stored as a Postgres `ENUM` type (`CREATE TYPE`) or `TEXT` + CHECK constraint? (existing patterns use CHECK for S3 and S2.)
2. For `section_complete`, must `required_section_id` reference a section that belongs to the same `template_id` (cross-table consistency); should this be enforced by DB constraint/triggers or application logic?
3. Should we enforce acyclic dependencies in DB (for `template_id -> depends_on_template_id`) or leave cycle detection to the consuming service layer?
4. Should dependency edges be version-bound (i.e., `template_definition.version` coupled) or apply across all versions of templates by `id`? If needed, should this model include `depends_on_template_version` etc?
5. Is `probability`/`weight` needed in this relation for optional vs recommended dependency (future extension)?

---

*Next step:* implement `005_create_template_dependency.sql` + `agentia/db/schema/template_dependency.py` + tests, then run `pytest agentia/tests/test_s4_template_dependency.py`. 
