# Test Plan Review — S1-test-plan.md

**Date:** 2026-03-23 | **Reviewer:** Schema Test Plan Reviewer (GitHub Copilot)
**Verdict:** APPROVED (with minor issues logged below)

---

## Scores

| Dimension | Score | Notes |
|---|---|---|
| T1 AC Coverage | 3 | All 17 ACs covered; every prohibition AC has a dedicated negative test |
| T2 Fail-Before-Pass | 2 | Most tests fail without migration; T-16 and T-17 skip (not fail) before implementation — acceptable for integration-level checks |
| T3 Negative Test Coverage | 3 | Every prohibition AC (4, 5, 6, 7, 8, 12, 17) has a specific negative test with the correct error type |
| T4 Catch-all anti-patterns | 3 | All constraint tests use `pytest.raises(psycopg.errors.SpecificError)` — no broad catches |
| T5 Idempotency | 2 | Autouse rollback fixture works correctly; T-17 intentionally bypasses it via an autocommit DDL connection (acceptable but see Issue 2) |
| T6 Conciseness | 2 | Plan is ~150 lines — borderline but content is tables/structured data, not prose |
| **Total** | **15/18** | Min to pass: 12 (≥ 2 on each dimension) |

---

## AC Coverage Matrix

| AC | Tests | Positive | Negative | Status |
|---|---|---|---|---|
| AC-1: Table `users` exists | T-01 | ✓ | — | Covered |
| AC-2: All 11 columns, correct names and types | T-02, T-03 | ✓ | — | Covered |
| AC-3: `id` defaults to UUID on insert | T-04 | ✓ | — | Covered |
| AC-4: `email` NOT NULL | T-05 | — | ✓ | Covered |
| AC-5: `email` UNIQUE | T-06 | — | ✓ | Covered |
| AC-6: Email lowercase CHECK fires | T-07 | — | ✓ | Covered |
| AC-7: `display_name` NOT NULL | T-08 | — | ✓ | Covered |
| AC-8: Auth method CHECK (no auth fields) | T-09 | — | ✓ | Covered |
| AC-9: `is_active` defaults TRUE | T-10 | ✓ | — | Covered |
| AC-10: `created_at`, `updated_at` default to now() | T-11 | ✓ | — | Covered |
| AC-11: `deactivated_at`, `last_active_at` default NULL | T-12 | ✓ | — | Covered |
| AC-12: OAuth partial unique enforced | T-13 | — | ✓ | Covered |
| AC-13: NULL provider allows duplicate rows | T-14 | ✓ | — | Covered |
| AC-14: Soft delete retains row with correct state | T-15 | ✓ | — | Covered (minor gap — see Issue 4) |
| AC-15: SQLAlchemy Table object has all columns | T-16 | ✓ | — | Covered |
| AC-16: Migration is idempotent | T-17 | ✓ | — | Covered (see Issue 2) |
| AC-16 (index): Partial index on `is_active = FALSE` | T-19 | ✓ | — | Covered |
| AC-17: `auth_provider` without `auth_provider_id` raises CHECK | T-18 | — | ✓ | Covered |

---

## Strengths

1. **Complete AC coverage.** Every acceptance criterion from the implementation plan has at least one test, with positive and negative tests used appropriately throughout.
2. **Specific error assertions.** All constraint violation tests use `pytest.raises(psycopg.errors.SpecificViolationType)` — no over-broad exception catches that could mask wrong failures.
3. **Clean isolation model.** The `rollback_after_test` autouse fixture reliably reverts all uncommitted work after every test. The module-scoped connection avoids the overhead of a new connection per test.
4. **T-17 is correctly designed.** Using a separate `autocommit=True` connection for DDL avoids the "cannot run DDL inside a transaction block" pitfall inherent in psycopg3 with `autocommit=False`.
5. **T-19 catches the partial index.** Verifying `pg_indexes.indexdef` with `ILIKE '%where%is_active%false%'` is robust to case variations in Postgres output.
6. **T-04 double-validates UUID.** It checks the regex pattern AND calls `uuid.UUID()` — catches both format and parseability.

---

## Issues

### Issue 1 — [Minor] T-07 and T-09 have incorrect AC cross-references in the plan

In the test case index table (section 2), T-07 is tagged as covering `AC-6, AC-12` and T-09 is tagged as covering `AC-8, AC-13`. Both are wrong:

- **T-07** tests the email lowercase `CHECK` constraint only → should be `AC-6` only. AC-12 (OAuth partial unique) is covered by T-13.
- **T-09** tests the auth method `CHECK` constraint only → should be `AC-8` only. AC-13 (NULL provider allows duplicates) is covered by T-14.

The coverage matrix in section 4 and the test code itself are correct — the error is documentation-only, but it would mislead a reviewer auditing the index table. Fix the two rows in the test case index.

---

### Issue 2 — [Minor] T-17 uses `conn.execute(sql)` on potentially multi-statement SQL

`test_migration_idempotent` opens an autocommit connection and calls `ddl_conn.execute(sql)` where `sql` is the entire contents of `001_create_users.sql`. In psycopg3, `Connection.execute()` invokes `PQexecParams` (or the simple query protocol for no-parameter queries) which may raise `ProgrammingError: cannot execute multiple commands` when `sql` contains more than one SQL statement.

The migration file will almost certainly contain multiple statements — at minimum `CREATE TABLE IF NOT EXISTS users (...)` followed by `CREATE INDEX IF NOT EXISTS users_is_active_idx ...`. Calling `execute()` on the concatenated string is unreliable.

**Recommended fix:** Split statements before executing:

```python
for statement in sql.split(';'):
    stmt = statement.strip()
    if stmt:
        ddl_conn.execute(stmt)
```

Or, if psycopg3's simple query protocol is confirmed to handle multi-statement strings correctly in the version pinned for this project, add a comment documenting that assumption.

---

### Issue 3 — [Minor] `_insert_user` helper is defined but never used

The `_insert_user` helper at the top of the test file is dead code — all tests use raw `conn.execute()` calls directly. Either use the helper consistently (reduces duplication in the many insert-based tests) or remove it to avoid confusion. As-is it is misleading: a reader expects it to appear in test bodies but it does not.

---

### Issue 4 — [Minor] T-15 does not verify all fields are unchanged after soft delete

AC-14 specifies that after a soft delete, "all other fields are unchanged." T-15 queries `is_active`, `deactivated_at`, `email`, and `display_name`. It does not assert that `created_at`, `updated_at`, or `hashed_password` are unchanged. Since no trigger is defined for `updated_at` in S1 (deferred per §3.2 of the implementation plan), `updated_at` will NOT auto-update on this `UPDATE` statement — verifying it remains equal to the insert-time value would confirm the expected behaviour and catch an unexpected trigger being added in future.

**Recommended addition:** Return `created_at` and `updated_at` on the initial INSERT, then assert they are equal (or nearly equal) to the values after the UPDATE.

---

### Issue 5 — [Minor] Plan-vs-implementation discrepancy on savepoints

Section 1 of the test plan ("Exception handling") states: *"The transaction is explicitly rolled back in these tests to allow the connection to remain usable."* This implies savepoints or explicit per-test rollbacks inside constraint tests. The actual implementation delegates entirely to the `rollback_after_test` autouse fixture. This works correctly, but the plan's stated mechanism differs from the implementation. The plan's "Setup / Teardown" table (section 1) also mentions "Savepoint or explicit BEGIN + ROLLBACK wrapping" which the code does not use.

This is not a correctness issue — the fixture-based approach is cleaner — but the plan should be updated to accurately describe what the code does, to avoid confusion for future contributors.

---

## Verdict

**APPROVED** — all 17 ACs are covered, test isolation is sound, and constraint tests are correctly typed. Developer may proceed to implementation. Address Issues 1–5 as follow-up in the same PR or a dedicated cleanup task before S1 ships; none block the test run or implementation work.
