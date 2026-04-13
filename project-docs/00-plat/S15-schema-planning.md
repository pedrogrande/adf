# Schema Planning: S15 — `audit_event`

**Date:** 2026-03-25
**Schema index:** Schema 15 of 15
**Status:** Draft

---

## 1. Context Summary

`audit_event` is the append-only event log for all platform actions. It is separate from application state tables and must be immutable (no UPDATE/DELETE). It is written by infrastructure (middleware/services) to ensure cross-table and cross-user activity traceability.

From spec (`design-docs/agentic-system-design/00-platform-design/schema/S15-audit-event-schema.md`):
- `id`, `event_type`, `actor_id`, `system_id`, `target_entity_type`, `target_entity_id`, `event_data`, `created_at`, `session_id`
- no UPDATE/DELETE allowed (enforced at DB role/trigger level)

Business rules:
- each event is a durable, immutable row
- `actor_id` should reference `users`, but may be null for non-user/system events
- `system_id` should reference `design_system`, but may be null for global events
- key fields should be non-null where semantics require (e.g., event_type, target_entity_type, target_entity_id, event_data)
- chronological ordering is derived from `created_at` and `id` fallback

Dependencies:
- S1 `users` (actor_id FK)
- S2 `design_system` (system_id FK)
- Downstream: event replay, audit reporting, compliance query, alerting, S2/S7/S8-related business flows.

## 2. Table Definition

### Table: `audit_event`

| Field | Type | Nullable | Default | Notes |
| :-- | :-- | :-- | :-- | :-- |
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK (immutable) |
| `event_type` | TEXT | NOT NULL | — | e.g. `response.created`, `document.generated` |
| `actor_id` | UUID | NULL | NULL | FK `public.users(id)`, `ON DELETE SET NULL` |
| `system_id` | UUID | NULL | NULL | FK `public.design_system(id)`, `ON DELETE SET NULL` |
| `target_entity_type` | TEXT | NOT NULL | — | e.g. `response`, `document_instance` |
| `target_entity_id` | UUID | NOT NULL | — | ID of entity targeted by event |
| `event_data` | JSONB | NOT NULL | — | full context payload at event time |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | event creation timestamp |
| `session_id` | UUID | NULL | NULL | optional correlator for multi-event session |

### Constraints

- `audit_event_pkey` PRIMARY KEY (`id`)
- `audit_event_fk_actor` FOREIGN KEY (`actor_id`) REFERENCES `public.users(id)` ON DELETE SET NULL
- `audit_event_fk_system` FOREIGN KEY (`system_id`) REFERENCES `public.design_system(id)` ON DELETE SET NULL
- `audit_event_event_type_not_blank` CHECK (`trim(event_type) <> ''`)
- `audit_event_target_type_not_blank` CHECK (`trim(target_entity_type) <> ''`)
- `audit_event_event_data_not_null` CHECK (`event_data IS NOT NULL`)
- `audit_event_created_at_not_null` CHECK (`created_at IS NOT NULL`)
- immutability enforcement using trigger:
  - function `audit_event_prevent_update_delete()` raises on UPDATE/DELETE
  - trigger `audit_event_no_update_delete` BEFORE UPDATE OR DELETE ON `public.audit_event`

### Indexes

- `audit_event_event_type_idx` ON public.audit_event (`event_type`)
- `audit_event_actor_id_idx` ON public.audit_event (`actor_id`)
- `audit_event_system_id_idx` ON public.audit_event (`system_id`)
- `audit_event_target_idx` ON public.audit_event (`target_entity_type`, `target_entity_id`)
- `audit_event_created_at_idx` ON public.audit_event (`created_at`)

## 3. Implementation Approach

### 3.1 Migration

- File: `agentia/db/migrations/016_create_audit_event.sql`
- `SET search_path TO public;`
- `CREATE TABLE IF NOT EXISTS public.audit_event (...)` with above columns and constraints.
- Create trigger function and trigger to disallow UPDATE or DELETE.
- Create indexes with `CREATE INDEX IF NOT EXISTS` using explicit `public.<table>`.
- Ensure idempotent and safe to run repeatedly.

Additional immutability enforcement options to consider:
- `REVOKE UPDATE, DELETE ON public.audit_event FROM public;`
- grant only `INSERT, SELECT` to application role in migration context if role separation is available.

### 3.2 SQLAlchemy model

- File: `agentia/db/schema/audit_event.py`
- Use shared metadata from one existing schema module, probably `agentia.db.schema.users`.
- Define `audit_event_table = sa.Table('audit_event', metadata, ..., schema='public')` with equivalent columns.
- `event_data` column as `sa.JSON`/`sa.JSONB` (depending on SQLAlchemy version, `sa.JSON` is enough with PostgreSQL dialect) and `server_default` for non-null not needed; model side should allow SQL defaults where appropriate.

### 3.3 Tests

- File: `agentia/tests/test_s15_audit_event.py`
- Use existing fixtures pattern from S13/S14:
  - module-scope `apply_migrations` fixture runs `agentia.migrate.run()`
  - `conn` fixture to open connection with `autocommit=False`
  - `rollback_after_test` fixture
- Helper fixtures:
  - `_insert_user(conn)` (from existing test file pattern)
  - `_insert_design_system(conn, owner_id)`
  - `_insert_audit_event(conn, actor_id=.., system_id=.., target_entity_type='response', target_entity_id=uuid, event_type='response.created', event_data={'key':'value'})`
- Test cases:
  1. `test_table_exists` (`to_regclass` non-null)
  2. `test_column_presence` (expected set matches information_schema)
  3. `test_sqlalchemy_table_object` imports `agentia.db.schema.audit_event.audit_event_table`, verifies columns present
  4. `test_insert_and_defaults` inserted row gets non-null `id` and `created_at`.
  5. `test_event_type_not_blank` check violation on empty or whitespace event_type.
  6. `test_target_entity_type_not_blank` similar.
  7. `test_event_data_not_null` check violation if event_data is NULL.
  8. `test_foreign_keys` actor_id invalid fails (FK), system_id invalid fails (FK). Use `ON DELETE SET NULL` semantics by deleting referenced user/system and assert row remains with null field.
  9. `test_immutable_update_delete` assert UPDATE and DELETE raise `psycopg.errors.RaiseException` or trigger error.
  10. `test_indexes_exist` optionally inspect `pg_indexes` to assert they exist.

## 4. Acceptance Criteria

- AC-1: `public.audit_event` exists with all fields and correct nullability/defaults.
- AC-2: `id` PK is UUID with default `gen_random_uuid()`.
- AC-3: `event_type`, `target_entity_type`, `target_entity_id`, `event_data`, `created_at` cannot be null (via at least one constraint on each as needed).
- AC-4: `actor_id` and `system_id` FKs reference `public.users(id)` and `public.design_system(id)` respectively.
- AC-5: `actor_id` and `system_id` use `ON DELETE SET NULL` to retain audit history when referenced entities are deleted.
- AC-6: Immutable semantics enforced (UPDATE/DELETE not permitted via trigger or permissions).
- AC-7: index coverage includes event_type, actor_id, system_id, target entity reference, created_at.
- AC-8: SQLAlchemy model exists and exposes all expected columns in `audit_event_table`.
- AC-9: Test suite `test_s15_audit_event.py` created and passes with `pytest`.
- AC-10: Migration uses explicit `public.<table>` statements and is idempotent.
- AC-11: `SELECT to_regclass('public.audit_event')` returns table name.

## 5. Developer Checklist (pre-handoff)

- Migration SQL uses explicit `public.<table>` naming
- SQLAlchemy table has `schema='public'` as final argument
- `agentia/db/schema/audit_event.py` imports with no error
- `agentia/migrate.py` runs all migrations without error
- `SELECT to_regclass('public.audit_event')` returns string
- `pytest agentia/tests/test_s15_audit_event.py -v` passes

## 6. Out of Scope for S15

- rich semantic event typing as DB enum (kept as TEXT for extensibility)
- full event stream query API (application layer)
- audit record user-friendly transformations
- snapshot support or event versioned retraction
