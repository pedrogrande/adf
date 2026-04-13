"""
Tests for S2: `design_system` table schema.

Prerequisites:
  - Migrations should be run automatically by tests.
  - DB: postgresql+psycopg://ai:ai@localhost:5532/ai

Run with:
  pytest agentia/tests/test_s2_design_system.py -v
"""

import re
from datetime import datetime, timezone, timedelta

import psycopg
import psycopg.errors
import pytest

import agentia.migrate

# ---------------------------------------------------------------------------
# Connection config
# ---------------------------------------------------------------------------

DB_DSN = "postgresql://ai:ai@localhost:5532/ai"


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module", autouse=True)
def apply_migrations():
    # Ensure migrations run before assertions.
    agentia.migrate.run()


@pytest.fixture(scope="module")
def conn():
    with psycopg.connect(DB_DSN, autocommit=False) as connection:
        yield connection


@pytest.fixture(autouse=True)
def rollback_after_test(conn):
    yield
    conn.rollback()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _insert_user(conn, *, email="user@example.com", display_name="Test User"):
    result = conn.execute(
        """
        INSERT INTO users (email, display_name, hashed_password)
        VALUES (%s, %s, %s)
        RETURNING *
        """,
        (email, display_name, "$2b$12$fakehash"),
    )
    row = result.fetchone()
    return dict(zip([d[0] for d in result.description], row)) if row else None


def _now_utc():
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# T-01: AC-1 — Table exists
# ---------------------------------------------------------------------------


def test_design_system_table_exists(conn):
    result = conn.execute("SELECT to_regclass('public.design_system')").fetchone()
    assert result is not None
    assert result[0] is not None, "Table 'public.design_system' does not exist"


# ---------------------------------------------------------------------------
# T-02: AC-2 — All expected columns are present
# ---------------------------------------------------------------------------

EXPECTED_COLUMNS = {
    "id",
    "owner_id",
    "name",
    "description",
    "status",
    "created_at",
    "updated_at",
}


def test_all_columns_exist(conn):
    rows = conn.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = 'design_system'
        """,
    ).fetchall()
    actual = {row[0] for row in rows}
    missing = EXPECTED_COLUMNS - actual
    assert not missing, f"Missing columns: {missing}"
    assert "is_active" not in actual


# ---------------------------------------------------------------------------
# T-03: AC-2 — Column types are correct
# ---------------------------------------------------------------------------

EXPECTED_TYPES = {
    "id": "uuid",
    "owner_id": "uuid",
    "name": "text",
    "description": "text",
    "status": "text",
    "created_at": "timestamp with time zone",
    "updated_at": "timestamp with time zone",
}


def test_column_types(conn):
    rows = conn.execute(
        """
        SELECT column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = 'design_system'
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
    user = _insert_user(conn, email="uuid-test@example.com", display_name="UUID Test")
    row = conn.execute(
        """
        INSERT INTO design_system (owner_id, name)
        VALUES (%s, %s)
        RETURNING id
        """,
        (user["id"], "UUID Test"),
    ).fetchone()
    assert row is not None
    id_value = str(row[0])
    uuid_pattern = re.compile(
        r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
        re.IGNORECASE,
    )
    assert uuid_pattern.match(id_value), f"id '{id_value}' is not a valid UUID"


# ---------------------------------------------------------------------------
# T-05: AC-4 — `name` cannot be NULL
# ---------------------------------------------------------------------------


def test_name_not_null(conn):
    user = _insert_user(conn, email="name-null@example.com", display_name="Name Null")
    with pytest.raises(psycopg.errors.NotNullViolation):
        conn.execute(
            """
            INSERT INTO design_system (owner_id, name)
            VALUES (%s, NULL)
            """,
            (user["id"],),
        )


# ---------------------------------------------------------------------------
# T-06: AC-5 — status defaults to 'draft'
# ---------------------------------------------------------------------------


def test_status_defaults_to_draft(conn):
    user = _insert_user(
        conn, email="status-default@example.com", display_name="Status Default"
    )
    row = conn.execute(
        """
        INSERT INTO design_system (owner_id, name)
        VALUES (%s, %s)
        RETURNING status
        """,
        (user["id"], "Status Default"),
    ).fetchone()
    assert row is not None
    assert row[0] == "draft"


# ---------------------------------------------------------------------------
# T-07: AC-6 — status constraint rejects invalid values
# ---------------------------------------------------------------------------


def test_status_check_constraint(conn):
    user = _insert_user(
        conn, email="status-invalid@example.com", display_name="Status Invalid"
    )
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO design_system (owner_id, name, status)
            VALUES (%s, %s, %s)
            """,
            (user["id"], "Invalid Status", "bogus"),
        )


# ---------------------------------------------------------------------------
# T-08: AC-7 — FK to users enforced
# ---------------------------------------------------------------------------


def test_owner_id_fk_enforced(conn):
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO design_system (owner_id, name)
            VALUES (%s, %s)
            """,
            ("9e4586d9-6e9e-4b8e-8b84-68b47760f1cf", "Orphan"),
        )


# ---------------------------------------------------------------------------
# T-09: AC-8 — Updated_at default and non-null behavior
# ---------------------------------------------------------------------------


def test_timestamp_default_updated(conn):
    user = _insert_user(conn, email="ts-default@example.com", display_name="TS Default")
    before = _now_utc()
    row = conn.execute(
        """
        INSERT INTO design_system (owner_id, name)
        VALUES (%s, %s)
        RETURNING created_at, updated_at
        """,
        (user["id"], "TS Default"),
    ).fetchone()
    after = _now_utc()
    assert row is not None
    created_at, updated_at = row[0], row[1]
    window = timedelta(seconds=5)
    assert before - window <= created_at <= after + window
    assert before - window <= updated_at <= after + window


# ---------------------------------------------------------------------------
# T-10: AC-9 — Migrations are idempotent
# ---------------------------------------------------------------------------


def test_migrations_are_idempotent():
    agentia.migrate.run()
    agentia.migrate.run()
