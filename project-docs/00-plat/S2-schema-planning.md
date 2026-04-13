# Schema Planning: S2 — `design_system`

**Date:** 2026-03-23
**Schema index:** Schema 2 of 15
**Status:** Draft

---

## 1. Context

The repo already contains a prior S1 implementation (`users`) and existing artifacts for S2 (`design_system`):
- migration: `agentia/db/migrations/002_create_design_system.sql`
- SQLAlchemy table mapping: `agentia/db/schema/design_system.py`
- existing tests are currently only in `agentia/tests/test_s1_users.py`

S2 must manage design system definitions and tie them to users as owners.

Schema spec:
- id UUID PK
- owner_id UUID FK → users.id
- name TEXT NOT NULL
- description TEXT
- status ENUM('draft','in_progress','in_review','complete') NOT NULL DEFAULT 'draft'
- created_at TIMESTAMPTZ NOT NULL DEFAULT now()
- updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
- no `is_active` (replace previous soft-delete flag with status-based lifecycle)


## 2. Existing migration framework and naming convention

- migration runner: `agentia/migrate.py` (Python script)
- SQL files in: `agentia/db/migrations/`
- file naming: `001_create_users.sql`, `002_create_design_system.sql`, ...
- runner loads files sorted lexicographically and executes every SQL statement split by `;`
- DDL is idempotent via `CREATE TABLE IF NOT EXISTS` and `CREATE INDEX IF NOT EXISTS`
- search_path is set to `public` inside runner

## 3. Model location

- SQLAlchemy Core table definitions under `agentia/db/schema/`
- `users` table model in `agentia/db/schema/users.py` (holds `metadata`)
- `design_system` table model in `agentia/db/schema/design_system.py` (imports `metadata` from users)
- tests currently located in `agentia/tests/` and use direct SQL assertions against DB

## 4. Gap vs requirements

Current `design_system` DDL and module includes:
- `is_active` BOOLEAN (not required by spec)
- no `status` enum
- existing FK, created_at, updated_at, etc are present

Need to align with requested fields/mode:
- enforce status values via `CHECK` or PostgreSQL `CREATE TYPE` + column type
- remove/replace `is_active` semantics
- maintain `owner_id` FK to `public.users(id)`
- maintain `created_at` and `updated_at` defaults

## 5. Implementation plan

### 5.1 Migrations

1. Option A (preferred for greenfield S2 at this stage):
   - Update existing `002_create_design_system.sql` to target final schema.
   - If this repo is already running in environments that have 002 applied, add a new migration `003_alter_design_system_add_status.sql` instead.
2. `002_create_design_system.sql` (or new migration) should ensure:
   - `CREATE TABLE IF NOT EXISTS public.design_system` with the spec columns
   - `status TEXT NOT NULL DEFAULT 'draft'` + `CHECK (status IN ('draft','in_progress','in_review','complete'))`
   - drop `is_active` if present (if altering in a new migration), after migrating data.
   - `owner_id` foreign key to `public.users(id)` (already exists)
   - id PK, name not empty check optional
   - indexes:
     - `owner_id` index
     - optionally `status` index
3. Keep id and timestamp defaults like existing.

### 5.2 SQLAlchemy schema module

`agentia/db/schema/design_system.py` should mirror the DDL (authoritative source is migration SQL):
- columns: id, owner_id, name, description, status, created_at, updated_at
- `status` as `sa.Text()` + `nullable=False`, `server_default=sa.text("'draft'")` (or `sa.text("'draft'::text")`)
- remove `is_active` column from SQLAlchemy table object

### 5.3 Tests

Create new test module: `agentia/tests/test_s2_design_system.py` (or extend `test_s1_users.py`) with:

ACs (test items):
- table exists: `SELECT to_regclass('public.design_system')`
- columns present and typed
- `id` default to gen_random_uuid 
- `owner_id` FK check via `information_schema.table_constraints` + `pg_constraint`
- `status` default 'draft'
- `status` check constraint rejects invalid value
- `name` not-null and optionally non-empty check (if added)
- `created_at`, `updated_at` default now()
- `updated_at` stays non-null when updates are made
- migration idempotency of new migration file(s)
- SQLAlchemy table object has all columns as intended

### 5.4 Data migration (if bridging from old `is_active` to `status`)

If this data exists and there is active usage, add procedure in migration:
- `UPDATE public.design_system SET status = CASE WHEN is_active THEN 'draft' ELSE 'complete' END` (or appropriate mapping)
- drop `is_active` column with `ALTER TABLE ... DROP COLUMN IF EXISTS is_active` after data migration

### 5.5 Dev execution flow

- run `python agentia/migrate.py` to apply migrations
- run tests:
  - `pytest agentia/tests/test_s1_users.py agentia/tests/test_s2_design_system.py`
  - or `pytest -q`

## 6. Required files to change

- `agentia/db/migrations/002_create_design_system.sql` (or new `003_*.sql`)
- `agentia/db/schema/design_system.py`
- `agentia/tests/test_s2_design_system.py` (or append test_s1)
- optional: `project-docs/00-plat/S2-schema-planning.md` (this document)
- optional: README or developer docs on S2 same format as S1

## 7. Acceptance criteria (concrete)

1. table `public.design_system` exists
2. columns: `id`, `owner_id`, `name`, `description`, `status`, `created_at`, `updated_at`
3. `id` UUID PK, `owner_id` UUID FK to `users(id)`, `name` TEXT NOT NULL
4. `status` enforces allowed values and defaults `draft`
5. `created_at`/`updated_at` non-null with default now()
6. `status` transition can be updated to any allowed value; invalid value blocked by constraint
7. migration is idempotent (running twice no error)
8. SQLAlchemy `design_system_table` object contains required columns and no `is_active`

## 8. Non-goals (for S2)

- business logic around progress transitions (draft→in_progress→in_review→complete) — service layer
- soft delete / archiving semantics beyond `status` concept
- audit trail of status changes (S15+)
- permissions and collaborator roles (S14)

## 9. Clarifying questions

1. Should `status` be implemented as a native Postgres enum type (`CREATE TYPE design_system_status`) or as text + check constraint? 
2. Should we preserve and migrate existing `is_active` semantics into `status` (e.g., `TRUE` -> `draft`, `FALSE` -> `complete`) versus dropping the column immediately? 
3. Is `name` expected globally unique, unique-per-owner, or duplicable?  (Current model does not enforce uniqueness.)
4. Do we need automatic timestamp updates for `updated_at` via DB trigger, or is application-layer update sufficient now?
5. Should FK candle consider `ON DELETE CASCADE` or keep `RESTRICT` as in existing migration?
