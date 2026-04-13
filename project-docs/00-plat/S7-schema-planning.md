# Schema Planning: S7 — `document_instance`

**Date:** 2026-03-24
**Schema index:** Schema 7 of 15
**Status:** Draft

---

## 1. Context Summary

`document_instance` tracks a concrete template fill-in for a design system (or agent). It is the stateful representation that drives readiness checklist, open decisions, and generated documents.

From spec (`design-docs/agentic-system-design/00-platform-design/schema/S7-document-instance-schema.md`):
- `id`, `system_id` (FK -> design_system), `template_id` (FK -> template_definition)
- `instance_label`, `status` enum
- `completion_percentage`, `readiness_checklist_passed`, `open_decisions_count`
- `template_version_at_creation`, `created_at`, `created_by` (FK -> users)
- `completed_at`, `locked_at`

Business rule: one `document_instance` per document type per system, except `agent_spec` where one per agent. This implies strong semantics around uniqueness and status transitions.

Dependencies:
- S1 `users`
- S2 `design_system`
- S3 `template_definition`

Downstream schemas that link to S7:
- S8 `response` (document_id fk)
- S10 `readiness_check`
- S11 `open_decision`
- S12 `cross_reference`
- S13 `generated_document`

---

## 2. Table Definition

### Table: `document_instance`

| Field | Type | Nullable | Default | Notes |
| :-- | :-- | :-- | :-- | :-- |
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `system_id` | UUID | NOT NULL | — | FK `public.design_system(id)` |
| `template_id` | UUID | NOT NULL | — | FK `public.template_definition(id)` |
| `instance_label` | TEXT | NOT NULL | — | E.g. agent name, or template title |
| `status` | TEXT | NOT NULL | `'not_started'` | Check enum (`not_started`,`in_progress`,`complete`,`locked`) |
| `completion_percentage` | INTEGER | NOT NULL | 0 | check 0..100 |
| `readiness_checklist_passed` | BOOLEAN | NOT NULL | FALSE | boolean |
| `open_decisions_count` | INTEGER | NOT NULL | 0 | integer >= 0 |
| `template_version_at_creation` | TEXT | NOT NULL | — | Immutable snapshot version |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | audit timestamp |
| `created_by` | UUID | NOT NULL | — | FK `public.users(id)` |
| `completed_at` | TIMESTAMPTZ | NULL | NULL | set when status becomes complete |
| `locked_at` | TIMESTAMPTZ | NULL | NULL | set when dependent doc workflow begins |

### Constraints

- `document_instance_pkey` PRIMARY KEY (`id`)
- `document_instance_fk_system` FOREIGN KEY (`system_id`) REFERENCES `public.design_system(id)`
- `document_instance_fk_template` FOREIGN KEY (`template_id`) REFERENCES `public.template_definition(id)`
- `document_instance_fk_created_by` FOREIGN KEY (`created_by`) REFERENCES `public.users(id)`
- `document_instance_status_check` CHECK (`status` IN ('not_started','in_progress','complete','locked'))
- `document_instance_completion_percentage_check` CHECK (`completion_percentage >= 0 AND completion_percentage <= 100`)
- `document_instance_open_decisions_count_check` CHECK (`open_decisions_count >= 0`)
- uniqueness: `document_instance_system_template_label_unique` UNIQUE (`system_id`, `template_id`, `instance_label`)
  - supports one document-type+label per system; includes agent_spec uniqueness by agent name.

### Indexes

- index on `(system_id)`
- index on `(template_id)`
- index on `(status)`
- index on `(created_by)`
- optionally partial index on (`open_decisions_count`) if needed for active decision queries (future optimization).

---

## 3. Implementation Approach

### 3.1 Migration

File: `agentia/db/migrations/008_create_document_instance.sql`

- `SET search_path TO public;`
- `CREATE TABLE IF NOT EXISTS public.document_instance (...)` with columns and constraints above.
- create indexes with `IF NOT EXISTS`.
- explicit public schema in all table references (addresses checklist in developer instructions).
- idempotent semantics for safe re-run.

### 3.2 SQLAlchemy model

File: `agentia/db/schema/document_instance.py`

- `document_instance_table = sa.Table('document_instance', metadata, ...)` with matching columns.
- server defaults: `gen_random_uuid()`, `now()`, `FALSE`, `0`.
- schema set to `public`.
- no CHECK constraints in model (raw migration authoritative).
- include in module docs that DDL is authoritative.

### 3.3 Tests

File: `agentia/tests/test_s7_document_instance.py`

Shared fixtures: `apply_migrations`, `conn`, `rollback_after_test` from existing tests.

Helper factories:
- `_insert_user` (reuse simple user insert as in S2)
- `_insert_system` (insert into `design_system` with required fields)
- `_insert_template` (insert into `template_definition` with minimal data)

Tests:
1. table exists via `SELECT to_regclass('public.document_instance')`
2. all columns presence via information schema
3. column types (id uuid, created_at timestamp with time zone, etc.)
4. `status` defaults to `not_started`
5. `status` valid values accepted and invalid raises `CheckViolation`
6. `completion_percentage` constraints 0..100 and invalid values raise `CheckViolation`
7. `readiness_checklist_passed` default false
8. `open_decisions_count` default 0 and cannot be negative
9. FK constraints for `system_id`, `template_id`, `created_by`
10. unique constraint on (`system_id`, `template_id`, `instance_label`)
11. adding `completed_at` and `locked_at` nullable behavior
12. sanity row insert using valid references (returns non-null id)

Optional AC tests:
- verify immediate timestamp default and `template_version_at_creation` required.
- verify duplicates conflict for unique constraint.

### 3.4 Migration ordering

- Add to `agentia/db/migrations/` as `008_...` and ensure `agentia/migrate.py` applies in numeric order.
- Confirm no preexisting references, run tests after migration.

### 3.5 CI/Integration checkboxes

- run `pytest agentia/tests/test_s7_document_instance.py -v`
- run `pytest` full suite builds included with S8..S15 once S7 in place.
- run `agentia.migrate.run()` in local DB; `SELECT to_regclass('public.document_instance')` for existence.

---

## 4. Acceptance Criteria

AC-1: `document_instance` table exists in public schema.
AC-2: Exactly the fields specified in S7 doc are present with correct types.
AC-3: `id` default is `gen_random_uuid()` and cannot be null.
AC-4: FK constraints enforce referential integrity to `design_system`, `template_definition`, `users`.
AC-5: `status` defaults to `not_started`; allowed values are in the enum set; invalid value rejected.
AC-6: `completion_percentage` defaults to 0; allowed range 0..100; out of range rejected.
AC-7: `readiness_checklist_passed` defaults false.
AC-8: `open_decisions_count` defaults 0; cannot be negative.
AC-9: `template_version_at_creation` is required and non-null.
AC-10: `created_at` defaults to `now()` and is not null.
AC-11: `created_by` required and FK enforced.
AC-12: `completed_at` and `locked_at` are nullable by default.
AC-13: unique constraint on (`system_id`,`template_id`,`instance_label`) enforced.
AC-14: migration is idempotent (re-run with no error) and object exists after run.
AC-15: SQLAlchemy table definition is in `agentia/db/schema/document_instance.py` and queryable via `document_instance_table.c`.

---

## 5. Out of Scope

- Workflow-state triggers (e.g. automated status transitions or completion % computation).
- application-level enforcement of document lifecycle rules beyond constraints.
- audit event creation (S15 audit_event handles event-level trace records).
- downstream `response` read/write behavior (S8 focus).
