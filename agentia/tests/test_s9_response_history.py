"""
Tests for S9: `response_history` table schema.

Run with:
  pytest agentia/tests/test_s9_response_history.py -v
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


# Helpers for inserting prerequisite rows


def _insert_user(conn, *, email="user@example.com", display_name="Test User"):
    row = conn.execute(
        """
        INSERT INTO users (email, display_name, hashed_password)
        VALUES (%s, %s, %s)
        RETURNING id
        """,
        (email, display_name, "$2b$12$fakehash"),
    ).fetchone()
    return row[0]


def _insert_response(conn, user_id):
    # Insert minimal valid response row
    doc_id = uuid.uuid4()
    q_id = uuid.uuid4()
    row = conn.execute(
        """
        INSERT INTO response (document_id, question_id, response_text, responded_by)
        VALUES (%s, %s, %s, %s)
        RETURNING id, current_version
        """,
        (doc_id, q_id, "Test", user_id),
    ).fetchone()
    return row[0], row[1]


def test_table_exists(conn):
    result = conn.execute("SELECT to_regclass('public.response_history')").fetchone()
    assert result is not None
    assert result[0] == "public.response_history"


def test_column_presence(conn):
    expected = {
        "id",
        "response_id",
        "version",
        "response_text",
        "response_structured",
        "changed_by",
        "changed_at",
        "change_reason",
    }
    rows = conn.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'response_history'
        """,
    ).fetchall()
    actual = {r[0] for r in rows}
    missing = expected - actual
    assert not missing, f"Missing columns: {missing}"


def test_pk_and_uniq(conn):
    user_id = _insert_user(conn)
    response_id, version = _insert_response(conn, user_id)
    # Insert first row
    conn.execute(
        """
        INSERT INTO response_history (response_id, version, changed_by)
        VALUES (%s, %s, %s)
        """,
        (response_id, version, user_id),
    )
    # Duplicate version for same response_id should fail
    with pytest.raises(psycopg.errors.UniqueViolation):
        conn.execute(
            """
            INSERT INTO response_history (response_id, version, changed_by)
            VALUES (%s, %s, %s)
            """,
            (response_id, version, user_id),
        )


def test_fk_constraints(conn):
    user_id = _insert_user(conn)
    response_id, version = _insert_response(conn, user_id)
    # Invalid response_id
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO response_history (response_id, version, changed_by)
            VALUES (%s, %s, %s)
            """,
            (uuid.uuid4(), 1, user_id),
        )
    # Invalid changed_by
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO response_history (response_id, version, changed_by)
            VALUES (%s, %s, %s)
            """,
            (response_id, 2, uuid.uuid4()),
        )


def test_version_check(conn):
    user_id = _insert_user(conn)
    response_id, version = _insert_response(conn, user_id)
    # version < 1 should fail
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO response_history (response_id, version, changed_by)
            VALUES (%s, %s, %s)
            """,
            (response_id, 0, user_id),
        )


def test_changed_at_default(conn):
    user_id = _insert_user(conn)
    response_id, version = _insert_response(conn, user_id)
    conn.execute(
        """
        INSERT INTO response_history (response_id, version, changed_by)
        VALUES (%s, %s, %s)
        """,
        (response_id, version, user_id),
    )
    row = conn.execute(
        """
        SELECT changed_at FROM response_history WHERE response_id = %s AND version = %s
        """,
        (response_id, version),
    ).fetchone()
    assert row is not None
    assert row[0] is not None


def test_no_update_delete(conn):
    user_id = _insert_user(conn)
    response_id, version = _insert_response(conn, user_id)
    conn.execute(
        """
        INSERT INTO response_history (response_id, version, changed_by)
        VALUES (%s, %s, %s)
        """,
        (response_id, version, user_id),
    )
    # Try update
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        conn.execute(
            """
            UPDATE response_history SET change_reason = 'fail' WHERE response_id = %s
            """,
            (response_id,),
        )
    # Try delete
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        conn.execute(
            """
            DELETE FROM response_history WHERE response_id = %s
            """,
            (response_id,),
        )
