"""
Tests for S1: `users` table schema.

Prerequisites:
  - Migration 001_create_users.sql has been applied to the database.
  - DB: postgresql+psycopg://ai:ai@localhost:5532/ai

Run with:
  pytest agentia/tests/test_s1_users.py -v
"""

import re
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path

import psycopg
import psycopg.errors
import pytest

# ---------------------------------------------------------------------------
# Connection config
# ---------------------------------------------------------------------------

DB_DSN = "postgresql://ai:ai@localhost:5532/ai"

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def conn():
    """Module-scoped psycopg3 connection.  autocommit=False so we can control
    transactions manually in each test."""
    with psycopg.connect(DB_DSN, autocommit=False) as connection:
        yield connection


@pytest.fixture(autouse=True)
def rollback_after_test(conn):
    """Roll back any uncommitted work after every test so each test starts
    with a clean state.  Tests that deliberately commit (e.g. idempotency)
    are responsible for their own cleanup."""
    yield
    conn.rollback()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _insert_user(
    conn,
    *,
    email,
    display_name,
    hashed_password=None,
    auth_provider=None,
    auth_provider_id=None,
):
    """Insert a minimal user row and return the resulting record as a dict."""
    row = conn.execute(
        """
        INSERT INTO users (email, display_name, hashed_password,
                           auth_provider, auth_provider_id)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING *
        """,
        (email, display_name, hashed_password, auth_provider, auth_provider_id),
    ).fetchone()
    return dict(zip([d[0] for d in conn.description], row)) if row else None


def _now_utc():
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# T-01: AC-1 — Table exists
# ---------------------------------------------------------------------------


def test_users_table_exists(conn):
    """AC-1: `users` table exists in the public schema."""
    result = conn.execute("SELECT to_regclass('public.users')").fetchone()
    assert result is not None
    assert result[0] is not None, "Table 'public.users' does not exist"


# ---------------------------------------------------------------------------
# T-02: AC-2 — All expected columns are present
# ---------------------------------------------------------------------------

EXPECTED_COLUMNS = {
    "id",
    "email",
    "display_name",
    "hashed_password",
    "auth_provider",
    "auth_provider_id",
    "is_active",
    "deactivated_at",
    "created_at",
    "updated_at",
    "last_active_at",
}


def test_all_columns_exist(conn):
    """AC-2: All 11 columns exist in information_schema.columns."""
    rows = conn.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name   = 'users'
        """,
    ).fetchall()
    actual = {row[0] for row in rows}
    missing = EXPECTED_COLUMNS - actual
    assert not missing, f"Missing columns: {missing}"


# ---------------------------------------------------------------------------
# T-03: AC-2 — Column types are correct
# ---------------------------------------------------------------------------

EXPECTED_TYPES = {
    "id": "uuid",
    "email": "text",
    "display_name": "text",
    "hashed_password": "text",
    "auth_provider": "text",
    "auth_provider_id": "text",
    "is_active": "boolean",
    "deactivated_at": "timestamp with time zone",
    "created_at": "timestamp with time zone",
    "updated_at": "timestamp with time zone",
    "last_active_at": "timestamp with time zone",
}


def test_column_types(conn):
    """AC-2: Each column has the expected PostgreSQL data type."""
    rows = conn.execute(
        """
        SELECT column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name   = 'users'
        """,
    ).fetchall()
    actual = {row[0]: row[1] for row in rows}
    mismatches = {}
    for col, expected_type in EXPECTED_TYPES.items():
        got = actual.get(col)
        if got != expected_type:
            mismatches[col] = {"expected": expected_type, "got": got}
    assert not mismatches, f"Column type mismatches: {mismatches}"


# ---------------------------------------------------------------------------
# T-04: AC-3 — `id` defaults to a valid UUID
# ---------------------------------------------------------------------------


def test_id_defaults_to_uuid(conn):
    """AC-3: Inserting a row without specifying `id` produces a valid UUID."""
    row = conn.execute(
        """
        INSERT INTO users (email, display_name, hashed_password)
        VALUES ('uuid-test@example.com', 'UUID Test', '$2b$12$fakehash')
        RETURNING id
        """,
    ).fetchone()
    assert row is not None
    id_value = str(row[0])
    uuid_pattern = re.compile(
        r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
        re.IGNORECASE,
    )
    assert uuid_pattern.match(id_value), f"id '{id_value}' is not a valid UUID"
    # Also verify it round-trips as uuid.UUID without error
    uuid.UUID(id_value)


# ---------------------------------------------------------------------------
# T-05: AC-4 — `email` is NOT NULL
# ---------------------------------------------------------------------------


def test_email_not_null(conn):
    """AC-4: Inserting a row with email=NULL raises NotNullViolation."""
    with pytest.raises(psycopg.errors.NotNullViolation):
        conn.execute(
            """
            INSERT INTO users (email, display_name, hashed_password)
            VALUES (NULL, 'No Email', '$2b$12$fakehash')
            """,
        )


# ---------------------------------------------------------------------------
# T-06: AC-5 — `email` is UNIQUE
# ---------------------------------------------------------------------------


def test_email_unique(conn):
    """AC-5: Inserting two rows with the same email raises UniqueViolation."""
    conn.execute(
        """
        INSERT INTO users (email, display_name, hashed_password)
        VALUES ('dup@example.com', 'First', '$2b$12$fakehash')
        """,
    )
    with pytest.raises(psycopg.errors.UniqueViolation):
        conn.execute(
            """
            INSERT INTO users (email, display_name, hashed_password)
            VALUES ('dup@example.com', 'Second', '$2b$12$fakehash')
            """,
        )


# ---------------------------------------------------------------------------
# T-07: AC-6, AC-12 — Email lowercase CHECK constraint
# ---------------------------------------------------------------------------


def test_email_lowercase_check(conn):
    """AC-6 / AC-12: Inserting a mixed-case email raises CheckViolation."""
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO users (email, display_name, hashed_password)
            VALUES ('Mixed@Example.COM', 'Case Test', '$2b$12$fakehash')
            """,
        )


# ---------------------------------------------------------------------------
# T-08: AC-7 — `display_name` is NOT NULL
# ---------------------------------------------------------------------------


def test_display_name_not_null(conn):
    """AC-7: Inserting a row with display_name=NULL raises NotNullViolation."""
    with pytest.raises(psycopg.errors.NotNullViolation):
        conn.execute(
            """
            INSERT INTO users (email, display_name, hashed_password)
            VALUES ('noname@example.com', NULL, '$2b$12$fakehash')
            """,
        )


# ---------------------------------------------------------------------------
# T-09: AC-8, AC-13 — Auth method CHECK constraint
# ---------------------------------------------------------------------------


def test_auth_method_required(conn):
    """AC-8 / AC-13: A row with both hashed_password=NULL and
    auth_provider=NULL must raise CheckViolation."""
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO users (email, display_name,
                               hashed_password, auth_provider)
            VALUES ('noauth@example.com', 'No Auth', NULL, NULL)
            """,
        )


# ---------------------------------------------------------------------------
# T-10: AC-9 — `is_active` defaults to TRUE
# ---------------------------------------------------------------------------


def test_is_active_defaults_true(conn):
    """AC-9: A newly inserted row has is_active = TRUE by default."""
    row = conn.execute(
        """
        INSERT INTO users (email, display_name, hashed_password)
        VALUES ('active-default@example.com', 'Active Default', '$2b$12$fakehash')
        RETURNING is_active
        """,
    ).fetchone()
    assert row is not None
    assert row[0] is True, f"Expected is_active=True, got {row[0]}"


# ---------------------------------------------------------------------------
# T-11: AC-10 — `created_at` and `updated_at` default to current timestamp
# ---------------------------------------------------------------------------


def test_timestamp_defaults(conn):
    """AC-10: created_at and updated_at are set to approximately now() on insert."""
    before = _now_utc()
    row = conn.execute(
        """
        INSERT INTO users (email, display_name, hashed_password)
        VALUES ('ts-default@example.com', 'TS Default', '$2b$12$fakehash')
        RETURNING created_at, updated_at
        """,
    ).fetchone()
    after = _now_utc()
    assert row is not None
    created_at, updated_at = row[0], row[1]
    window = timedelta(seconds=5)
    assert (
        before - window <= created_at <= after + window
    ), f"created_at {created_at} is not within 5s of now"
    assert (
        before - window <= updated_at <= after + window
    ), f"updated_at {updated_at} is not within 5s of now"


# ---------------------------------------------------------------------------
# T-12: AC-11 — `deactivated_at` and `last_active_at` default to NULL
# ---------------------------------------------------------------------------


def test_nullable_timestamp_defaults(conn):
    """AC-11: deactivated_at and last_active_at are NULL on a fresh insert."""
    row = conn.execute(
        """
        INSERT INTO users (email, display_name, hashed_password)
        VALUES ('nullable-ts@example.com', 'Nullable TS', '$2b$12$fakehash')
        RETURNING deactivated_at, last_active_at
        """,
    ).fetchone()
    assert row is not None
    assert row[0] is None, f"deactivated_at expected NULL, got {row[0]}"
    assert row[1] is None, f"last_active_at expected NULL, got {row[1]}"


# ---------------------------------------------------------------------------
# T-13: AC-12 — OAuth partial unique index is enforced
# ---------------------------------------------------------------------------


def test_oauth_uniqueness_enforced(conn):
    """AC-12: Two rows with the same (auth_provider, auth_provider_id)
    raises UniqueViolation."""
    conn.execute(
        """
        INSERT INTO users (email, display_name, auth_provider, auth_provider_id)
        VALUES ('oauth1@example.com', 'OAuth One', 'github', 'gh_111')
        """,
    )
    with pytest.raises(psycopg.errors.UniqueViolation):
        conn.execute(
            """
            INSERT INTO users (email, display_name,
                               auth_provider, auth_provider_id)
            VALUES ('oauth2@example.com', 'OAuth Two', 'github', 'gh_111')
            """,
        )


# ---------------------------------------------------------------------------
# T-14: AC-13 — NULL auth_provider allows multiple rows (partial index)
# ---------------------------------------------------------------------------


def test_null_provider_uniqueness_allowed(conn):
    """AC-13: Two password-only users (auth_provider=NULL) can coexist."""
    conn.execute(
        """
        INSERT INTO users (email, display_name, hashed_password)
        VALUES ('pw1@example.com', 'PW User One', '$2b$12$fakehash1')
        """,
    )
    # Should not raise
    conn.execute(
        """
        INSERT INTO users (email, display_name, hashed_password)
        VALUES ('pw2@example.com', 'PW User Two', '$2b$12$fakehash2')
        """,
    )


# ---------------------------------------------------------------------------
# T-15: AC-14 — Soft delete behaviour
# ---------------------------------------------------------------------------


def test_soft_delete(conn):
    """AC-14: Setting is_active=FALSE and deactivated_at=now() retains the row
    with the expected field state."""
    # Insert a user
    row = conn.execute(
        """
        INSERT INTO users (email, display_name, hashed_password)
        VALUES ('softdelete@example.com', 'Soft Delete', '$2b$12$fakehash')
        RETURNING id
        """,
    ).fetchone()
    user_id = row[0]

    # Soft-delete
    before_deactivate = _now_utc()
    conn.execute(
        """
        UPDATE users
        SET is_active = FALSE, deactivated_at = now()
        WHERE id = %s
        """,
        (user_id,),
    )
    after_deactivate = _now_utc()

    # Verify
    result = conn.execute(
        """
        SELECT is_active, deactivated_at, email, display_name
        FROM users WHERE id = %s
        """,
        (user_id,),
    ).fetchone()

    assert result is not None, "Row should still exist after soft delete"
    is_active, deactivated_at, email, display_name = result
    assert is_active is False, f"Expected is_active=False, got {is_active}"
    assert deactivated_at is not None, "deactivated_at should be set"
    window = timedelta(seconds=5)
    assert before_deactivate - window <= deactivated_at <= after_deactivate + window
    assert email == "softdelete@example.com"
    assert display_name == "Soft Delete"


# ---------------------------------------------------------------------------
# T-16: AC-15 — SQLAlchemy Core Table object has all expected columns
# ---------------------------------------------------------------------------


def test_sqlalchemy_table_object():
    """AC-15: agentia.db.schema.users.users_table has all 11 expected columns."""
    try:
        from agentia.db.schema.users import users_table  # type: ignore[import]
    except ImportError:
        pytest.skip(
            "agentia.db.schema.users not yet implemented — "
            "this test will pass once the schema module is created"
        )

    actual_columns = set(users_table.c.keys())
    missing = EXPECTED_COLUMNS - actual_columns
    assert not missing, f"SQLAlchemy Table object is missing columns: {missing}"


# ---------------------------------------------------------------------------
# T-17: AC-16 — Migration SQL file is idempotent
# ---------------------------------------------------------------------------


def test_migration_idempotent(conn):
    """AC-16: Running 001_create_users.sql a second time does not raise an error.

    The migration must use CREATE TABLE IF NOT EXISTS and CREATE INDEX IF NOT EXISTS.
    """
    migration_path = (
        Path(__file__).resolve().parent.parent  # agentia/
        / "db"
        / "migrations"
        / "001_create_users.sql"
    )
    if not migration_path.exists():
        pytest.skip(
            f"Migration file not found at {migration_path} — "
            "this test will pass once the migration file is created"
        )

    sql = migration_path.read_text()

    def _run_sql(ddl_conn, text):
        # psycopg3 does not support multi-statement strings in execute();
        # split on ';' and execute each statement individually.
        for stmt in text.split(";"):
            stmt = stmt.strip()
            if stmt:
                ddl_conn.execute(stmt)

    # Run against a fresh autocommit connection to avoid transaction issues
    # with DDL statements
    with psycopg.connect(DB_DSN, autocommit=True) as ddl_conn:
        _run_sql(ddl_conn, sql)
        # Run a second time to verify idempotency
        _run_sql(ddl_conn, sql)


# ---------------------------------------------------------------------------
# T-18: AC-17 — auth_provider without auth_provider_id raises CHECK
# ---------------------------------------------------------------------------


def test_auth_provider_requires_provider_id(conn):
    """AC-17: Inserting a row with auth_provider set but auth_provider_id=NULL
    raises CheckViolation."""
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO users (email, display_name,
                               auth_provider, auth_provider_id)
            VALUES ('noid@example.com', 'No Provider ID', 'github', NULL)
            """,
        )


# ---------------------------------------------------------------------------
# T-19: AC-16 (index) — Partial index on `is_active = FALSE` exists
# ---------------------------------------------------------------------------


def test_partial_index_inactive_exists(conn):
    """AC-16 (index): A partial index on users WHERE is_active = false exists."""
    rows = conn.execute(
        """
        SELECT indexname, indexdef
        FROM pg_indexes
        WHERE schemaname = 'public'
          AND tablename  = 'users'
          AND indexdef ILIKE '%where%is_active%false%'
        """,
    ).fetchall()
    assert rows, (
        "No partial index found on users(id) WHERE is_active = false. "
        "Expected users_is_active_idx or equivalent."
    )
