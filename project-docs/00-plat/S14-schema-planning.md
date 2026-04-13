# Schema Planning: S14 — `collaborator`

**Date:** 2026-03-25
**Schema index:** Schema 14 of 15
**Status:** Draft

---

## 1. Context Summary

`collaborator` is the access-control membership table for a `design_system` (S2), mapping user accounts (S1) to system-level roles. It enables role-based authorization and audit history for team collaborations.

From spec (`design-docs/agentic-system-design/00-platform-design/schema/S14-collaborator-schema.md`):
- `id`, `system_id` (FK -> design_system), `user_id` (FK -> users)
- `role` (enum: owner/editor/reviewer/viewer)
- `granted_by` (FK -> users), `granted_at`
- `revoked_at` (nullable, active if NULL)

Business rules:
- A user can have role history on a system; at most one active collaborator row per (`system_id`, `user_id`) (active => `revoked_at IS NULL`).
- System owners should be guaranteed by application flow but not enforced here beyond enum plus FKs.
- `granted_at` default current timestamp and cannot be null; `revoked_at` is null-for-active.

Dependencies:
- S1 `users`
- S2 `design_system`
- Downstream: authorization middleware and UI collaborator management pages.


## 2. Table Definition

### Table: `collaborator`

| Field | Type | Nullable | Default | Notes |
| :-- | :-- | :-- | :-- | :-- |
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `system_id` | UUID | NOT NULL | — | FK `public.design_system(id)` |
| `user_id` | UUID | NOT NULL | — | FK `public.users(id)` |
| `role` | TEXT | NOT NULL | — | check enum `('owner','editor','reviewer','viewer')` |
| `granted_by` | UUID | NOT NULL | — | FK `public.users(id)` |
| `granted_at` | TIMESTAMPTZ | NOT NULL | `now()` | request assignment timestamp |
| `revoked_at` | TIMESTAMPTZ | NULL | NULL | null for active collaborator |

### Constraints

- `collaborator_pkey` PRIMARY KEY (`id`)
- `collaborator_fk_system` FOREIGN KEY (`system_id`) REFERENCES `public.design_system(id)` ON DELETE CASCADE
- `collaborator_fk_user` FOREIGN KEY (`user_id`) REFERENCES `public.users(id)` ON DELETE CASCADE
- `collaborator_fk_granted_by` FOREIGN KEY (`granted_by`) REFERENCES `public.users(id)` ON DELETE RESTRICT
- `collaborator_role_check` CHECK (`role` IN ('owner','editor','reviewer','viewer'))
- `collaborator_granted_at_check` CHECK (`granted_at IS NOT NULL`)
- `collaborator_active_unique` UNIQUE (`system_id`, `user_id`) WHERE (`revoked_at IS NULL`)

### Indexes

- `collaborator_system_id_idx` ON public.collaborator (`system_id`)
- `collaborator_user_id_idx` ON public.collaborator (`user_id`)
- `collaborator_role_idx` ON public.collaborator (`role`)
- `collaborator_active_idx` ON public.collaborator (`system_id`, `user_id`) WHERE (`revoked_at IS NULL`)


## 3. Implementation Approach

### 3.1 Migration

- File: `agentia/db/migrations/015_create_collaborator.sql`
- `SET search_path TO public;`
- `CREATE TABLE IF NOT EXISTS public.collaborator (...)` with listed columns and constraints.
- Create indexes with `CREATE INDEX IF NOT EXISTS`.
- Ensure explicit `public.<table>` everywhere per developer checklist.
- Idempotent; safe to run repeatedly by CI or local resets.

### 3.2 SQLAlchemy model

- File: `agentia/db/schema/collaborator.py`
- Use `from agentia.db.schema.users import metadata` (shared metadata rooted in users module).
- `collaborator_table = sa.Table('collaborator', metadata, ..., schema='public')`.
- Mirror migration defaults, constraints are enforced at DB-level (no Python-check logic required).

### 3.3 Tests

- File: `agentia/tests/test_s14_collaborator.py`
- Use same fixture pattern as S13:
  - `apply_migrations` module-scope fixture running `agentia.migrate.run()`.
  - `conn` fixture using `psycopg.connect(...)` `autocommit=False`.
  - `rollback_after_test` autouse fixture.
- Helper insert functions:
  - `_insert_user(conn)` -> user row id.
  - `_insert_design_system(conn, owner_id)` -> system id.
  - `_insert_collaborator(...)` with defaults `role='viewer'`, `revoked_at=None`.

- Test cases:
  1. `test_table_exists` (to_regclass result non-null)
  2. `test_column_presence` (information_schema contains all fields)
  3. `test_sqlalchemy_table_object` (import and column set)
  4. `test_insert_defaults` (defaults apply: `id`, `granted_at`, `revoked_at IS NULL`)
  5. `test_role_enum_constraint` (valid roles accepted; invalid value rejects `CheckViolation`)
  6. `test_active_unique_constraint` (two active rows for same system+user fails, but one active + one revoked passes)
  7. `test_foreign_keys` (`system_id` invalid triggers FK, `user_id` invalid triggers FK, `granted_by` invalid triggers FK)
  8. `test_revoked_at_nullable` (can insert non-null revoked_at row)
  9. `test_owner_role_insert` (owner role works, no additional DB-level restriction needed)

- Optionally, also test rollback path and read queries for active collaborators.


## 4. Acceptance Criteria

- AC-1: `public.collaborator` exists after migrations with all listed columns.
- AC-2: `id` UUID PRIMARY KEY with `gen_random_uuid()` default.
- AC-3: FKs to `public.design_system(id)`, `public.users(id)` (user_id, granted_by) are enforced.
- AC-4: role check allows only `owner/editor/reviewer/viewer`.
- AC-5: `granted_at` defaults to `now()` and cannot be null.
- AC-6: `revoked_at` may be null and is used to mark active collaborator.
- AC-7: active row uniqueness enforced by `UNIQUE(system_id, user_id)` WHERE `revoked_at IS NULL`.
- AC-8: index coverage exists for fast lookups by system, user, role, active status.
- AC-9: SQLAlchemy model exists and includes expected columns.
- AC-10: test suite `test_s14_collaborator.py` covers all ACs and passes.
- AC-11: migration is idempotent; `SELECT to_regclass('public.collaborator')` returns table name.


## 5. Developer Checklist (pre-handoff)

- Migration SQL uses explicit `public.<table>` names.
- SQLAlchemy `sa.Table(..., schema='public')` as last argument.
- Model module imports cleanly.
- `python agentia/migrate.py` runs with no error.
- `SELECT to_regclass('public.collaborator')` returns `public.collaborator`.
- `pytest agentia/tests/test_s14_collaborator.py -v` passes.


## 6. Out of Scope for S14

- enforcing owner-only role transitions or preventing downgrade from owner at DB-level.
- cross-system role inheritance or team groups.
- full audit event stream (S15 handles append-only audit_event).
- fine-grained permission checks (service layer concern).