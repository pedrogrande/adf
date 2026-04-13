# Schema Plan Review: S1 — `users`

**Reviewer:** Schema Plan Reviewer Agent
**Date:** 2026-03-23
**Plan reviewed:** `project-docs/00-plat/S1-schema-planning.md`
**Verdict (initial):** NEEDS REVISION (minor)
**Re-review date:** 2026-03-23
**Verdict (final):** APPROVED

---

## Summary

The plan is thorough, well-structured, and demonstrates clear understanding of the application architecture. The field set, auth model, and constraint logic are sound. The acceptance criteria are notably strong — specific, testable, and tied to real database behaviour. The revision requests below are minor but address real gaps that could cause downstream friction.

---

## 1. Completeness

### Strengths

- Correctly extends the design stub (which only defined 5 fields) to the full 11-field production table.
- Auth method flexibility (password-only, OAuth-only, or both) is handled cleanly via nullable columns and a CHECK constraint.
- Soft delete is properly represented with both a flag (`is_active`) and a timestamp (`deactivated_at`), consistent with the audit-first philosophy of the architecture.
- All FK targets from downstream schemas (`S2.owner_id`, `S14.user_id`, `S14.granted_by`, `S15.actor_id`) will resolve against this table without issue — the plan's UUID PK with `gen_random_uuid()` default is correct for all of them.

### Gaps

**G1 — `updated_at` has no enforcement mechanism defined.**
The plan states `updated_at` is "updated by application on every write," but this relies entirely on the application layer. A PostgreSQL trigger (`BEFORE UPDATE ... SET updated_at = now()`) is the conventional way to enforce this at the database level and is consistent with the plan's preference for database-enforced constraints. Without it, a direct SQL `UPDATE` bypassing the application will silently leave `updated_at` stale — which matters for audit reliability, given S15 `audit_event` is the other reliability layer. The plan should either:
- add a trigger definition to `001_create_users.sql`, or
- explicitly acknowledge the application-layer-only approach and note the trade-off.

**G2 — No `email` length boundary.**
Using `TEXT` with no length limit is fine for PostgreSQL, but the plan should note whether there is an intended practical ceiling (e.g., 254 characters per RFC 5321). This is not a blocking issue at the schema level, but may matter for UI validation alignment and is worth a one-line note in the plan.

**G3 — `auth_provider` has no defined value vocabulary.**
The field notes say `'github'`, `'google'` as examples. No constraint or documented enum is defined. For a field that downstream code (`S14`, `S15`, auth middleware) will branch on, an unconstrained `TEXT` field risks inconsistent values (`'GitHub'` vs `'github'`, `'gh'` vs `'github'`). The plan should either:
- add a `CHECK (auth_provider IN ('github', 'google', ...))` constraint to the migration, or
- document that value normalisation is enforced at the application layer (and which layer specifically).

---

## 2. Correctness

### Strengths

- PostgreSQL `UUID` with `gen_random_uuid()` as `server_default` is correct for PostgreSQL ≥ 13 (no `pgcrypto` extension required). The dependency note is accurate.
- `TIMESTAMPTZ` throughout is correct — timezone-aware timestamps avoid subtle bugs when the server locale changes.
- The partial unique index `UNIQUE (auth_provider, auth_provider_id) WHERE auth_provider IS NOT NULL` is correctly specified. It will prevent duplicate OAuth identity mappings while allowing multiple `NULL` provider rows (password-only users). This is a well-known PostgreSQL partial index pattern and the plan applies it correctly.
- The `CHECK (email = lower(email))` constraint correctly enforces case-normalisation at the storage layer rather than relying on application code.
- SQLAlchemy type mappings in Section 3.4 are correct for SQLAlchemy ≥ 2.0 with psycopg3.
- psycopg3 (`psycopg[binary]`) is correctly matched to the `postgresql+psycopg://` scheme.

### Issues

**I1 — `users_oauth_key` is listed in both Constraints and Indexes tables with the same definition.**
In PostgreSQL, a `UNIQUE` constraint automatically creates an index. The plan lists `users_oauth_key` as a constraint (Section 2, Constraints table) AND `users_oauth_idx` as a separate index (Indexes table) with the same definition. These are duplicates — creating both will cause a `duplicate object` error on the second statement. The implementation should use **one** — either the `UNIQUE` constraint (which implicitly creates the index) or a standalone `CREATE UNIQUE INDEX`. The constraint form is preferred as it is more declarative and enforced by PostgreSQL's constraint machinery.

**Resolution required:** Remove `users_oauth_idx` from the Indexes table (or from the migration SQL). Retain `users_oauth_key` as the UNIQUE constraint, which already covers the index.

**I2 — `is_active` index selectivity is questionable.**
A `(is_active)` index on a boolean column with predominantly `TRUE` values (most users are active) will have very low selectivity. PostgreSQL will likely prefer a sequential scan for most queries anyway. A **partial index** `WHERE is_active = FALSE` would be far more useful — it would be small, specific to deactivated user lookups, and only relevant for admin queries. The current definition is not harmful but is probably never used by the query planner for the common case. The plan should revise to a partial index or note the rationale for the full boolean index.

---

## 3. Acceptance Criteria

### Strengths

The acceptance criteria are genuinely strong. They are:
- **Specific**: each AC names the exact constraint or behaviour being tested.
- **Testable**: each provides a concrete verification method (SQL query or Python assertion against the live DB).
- **Comprehensive**: all 11 columns are covered, both positive (default values) and negative (constraint violations) paths are tested, and the idempotency of the migration is included as AC-16.

AC-12 and AC-13 together correctly test both sides of the partial unique index — a pair that is easy to omit.

### Gaps

**AC-G1 — No criterion covers `updated_at` being updated on row modification.**
If `updated_at` staleness is a risk (see G1 above), there should be an AC that inserts a row, updates it, and asserts `updated_at` is newer than `created_at`. Currently the ACs only assert that `updated_at` defaults to `now()` on insert (AC-10).

**AC-G2 — AC-14 (soft delete) is underspecified.**
"assert history queries can still join on it" is vague — it does not define what the join is or what "history queries" means at this schema level (`response_history` and `audit_event` don't exist yet in S1). The verifiable part of AC-14 should be scoped to: "row still exists, `is_active = FALSE`, and `deactivated_at IS NOT NULL`." The join concern is legitimate but belongs in a later integration test when S9/S15 are implemented.

**AC-G3 — No criterion covers the `auth_provider` value vocabulary** (if a CHECK constraint is added per G3).

---

## 4. Risks and Downstream Gaps

**R1 — `deactivated_at` is not auto-set by the schema.**
The plan defines `deactivated_at` as "set when `is_active → FALSE`" but there is no trigger, generated column, or constraint that enforces this linkage. It is entirely application-layer. A `BEFORE UPDATE` trigger that sets `deactivated_at = now() WHERE NEW.is_active = FALSE AND OLD.is_active = TRUE` would prevent the case where application code forgets to set `deactivated_at`. This is closely related to G1 and the same trigger block could handle both.

**R2 — No `NOT NULL` check on `auth_provider_id` when `auth_provider` IS NOT NULL.**
The partial unique index prevents duplicate `(auth_provider, auth_provider_id)` pairs, but there is no `CHECK` constraint preventing a row with `auth_provider = 'github'` and `auth_provider_id = NULL`. Such a row passes the auth method check, passes the uniqueness constraint (partial index only fires when `auth_provider IS NOT NULL`, and `(auth_provider, NULL)` pairs are not considered equal in PostgreSQL UNIQUE), and would be an invalid OAuth record. A CHECK constraint `CHECK (auth_provider IS NULL OR auth_provider_id IS NOT NULL)` should be added.

**R3 — Migration runner is deferred but no stub or placeholder exists.**
Section 3.3 references a `migrate.py` runner "to be specified in a later infra plan." Since `001_create_users.sql` is the first migration and the acceptance criteria require running it against a live DB, the test plan implicitly depends on this runner existing. The plan should note what the developer is expected to use in the interim (e.g., `psql -f 001_create_users.sql` directly) to avoid ambiguity during S1 implementation.

**R4 — SQLAlchemy `Table` does not express CHECK constraints or partial indexes.**
The plan correctly notes this limitation in Section 3.4. No action required — the SQL migration is the authoritative DDL. This is noted here only to confirm the reviewer observed and agrees with the decision. It should be added as an explicit architectural note in the plan itself (currently it is only briefly mentioned).

---

## 5. Revision Requests

The following items are required before the plan is approved:

| # | Priority | Item |
| :-- | :-- | :-- |
| **R-1** | **Required** | Fix the duplicate index/constraint for OAuth uniqueness (I1): remove `users_oauth_idx` from the Indexes table; the UNIQUE constraint `users_oauth_key` already creates an index. |
| **R-2** | **Required** | Add `CHECK (auth_provider IS NULL OR auth_provider_id IS NOT NULL)` constraint (R2): prevents orphaned OAuth provider records with no subject ID. Add corresponding AC. |
| **R-3** | **Recommended** | Decide and document `auth_provider` value governance (G3): either add a CHECK constraint for allowed provider values, or explicitly state that normalisation is the application layer's responsibility. |
| **R-4** | **Recommended** | Add `updated_at` and `deactivated_at` trigger to migration (G1 / R1): a single `BEFORE UPDATE` trigger handles both. Or explicitly document the application-layer-only trade-off and accept the risk. |
| **R-5** | **Recommended** | Revise `users_is_active_idx` to a partial index `WHERE is_active = FALSE` (I2): the current boolean index is unlikely to be used by the query planner. |
| **R-6** | **Recommended** | Tighten AC-14 (AC-G2): remove the vague "history queries" join assertion; replace with explicit `is_active = FALSE AND deactivated_at IS NOT NULL` assertions. |
| **R-7** | **Minor** | Add an AC for `updated_at` being refreshed on update (AC-G1), conditional on whether a trigger is added. |
| **R-8** | **Minor** | Add an interim note on how to run migrations before `migrate.py` exists (R3): e.g., `psql -f migrations/001_create_users.sql`. |

---

## 6. Overall Verdict

**NEEDS REVISION (minor)**

The plan is architecturally sound and the acceptance criteria are well above average in quality. Two items must be resolved before implementation begins: the duplicate OAuth index definition (R-1) and the missing `auth_provider_id NOT NULL` guard (R-2). The remaining items are recommendations that will improve robustness but do not block implementation.

Once R-1 and R-2 are addressed, the plan can be re-submitted for approval.

---

## Re-Review: 2026-03-23

### Revision Verification

All required revisions have been applied correctly.

| # | Status | Notes |
| :-- | :-- | :-- |
| **R-1** | ✅ Resolved | The duplicate `users_oauth_idx` entry has been removed from the Indexes table. `users_oauth_key` is now documented as `*(automatic)*` with an explicit note that the UNIQUE constraint already creates the index — no separate index definition is present. |
| **R-2** | ✅ Resolved | `CHECK (auth_provider IS NULL OR auth_provider_id IS NOT NULL)` has been added to the Constraints table as `users_oauth_provider_id_check`. AC-17 has been added to verify the constraint fires correctly. |

### Recommended Revision Status

| # | Status | Notes |
| :-- | :-- | :-- |
| **R-3** | ✅ Addressed | Section 3.1 now contains a full `auth_provider` value governance note. Option A (application-layer normalisation) is explicitly chosen, with Option B (DB CHECK constraint) documented as an alternative. The decision and its conditions are clear. |
| **R-4** | ✅ Addressed | Section 3.2 explicitly documents the application-layer-only approach for `updated_at` and `deactivated_at`, names the trade-off (stale `updated_at` on direct DB writes), and defers the trigger with a clear rationale and a "revisit before production" note. |
| **R-5** | ✅ Addressed | `users_is_active_idx` is now defined as `(id) WHERE is_active = FALSE` — a partial index scoped to deactivated users. The rationale (low selectivity on a mostly-`TRUE` boolean column) is documented inline. |
| **R-6** | ✅ Addressed | AC-14 is now scoped to: row still exists, `is_active IS FALSE`, `deactivated_at IS NOT NULL`, and all other fields are unchanged. The vague "history queries" join language has been removed. |
| **R-7** | ⚠️ Deferred (accepted) | No AC for `updated_at` being refreshed on update. This was always conditional on a trigger being added; since the trigger is explicitly deferred to a later migration, the omission is consistent and acceptable. The plan documents the risk. This AC should be added when the trigger migration is written. |
| **R-8** | ✅ Addressed | Section 3.4 now includes the interim `psql` command for running migrations before `migrate.py` exists. |

### Final Assessment

Both required revisions (R-1 and R-2) are correctly implemented. All five recommended revisions have been addressed; R-7 is a deliberate and documented deferral consistent with the plan's explicitly stated trigger deferral decision.

The plan is ready for implementation.

## Final Verdict: APPROVED
