# Schema Planning: S9 — `response_history`

**Date:** 2026-03-24
**Schema index:** Schema 9 of 15
**Status:** Draft

---

## 1. Context Summary

`response_history` is an append-only audit log for all changes to `response` rows (S8). It provides immutable provenance for debugging, audit, rollback analysis, and event-sourcing.

From spec (`design-docs/agentic-system-design/00-platform-design/schema/S9-response-history-schema.md`):
- `id`, `response_id`, `version`, `response_text`, `response_structured`, `changed_by`, `changed_at`, `change_reason`
- no UPDATE/DELETE permitted (enforced by DB privileges/role policy)

Dependencies:
- S1 `users` (changed_by FK)
- S8 `response` (response_id FK and version alignment semantics)

Downstream consumers:
- audit/history views
- S10 readiness snapshots and reconciliation
- debugging and rollback tooling

---

## 2. Table Definition

### Table: `response_history`

| Field | Type | Nullable | Default | Notes |
| :-- | :-- | :-- | :-- | :-- |
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `response_id` | UUID | NOT NULL |  | FK `public.response(id)` |
| `version` | INTEGER | NOT NULL | 1 | `response.current_version` at snapshot |
| `response_text` | TEXT | NULL |  | persist from `response` |
| `response_structured` | JSONB | NULL |  | persist from `response` |
| `changed_by` | UUID | NOT NULL |  | FK `public.users(id)` |
| `changed_at` | TIMESTAMPTZ | NOT NULL | `now()` | snapshot time |
| `change_reason` | TEXT | NULL |  | optional user/system reason |

### Constraints

- `response_history_pkey` PRIMARY KEY (`id`)
- `response_history_fk_response` FOREIGN KEY (`response_id`) REFERENCES `public.response(id)`
- `response_history_fk_changed_by` FOREIGN KEY (`changed_by`) REFERENCES `public.users(id)`
- `response_history_version_check` CHECK (`version >= 1`)
- `response_history_response_version_unique` UNIQUE (`response_id`, `version`)
- optional check: `NOT (response_text IS NULL AND response_structured IS NULL)` (if full snapshot requires at least one payload)

Additional policy:
- no UPDATE or DELETE on `public.response_history` in normal operational role
  - implement in migration by revoking UPDATE/DELETE from `public` roles and granting only INSERT/SELECT as needed
  - optional RLS policy on table to block row modifications

### Indexes

- index on `response_id`
- index on `(response_id, version)` (unique already implies index)
- index on `changed_by`
- index on `changed_at` (for audit timeline queries)

---

## 3. Implementation Files

1. Migration: `agentia/db/migrations/009_create_response_history.sql` (or next available after S8)
2. SQLAlchemy table module: `agentia/db/schema/response_history.py`
3. Tests: `agentia/tests/test_s9_response_history.py`
4. Spec source review: `design-docs/agentic-system-design/00-platform-design/schema/S9-response-history-schema.md`
5. Planning doc: `project-docs/00-plat/S9-schema-planning.md`

---

## 4. Migration Guidance

- `SET search_path TO public;`
- `CREATE TABLE IF NOT EXISTS public.response_history ...`
- explicit `public.` qualification for table/constraint references
- ensure `idempotent` migration semantics:
  - `CREATE INDEX IF NOT EXISTS`
  - `ALTER TABLE ... ADD CONSTRAINT IF NOT EXISTS` for each constraint
- enforce write-mode:
  - `REVOKE UPDATE, DELETE ON public.response_history FROM public;`
  - `GRANT INSERT, SELECT ON public.response_history TO <app_role>`
  - if project uses role insert patterns, make sure role name aligns with existing migrations
- optionally create trigger function for immutable enforcement as additional guard:
  - `CREATE FUNCTION prevent_response_history_update_delete() RETURNS trigger ...`
  - apply `BEFORE UPDATE OR DELETE` to raise exception

---

## 5. SQLAlchemy Core Table Module

`agentia/db/schema/response_history.py`

- import `sqlalchemy as sa`, `metadata` from `agentia.db.schema.users` or common module
- define `response_history_table = sa.Table('response_history', metadata, ... , schema='public')`
- columns:
  - `id`: `sa.Column('id', sa.UUID(as_uuid=True), primary_key=True, nullable=False, server_default=sa.text('gen_random_uuid()'))`
  - `response_id`: `sa.Column('response_id', sa.UUID(as_uuid=True), nullable=False)`
  - `version`: `sa.Column('version', sa.Integer(), nullable=False, server_default=sa.text('1'))`
  - `response_text`: `sa.Column('response_text', sa.Text(), nullable=True)`
  - `response_structured`: `sa.Column('response_structured', sa.dialects.postgresql.JSONB(), nullable=True)`
  - `changed_by`: `sa.Column('changed_by', sa.UUID(as_uuid=True), nullable=False)`
  - `changed_at`: `sa.Column('changed_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()'))`
  - `change_reason`: `sa.Column('change_reason', sa.Text(), nullable=True)`
- optionally include `sa.CheckConstraint('version >= 1', name='response_history_version_check')`
- include `sa.UniqueConstraint('response_id', 'version', name='response_history_response_version_unique')`
- ensure this module is importable without runtime dependency loops

---

## 6. Test Plan

`agentia/tests/test_s9_response_history.py`

Prerequisite fixtures:
- create a user in `public.users`
- create a response row in `public.response` (with required document/question/user state from S8 dependencies)

Core tests:
1. Table exists via `SELECT to_regclass('public.response_history')`
2. Column presence and nullability via `information_schema.columns`
3. PK exists on `id`
4. FK `response_id` references `public.response(id)` (insert invalid id fails)
5. FK `changed_by` references `public.users(id)` (insert invalid id fails)
6. `version` default of 1 (insert row without version) and `CHECK (version >= 1)` rejects 0/-1
7. Unique constraint on `response_id`, `version` rejects duplicates for same response id
8. `changed_at` default now and non-null
9. `changed_by` required
10. inserted row content is queryable and matches source `response` data snapshot semantics
11. `INSERT` allowed; `UPDATE`/`DELETE` disallowed for operational role (verify Postgres permissions or trigger guard)
12. Optional: `response_text` + `response_structured` not both null if enforcing that check

Integration tests:
- writing a `response` edit path in S8 behavior should insert into `response_history` and keep snapshot. (may be outside this schema-only test, but good as later BDD)

---

## 7. Acceptance Criteria

AC-1: `public.response_history` table exists and has schema as specified.
AC-2: id is PK, not nullable, server-generated with `gen_random_uuid()`.
AC-3: response_id FK enforces link to `public.response(id)`.
AC-4: changed_by FK enforces link to `public.users(id)`.
AC-5: version integer enforces >=1 and uniqueness per `response_id`.
AC-6: changed_at defaults to now, cannot be null.
AC-7: no update/delete on `response_history` for app role; insert-only enforcement configured.
AC-8: migration uses explicit `public.` references and is idempotent.
AC-9: SQLAlchemy model in `agentia/db/schema/response_history.py` declares `schema='public'` and imports without error.
AC-10: tests in `agentia/tests/test_s9_response_history.py` cover core constraints and permissions and pass.

---

## 8. Developer Checklist (pre-handoff)

- [ ] Migration file `agentia/db/migrations/009_create_response_history.sql` created with explicit `public.*` table names.
- [ ] SQLAlchemy table at `agentia/db/schema/response_history.py` includes schema='public' at end.
- [ ] All constraints from planning are present in migration.
- [ ] Permissions guard added for no UPDATE/DELETE.
- [ ] Test file created and verifies all ACs.
- [ ] `pytest agentia/tests/test_s9_response_history.py` passes.
- [ ] `agentia.migrate.run()` completes and `SELECT to_regclass('public.response_history')` returns non-null.
- [ ] Plan reference updated in release notes or project docs as needed.

---

## 9. Clarifications

1. Should `response_history` store full response row (including `is_auto_populated`, `source_response_id`, `is_flagged`, etc.) or only minimal published fields? Spec currently minimal; confirm with Product.
2. How to manage history amplification for high-volume changes (partitioning or archive strategy)? not required for MVP.
3. Should `change_reason` be required for manual changes only, or optional always? planning uses optional text for now.
4. Should historical row freeze be enforced via `ON DELETE RESTRICT` from `response`? plan currently allows cascade/deletion policy maybe `NO ACTION` to preserve history; requirement says immutable.
