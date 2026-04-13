# Schema Planning: S13 — `generated_document`

**Date:** 2026-03-25
**Schema index:** Schema 13 of 15
**Status:** Draft

---

## 1. Context Summary

`generated_document` stores persisted render outputs for audit/version and export scenarios. It is a cached representation of a computed document built from responses (S8) for a given document instance (S7). The authoritative source remains `response` + `template` + `document_instance`. `generated_document` enables quick historical lookups and multi-format export, while the generation engine remains the source-of-truth recomputation path.

From spec (`design-docs/agentic-system-design/00-platform-design/schema/S13-generated-document-schema.md`):
- `id`, `document_id` (FK -> document_instance)
- `format` (enum: markdown/pdf/docx)
- `content`, `content_hash`, `completeness_at_generation`, `generated_at`, `generated_by` (FK -> users)
- `version`, `is_current`

Business rules:
- Only one `is_current = TRUE` row per (`document_id`, `format`) to identify latest cached output.
- Historical versions are kept for auditing and timeline comparisons.
- Content hash prevents tampering and enables quick revalidation with recomputed document payload.
- `completeness_at_generation` is snapshot of document_instance completion percentage at generation time.

Dependencies:
- S1 `users`
- S7 `document_instance`
- Downstream: Read-only by PDF/DOCX export service and presentation layer, no writes.


## 2. Table Definition

### Table: `generated_document`

| Field | Type | Nullable | Default | Notes |
| :-- | :-- | :-- | :-- | :-- |
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `document_id` | UUID | NOT NULL | — | FK `public.document_instance(id)` |
| `format` | TEXT | NOT NULL | — | check enum `('markdown', 'pdf', 'docx')` |
| `content` | TEXT | NOT NULL | — | full generated payload |
| `content_hash` | TEXT | NOT NULL | — | SHA-256 of `content` |
| `completeness_at_generation` | INTEGER | NOT NULL | — | 0..100 |
| `generated_at` | TIMESTAMPTZ | NOT NULL | `now()` | document snapshot timestamp |
| `generated_by` | UUID | NOT NULL | — | FK `public.users(id)` |
| `version` | INTEGER | NOT NULL | 1 | stable incrementing version for the document/format |
| `is_current` | BOOLEAN | NOT NULL | TRUE | only one per `document_id`+`format` |

### Constraints

- `generated_document_pkey` PRIMARY KEY (`id`)
- `generated_document_fk_document` FOREIGN KEY (`document_id`) REFERENCES `public.document_instance(id)`
- `generated_document_fk_generated_by` FOREIGN KEY (`generated_by`) REFERENCES `public.users(id)`
- `generated_document_format_check` CHECK (`format` IN ('markdown', 'pdf', 'docx'))
- `generated_document_completeness_check` CHECK (`completeness_at_generation >= 0 AND completeness_at_generation <= 100`)
- `generated_document_version_check` CHECK (`version >= 1`)
- `generated_document_current_check` CHECK (`is_current IN (TRUE, FALSE)`)
- `generated_document_content_hash_not_blank` CHECK (`content_hash <> ''`)
- `generated_document_document_format_version_unique` UNIQUE (`document_id`, `format`, `version`)
- `generated_document_current_unique` UNIQUE (`document_id`, `format`) WHERE (`is_current`)

### Indexes

- `generated_document_document_id_idx` ON public.generated_document (`document_id`)
- `generated_document_format_idx` ON public.generated_document (`format`)
- `generated_document_generated_at_idx` ON public.generated_document (`generated_at`)
- optional composite index on (`document_id`, `format`, `is_current`) for current-version lookup


## 3. Implementation Approach

### 3.1 Migration

- File: `agentia/db/migrations/014_create_generated_document.sql`
- `SET search_path TO public;`
- `CREATE TABLE IF NOT EXISTS public.generated_document (...)` with all columns and constraints above.
- `CREATE INDEX IF NOT EXISTS ...` for indexes above.
- use explicit `public.<table>` references as per developer checklist.
- idempotent: safe to run multiple times.

### 3.2 SQLAlchemy model

- File: `agentia/db/schema/generated_document.py`
- Pattern as existing modules:
  - `import sqlalchemy as sa`
  - `from agentia.db.schema.users import metadata`
  - `generated_document_table = sa.Table('generated_document', metadata, ..., schema='public')`
- Column defs match migration defaults (server_default text where needed).
- No complex constraint logic in model; DDL is authoritative.

### 3.3 Tests

- File: `agentia/tests/test_s13_generated_document.py`
- Existing test pattern (shared fixtures in each module, rollback after each test, helper inserts for required FKs).

Test cases:
1. `test_generated_document_table_exists`: `to_regclass('public.generated_document')` non-null.
2. `test_all_columns_exist`: checks column set includes all fields.
3. `test_sqlalchemy_table_object`: imports `agentia.db.schema.generated_document.generated_document_table` and validates columns.
4. `test_default_values`: insert minimal row; assert `generated_at` non-null, `is_current` true, `version` 1 if unset.
5. `test_format_enum_constraint`: valid formats accepted; invalid format `word` raises `CheckViolation`.
6. `test_completeness_range_checks`: 0 and 100 accepted; -1 or 101 raises `CheckViolation`.
7. `test_version_check`: version 1 accepted; version 0 rejected with `CheckViolation`.
8. `test_is_current_unique_constraint`: two rows with same (document_id, format) and `is_current` true triggers `UniqueViolation`; toggling one to false before second insert can pass.
9. `test_document_id_foreign_key_violation`: invalid document_id rejects with `ForeignKeyViolation`.
10. `test_generated_by_fk_violation`: invalid generated_by rejects with `ForeignKeyViolation`.
11. `test_document_format_version_unique`: duplicate version for one doc+format triggers `UniqueViolation`.
12. `test_content_hash_required`: content_hash empty string rejected by content check; or if we rely on not null, then only non-null verification.
13. `test_history_can_store_multiple_versions`: allows multiple versions with same document_id+format if version differs.


## 4. Acceptance Criteria

AC-1: `public.generated_document` is created successfully by migration and persisted.
AC-2: schema aligns with spec fields + types; `id` is UUID PK and default `gen_random_uuid()`.
AC-3: `document_id` FK to `public.document_instance(id)` and `generated_by` FK to `public.users(id)` are enforced.
AC-4: `format` check constraint allows `markdown|pdf|docx` only.
AC-5: `completeness_at_generation` check enforces 0..100.
AC-6: `version` check enforces `>=1` and unique per document+format.
AC-7: `is_current` check + partial unique ensures exactly one current version per document+format.
AC-8: row-level `content` and `content_hash` are non-null; `content_hash` cannot be blank.
AC-9: indexes exist for fast lookup by document, format, and generated_at.
AC-10: SQLAlchemy module defined and importable; test validates `generated_document_table.c` includes fields.
AC-11: migration is idempotent, explicit public schema use, and follows checklist.
AC-12: test suite for S13 passes and is added to CI command list.


## 5. Developer Checklist (pre-handoff)

- Migration SQL uses explicit `public.<table>` throughout.
- SQLAlchemy model has `schema='public'` as last argument to `sa.Table()`.
- Model imports without error.
- Migration runs without error on existing DB.
- `SELECT to_regclass('public.generated_document')` returns `public.generated_document`.
- `pytest agentia/tests/test_s13_generated_document.py -v` passes.


## 6. Out of scope for S13

- generation algorithm implementation, rendering pipeline, or template token resolution.
- content dedupe or compression (treat as plain text blob with hash metadata).
- snapshot of room for dynamic in-memory recomputation (kept in service layer, not DB constraints).
- full-text index/ search across generated content (future feature).
