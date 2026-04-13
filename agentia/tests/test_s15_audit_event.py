"""
Tests for S15: `audit_event` table schema.

Run with:
  pytest agentia/tests/test_s15_audit_event.py -v
"""

import uuid

import psycopg
import psycopg.errors
import pytest

import agentia.migrate

DB_DSN = "postgresql://ai:ai@localhost:5532/ai"


@pytest.fixture(scope="module", autouse=True)
def apply_migrations():
    agentia.migrate.run()


@pytest.fixture(scope="module")
def conn():
    with psycopg.connect(DB_DSN, autocommit=False) as connection:
        yield connection


@pytest.fixture(autouse=True)
def rollback_after_test(conn):
    yield
    conn.rollback()


def _insert_audit_event(
    conn,
    *,
    event_type="test.event",
    resource_type=None,
    resource_id=None,
    performed_by=None,
    details=None,
):
    row = conn.execute(
        """
        INSERT INTO audit_event (event_type, resource_type, resource_id, performed_by, details)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id, event_type, resource_type, resource_id, performed_by, performed_at, details
        """,
        (event_type, resource_type, resource_id, performed_by, details),
    ).fetchone()
    return row


def test_table_exists(conn):
    result = conn.execute("SELECT to_regclass('public.audit_event')").fetchone()
    assert result is not None
    assert result[0] in ("public.audit_event", "audit_event")


def test_column_presence(conn):
    expected = {
        "id",
        "event_type",
        "resource_type",
        "resource_id",
        "performed_by",
        "performed_at",
        "details",
    }
    rows = conn.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'audit_event'
        """,
    ).fetchall()
    actual = {r[0] for r in rows}
    missing = expected - actual
    assert not missing, f"Missing columns: {missing}"


def test_sqlalchemy_table_object():
    try:
        from agentia.db.schema.audit_event import audit_event_table  # type: ignore[import]
    except ImportError:
        pytest.skip("agentia.db.schema.audit_event not yet implemented")

    expected = {
        "id",
        "event_type",
        "resource_type",
        "resource_id",
        "performed_by",
        "performed_at",
        "details",
    }
    actual = set(audit_event_table.c.keys())
    assert expected <= actual


def test_insert_defaults(conn):
    row = _insert_audit_event(conn)
    assert isinstance(row[0], uuid.UUID)
    assert row[5] is not None
    assert row[1] == "test.event"


def test_event_type_not_null(conn):
    with pytest.raises(psycopg.errors.NotNullViolation):
        conn.execute(
            """
            INSERT INTO audit_event (event_type)
            VALUES (NULL)
            """,
        )


def test_immutable_trigger_prevents_update(conn):
    row = _insert_audit_event(conn)

    with pytest.raises(psycopg.errors.RaiseException):
        conn.execute(
            """
            UPDATE audit_event
            SET event_type = %s
            WHERE id = %s
            """,
            ("test.event.updated", row[0]),
        )


def test_immutable_trigger_prevents_delete(conn):
    row = _insert_audit_event(conn)

    with pytest.raises(psycopg.errors.RaiseException):
        conn.execute(
            """
            DELETE FROM audit_event
            WHERE id = %s
            """,
            (row[0],),
        )
