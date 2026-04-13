# Test Plan: S1 — `users`

**Date:** 2026-03-23
**Schema:** Schema 1 of 15 — `users`
**Test file:** `agentia/tests/test_s1_users.py`
**Status:** Draft

---

## 1. Test Strategy

### Scope

These tests verify the database schema for the `users` table — structure, constraints, defaults, and indexes. They do **not** test application-layer logic (password hashing, session management, OAuth token handling).

### Approach

- **Live database only.** Tests connect directly to `postgresql+psycopg://ai:ai@localhost:5532/ai` using psycopg3. No mocking of the DB layer — schema constraints must be exercised at the Postgres level.
- **Assume table exists.** Tests do NOT create or drop the `users` table. The migration (`001_create_users.sql`) must be applied before the test suite is run.
- **Transaction-scoped cleanup.** Each test runs inside an explicit transaction that is rolled back after the test completes, leaving the database in its pre-test state. This means tests are fully isolated and safe to run in any order against a live DB.
- **Exception handling.** Constraint violation tests assert that `psycopg.errors` exceptions (e.g., `UniqueViolation`, `CheckViolation`, `NotNullViolation`) are raised. The transaction is explicitly rolled back in these tests to allow the connection to remain usable.
- **Independent tests.** No test depends on the side effects of another. Each test inserts its own data within its transaction scope.

### Setup / Teardown

| Level | Mechanism |
|:------|:----------|
| Module | Single psycopg3 `Connection` opened once; closed at module teardown via `pytest` session-scoped fixture |
| Each test | Savepoint or explicit `BEGIN` + `ROLLBACK` wrapping — inserts are never committed |
| Constraint violation tests | Explicit `ROLLBACK TO SAVEPOINT` after expected error, so connection stays clean |

### Prerequisites

1. `001_create_users.sql` migration has been applied to `postgresql://ai:ai@localhost:5532/ai`.
2. `psycopg[binary] >= 3.1` is installed in the test environment.
3. `pytest` is available.

---

## 2. Test Case Index

Each test case maps to one or more Acceptance Criteria from `S1-schema-planning.md`.

| Test ID | Test name | AC(s) | Type | Description |
|:--------|:----------|:------|:-----|:------------|
| T-01 | `test_users_table_exists` | AC-1 | Structure | `SELECT to_regclass('public.users')` returns non-null |
| T-02 | `test_all_columns_exist` | AC-2 | Structure | All 11 columns present with correct names in `information_schema.columns` |
| T-03 | `test_column_types` | AC-2 | Structure | `id` is `uuid`; `email`, `display_name`, `hashed_password`, `auth_provider`, `auth_provider_id` are `text`; `is_active` is `boolean`; `created_at`, `updated_at`, `deactivated_at`, `last_active_at` are `timestamp with time zone` |
| T-04 | `test_id_defaults_to_uuid` | AC-3 | Defaults | Insert without `id`; assert `id` is a valid UUID string (matches regex pattern) |
| T-05 | `test_email_not_null` | AC-4 | Constraint | Insert with `email=NULL` raises `NotNullViolation` |
| T-06 | `test_email_unique` | AC-5 | Constraint | Insert two rows with identical email raises `UniqueViolation` |
| T-07 | `test_email_lowercase_check` | AC-6, AC-12 | Constraint | Insert with `email='Mixed@Case.com'` raises `CheckViolation` |
| T-08 | `test_display_name_not_null` | AC-7 | Constraint | Insert with `display_name=NULL` raises `NotNullViolation` |
| T-09 | `test_auth_method_required` | AC-8, AC-13 | Constraint | Insert with `hashed_password=NULL` AND `auth_provider=NULL` raises `CheckViolation` |
| T-10 | `test_is_active_defaults_true` | AC-9 | Defaults | Insert minimal valid row; assert `is_active IS TRUE` |
| T-11 | `test_timestamp_defaults` | AC-10 | Defaults | Insert row; assert `created_at` and `updated_at` are within 5 seconds of `now()` |
| T-12 | `test_nullable_timestamp_defaults` | AC-11 | Defaults | Insert row; assert `deactivated_at` IS NULL and `last_active_at` IS NULL |
| T-13 | `test_oauth_uniqueness_enforced` | AC-12 | Constraint | Two rows with same `(auth_provider, auth_provider_id)` raises `UniqueViolation` |
| T-14 | `test_null_provider_uniqueness_allowed` | AC-13 | Constraint | Two password-only rows (both `auth_provider=NULL`) are inserted successfully |
| T-15 | `test_soft_delete` | AC-14 | Behaviour | Update `is_active=FALSE`, `deactivated_at=now()`; assert row persists with correct state |
| T-16 | `test_sqlalchemy_table_object` | AC-15 | Integration | `agentia.db.schema.users.users_table.c` has all 11 expected column names |
| T-17 | `test_migration_idempotent` | AC-16 | Migration | Run `001_create_users.sql` a second time; no error raised |
| T-18 | `test_auth_provider_requires_provider_id` | AC-17 | Constraint | Insert with `auth_provider='github'` and `auth_provider_id=NULL` raises `CheckViolation` |
| T-19 | `test_partial_index_inactive_exists` | AC-16 (index) | Structure | `pg_indexes` contains an index on `users` with `WHERE is_active = false` |

---

## 3. Test Data Patterns

### Minimal valid password-only user
```python
{
    "email": "test@example.com",
    "display_name": "Test User",
    "hashed_password": "$2b$12$fakehash",
}
```

### Minimal valid OAuth-only user
```python
{
    "email": "oauth@example.com",
    "display_name": "OAuth User",
    "auth_provider": "github",
    "auth_provider_id": "gh_12345",
}
```

### Minimal valid dual-auth user
```python
{
    "email": "both@example.com",
    "display_name": "Dual Auth User",
    "hashed_password": "$2b$12$fakehash",
    "auth_provider": "google",
    "auth_provider_id": "g_67890",
}
```

---

## 4. Coverage Matrix

| Acceptance Criterion | Test(s) | Status |
|:--------------------|:--------|:-------|
| AC-1: Table `users` exists | T-01 | Covered |
| AC-2: All 11 columns, correct names and types | T-02, T-03 | Covered |
| AC-3: `id` defaults to UUID on insert | T-04 | Covered |
| AC-4: `email` NOT NULL | T-05 | Covered |
| AC-5: `email` UNIQUE | T-06 | Covered |
| AC-6: Email lowercase CHECK fires | T-07 | Covered |
| AC-7: `display_name` NOT NULL | T-08 | Covered |
| AC-8: Auth method CHECK (neither auth field set) | T-09 | Covered |
| AC-9: `is_active` defaults TRUE | T-10 | Covered |
| AC-10: `created_at`, `updated_at` default to now() | T-11 | Covered |
| AC-11: `deactivated_at`, `last_active_at` default NULL | T-12 | Covered |
| AC-12: OAuth partial unique enforced | T-13 | Covered |
| AC-13: NULL provider allows duplicates | T-14 | Covered |
| AC-14: Soft delete works correctly | T-15 | Covered |
| AC-15: SQLAlchemy Table object has all columns | T-16 | Covered |
| AC-16: Migration is idempotent | T-17 | Covered |
| AC-16 (index): Partial index on `is_active = FALSE` exists | T-19 | Covered |
| AC-17: `auth_provider` without `auth_provider_id` raises CHECK | T-18 | Covered |

---

## 5. Out of Scope

- Application-layer password hashing
- Session / token validation
- Role-based access control (S14)
- Email verification flows
- `updated_at` trigger behaviour (deferred per plan §3.2; no DB trigger defined in S1)
- Performance / load testing
