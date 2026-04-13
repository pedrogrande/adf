# Schema Planning: S1 — `users`

**Date:** 2026-03-23
**Schema index:** Schema 1 of 15
**Status:** Revised — 2026-03-23 (post-review)

---

## 1. Context Summary

`users` is the foundational identity table. It has no inbound FK dependencies — all other schemas that reference identity (S2 `design_system`, S14 `collaborator`, S15 `audit_event`) point into it. It must be created first.

The application is a multi-user **Agentic Design System Companion**: structured response engine with a document generation layer. Users own design systems, collaborate on them with role-based access, and every action they take is recorded in an append-only audit log. The `users` table must cleanly support password-based auth, OAuth, or both simultaneously.

**Design doc stub** (S1-users-schema.md) defines: `id`, `email`, `display_name`, `created_at`, `last_active_at`. This plan extends that stub to cover the full requirements: auth fields, soft delete, and `updated_at`.

---

## 2. Table Definition

### Table: `users`

| Field | Type | Nullable | Default | Notes |
| :-- | :-- | :-- | :-- | :-- |
| `id` | `UUID` | NOT NULL | `gen_random_uuid()` | Primary key |
| `email` | `TEXT` | NOT NULL | — | Unique; stored lowercase (enforced by CHECK) |
| `display_name` | `TEXT` | NOT NULL | — | — |
| `hashed_password` | `TEXT` | NULL | — | Null for OAuth-only users |
| `auth_provider` | `TEXT` | NULL | — | e.g. `'github'`, `'google'`; null for password-only. See governance note below. |
| `auth_provider_id` | `TEXT` | NULL | — | External OAuth subject/ID; null for password-only |
| `is_active` | `BOOLEAN` | NOT NULL | `TRUE` | Soft delete flag |
| `deactivated_at` | `TIMESTAMPTZ` | NULL | — | Set when `is_active` → FALSE; null for active users |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `now()` | Immutable after insert |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `now()` | Updated by application on every write |
| `last_active_at` | `TIMESTAMPTZ` | NULL | — | Updated on login / session activity |

### Constraints

| Constraint | Definition | Rationale |
| :-- | :-- | :-- |
| `users_pkey` | `PRIMARY KEY (id)` | Identity |
| `users_email_key` | `UNIQUE (email)` | Prevents duplicate accounts |
| `users_email_lowercase_check` | `CHECK (email = lower(email))` | Case-insensitive email storage — normalise at insert |
| `users_auth_method_check` | `CHECK (hashed_password IS NOT NULL OR auth_provider IS NOT NULL)` | Every user must have at least one auth method |
| `users_oauth_provider_id_check` | `CHECK (auth_provider IS NULL OR auth_provider_id IS NOT NULL)` | Prevents a row with a named OAuth provider but no subject ID |
| `users_oauth_key` | `UNIQUE (auth_provider, auth_provider_id) WHERE auth_provider IS NOT NULL` | Partial unique index; prevents one OAuth identity mapping to two accounts |

### Indexes

| Index | Definition | Purpose |
| :-- | :-- | :-- |
| *(automatic)* | `users_pkey` on `id` | PK lookup |
| *(automatic)* | `users_email_key` on `email` | Auth lookup by email |
| *(automatic)* | `users_oauth_key` on `(auth_provider, auth_provider_id) WHERE auth_provider IS NOT NULL` | Implicit index from UNIQUE constraint — no separate index needed |
| `users_is_active_idx` | `(id) WHERE is_active = FALSE` | Partial index for deactivated-user admin queries; most users are active so a full boolean index has near-zero selectivity |

---

## 3. Implementation Approach

### 3.1 File Structure

All files created under `./agentia` (i.e., `/Users/peteargent/ai/adf/agentia`):

```
agentia/
  db/
    __init__.py
    connection.py          # SQLAlchemy engine + session factory
    schema/
      __init__.py
      users.py             # SQLAlchemy Core Table definition for `users`
    migrations/
      001_create_users.sql # Raw SQL migration — source of truth for DDL
```

No ORM (declarative base). **SQLAlchemy Core** `Table` objects are used — explicit, schema-first, and consistent with how the project treats templates and responses as data rather than objects.

### `auth_provider` Value Governance

`auth_provider` is an unconstrained `TEXT` column. Inconsistent values (`'GitHub'` vs `'github'`, `'gh'` vs `'github'`) would cause silent auth failures and incorrect branching in downstream schemas (S14, S15). Two options are available:

- **Option A (recommended for MVP):** Enforce normalisation at the application layer — all writes must pass through a single service method that lowercases and validates the value against a known list (`github`, `google`). Document the allowed list in the codebase (e.g., an `AuthProvider` enum or constant). No DB constraint needed until the list is stable.
- **Option B:** Add a `CHECK (auth_provider IN ('github', 'google'))` constraint to `001_create_users.sql`. This is safer but requires a schema migration each time a new provider is added.

**Decision for S1:** Use Option A. The allowed provider list is small and likely to grow; application-layer enforcement is cheaper to extend. The migration must be updated to Option B if this assumption changes before S1 ships.

### 3.2 `updated_at` and `deactivated_at` Consistency

Both fields rely on the application layer to keep them consistent with write operations:

- `updated_at` should be set to `now()` on every `UPDATE`. If bypassed (e.g., direct `psql` writes), it will silently go stale.
- `deactivated_at` should be set to `now()` when `is_active` transitions from `TRUE` → `FALSE`, and set to `NULL` if the user is reactivated.

A `BEFORE UPDATE` PostgreSQL trigger could enforce both automatically and is the conventional approach. For MVP, this is **application-layer only** — the trigger definition is deferred to a later migration once the DB automation layer is established. The risk is low for S1 (all writes go through the application), but this decision should be revisited before S1 is used in a production environment with direct DB access.

**Interim developer note:** Running `001_create_users.sql` directly via `psql -f migrations/001_create_users.sql` is the expected approach until `migrate.py` is implemented.

### 3.3 Connection (renumbered from 3.2)

Connection string: `postgresql+psycopg://ai:ai@localhost:5532/ai`

Uses **psycopg3** (the `psycopg` package, not `psycopg2`). The SQLAlchemy engine is created once at startup and shared via a module-level singleton in `connection.py`.

### 3.4 Migration Strategy (renumbered from 3.3)

- Migrations are raw SQL files in `agentia/db/migrations/`, numbered sequentially (`001_`, `002_`, …).
- Each migration file is idempotent — uses `CREATE TABLE IF NOT EXISTS` and `CREATE INDEX IF NOT EXISTS`.
- Migrations are applied by a `migrate.py` runner (to be specified in a later infra plan) that reads and executes files in order.
- No Alembic for the initial schema phase — raw SQL keeps the DDL transparent and reviewable without abstraction overhead.
- **Interim:** Until `migrate.py` exists, run migrations directly: `psql postgresql://ai:ai@localhost:5532/ai -f agentia/db/migrations/001_create_users.sql`

### 3.5 SQLAlchemy Core Table (renumbered from 3.4)

The `users.py` schema file will define a `Table` object using `sqlalchemy.Table`, `Column`, and type objects. Key mappings:

> **Architectural note:** SQLAlchemy Core does not portably render CHECK constraints or partial indexes. The raw SQL migration file (`001_create_users.sql`) is the **authoritative DDL**. The `Table` object exists for query composition only — it does not express all constraints.

| SQL type | SQLAlchemy type |
| :-- | :-- |
| `UUID` | `sqlalchemy.UUID(as_uuid=True)` |
| `TEXT` | `sqlalchemy.Text` |
| `BOOLEAN` | `sqlalchemy.Boolean` |
| `TIMESTAMPTZ` | `sqlalchemy.DateTime(timezone=True)` |

Server-side defaults (`gen_random_uuid()`, `now()`) are specified via `server_default`.

The CHECK constraints and partial unique index are expressed in the raw SQL migration only (per the architectural note above).

---

## 4. Dependencies

| Dependency | Type | Notes |
| :-- | :-- | :-- |
| None (schema) | — | `users` has no inbound FK prerequisites — it is the base table |
| `sqlalchemy` ≥ 2.0 | Python package | Core API (not ORM) |
| `psycopg[binary]` ≥ 3.1 | Python package | psycopg3 driver; matches connection string scheme `postgresql+psycopg://` |
| PostgreSQL ≥ 13 | Infrastructure | Required for `gen_random_uuid()` built-in (no extension needed) |

---

## 5. Acceptance Criteria

All criteria must be verifiable by a test that connects to `postgresql+psycopg://ai:ai@localhost:5532/ai`.

| # | Criterion | Verification |
| :-- | :-- | :-- |
| AC-1 | Table `users` exists in the `ai` database | `SELECT to_regclass('public.users')` returns non-null |
| AC-2 | All 11 columns exist with correct names and types | `information_schema.columns` query |
| AC-3 | `id` defaults to a valid UUID on insert without specifying a value | Insert row with no `id`; assert `id` is a valid UUID |
| AC-4 | `email` is NOT NULL — insert without email raises `IntegrityError` | Attempt insert with `email=None` |
| AC-5 | `email` is UNIQUE — inserting a duplicate email raises `UniqueViolation` | Insert two rows with identical email |
| AC-6 | Email lowercase check constraint fires — inserting `Email@Example.com` raises `CheckViolation` | Insert with mixed-case email |
| AC-7 | `display_name` is NOT NULL — insert without raises `IntegrityError` | Attempt insert with `display_name=None` |
| AC-8 | Auth method check: inserting a row with `hashed_password=NULL` AND `auth_provider=NULL` raises `CheckViolation` | Attempt such insert |
| AC-9 | `is_active` defaults to `TRUE` | Insert minimal valid row; assert `is_active IS TRUE` |
| AC-10 | `created_at` and `updated_at` default to current timestamp | Insert row; assert both fields are within 5 seconds of `now()` |
| AC-11 | `deactivated_at` and `last_active_at` default to NULL | Insert row; assert both are null |
| AC-12 | OAuth uniqueness: two rows with identical `(auth_provider, auth_provider_id)` raises `UniqueViolation` | Insert two rows with same provider + provider_id |
| AC-13 | OAuth uniqueness is partial: two rows with `auth_provider=NULL` are allowed | Insert two rows both with `auth_provider=NULL` (password-only users) |
| AC-14 | Soft delete: setting `is_active=FALSE` retains the row with correct field state | Update one row to `is_active=FALSE` and set `deactivated_at=now()`; assert row still exists, `is_active IS FALSE`, `deactivated_at IS NOT NULL`, and all other fields are unchanged |
| AC-15 | SQLAlchemy Core `Table` object in `agentia/db/schema/users.py` reflects actual DB columns without error | `users_table.c` has all 11 expected column names |
| AC-16 | Migration SQL file `001_create_users.sql` is idempotent — running it twice does not error | Execute migration twice against live DB |
| AC-17 | `auth_provider_id NOT NULL` guard: inserting a row with `auth_provider='github'` and `auth_provider_id=NULL` raises `CheckViolation` | Attempt such insert |

---

## 6. Out of Scope for This Schema

The following are **not** part of S1 implementation and are deferred to later schemas or services:

- Password hashing logic (application layer concern — the DB stores only the pre-hashed value)
- Session / token management (no `sessions` table in this schema; session tracking is handled by `last_active_at` and `audit_event`)
- Role-based access control (governed by S14 `collaborator`)
- Email verification flow (application layer; no `email_verified` flag in MVP — can be added via migration)
- OAuth token storage (refresh tokens are not stored in the DB; handled by the auth service layer)
