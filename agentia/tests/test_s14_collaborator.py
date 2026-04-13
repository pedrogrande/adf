"""
Tests for S14: `collaborator` table schema.

Run with:
  pytest agentia/tests/test_s14_collaborator.py -v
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


def _insert_design_system(conn, owner_id):
    row = conn.execute(
        """
        INSERT INTO design_system (owner_id, name)
        VALUES (%s, %s)
        RETURNING id
        """,
        (owner_id, "S14 Design System"),
    ).fetchone()
    return row[0]


def _insert_collaborator(
    conn,
    system_id,
    user_id,
    granted_by,
    role="viewer",
    granted_at=None,
    revoked_at=None,
):
    row = conn.execute(
        """
        INSERT INTO collaborator (system_id, user_id, role, granted_by, granted_at, revoked_at)
        VALUES (%s, %s, %s, %s, COALESCE(%s, now()), %s)
        RETURNING id, granted_at, revoked_at
        """,
        (system_id, user_id, role, granted_by, granted_at, revoked_at),
    ).fetchone()
    return row


def test_table_exists(conn):
    result = conn.execute("SELECT to_regclass('public.collaborator')").fetchone()
    assert result is not None
    assert result[0] in ("public.collaborator", "collaborator")


def test_column_presence(conn):
    expected = {
        "id",
        "system_id",
        "user_id",
        "role",
        "granted_by",
        "granted_at",
        "revoked_at",
    }
    rows = conn.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'collaborator'
        """,
    ).fetchall()
    actual = {r[0] for r in rows}
    missing = expected - actual
    assert not missing, f"Missing columns: {missing}"


def test_sqlalchemy_table_object():
    try:
        from agentia.db.schema.collaborator import collaborator_table  # type: ignore[import]
    except ImportError:
        pytest.skip("agentia.db.schema.collaborator not yet implemented")

    expected = {
        "id",
        "system_id",
        "user_id",
        "role",
        "granted_by",
        "granted_at",
        "revoked_at",
    }
    actual = set(collaborator_table.c.keys())
    assert expected <= actual


def test_insert_defaults(conn):
    user_id = _insert_user(conn, email="s14-user@example.com")
    system_id = _insert_design_system(conn, user_id)
    row = _insert_collaborator(conn, system_id, user_id, user_id)

    assert isinstance(row[0], uuid.UUID)
    assert row[1] is not None
    assert row[2] is None


def test_role_enum_constraint(conn):
    for role in ["owner", "editor", "reviewer", "viewer"]:
        user_id = _insert_user(conn, email=f"s14-role-{role}@example.com")
        system_id = _insert_design_system(conn, user_id)
        _insert_collaborator(conn, system_id, user_id, user_id, role=role)

    user_id = _insert_user(conn, email="s14-role-invalid@example.com")
    system_id = _insert_design_system(conn, user_id)
    with pytest.raises(
        (psycopg.errors.CheckViolation, psycopg.errors.InvalidTextRepresentation)
    ):
        _insert_collaborator(conn, system_id, user_id, user_id, role="bad-role")


def test_active_unique_constraint(conn):
    user_id = _insert_user(conn, email="s14-active@example.com")
    system_id = _insert_design_system(conn, user_id)

    first_id, _, _ = _insert_collaborator(
        conn, system_id, user_id, user_id, role="viewer"
    )

    conn.execute("SAVEPOINT active_unique")
    with pytest.raises(psycopg.errors.UniqueViolation):
        _insert_collaborator(conn, system_id, user_id, user_id, role="editor")
    conn.execute("ROLLBACK TO SAVEPOINT active_unique")

    conn.execute(
        "UPDATE collaborator SET revoked_at = %s WHERE id = %s",
        ("2026-01-01T00:00:00Z", first_id),
    )

    _insert_collaborator(conn, system_id, user_id, user_id, role="editor")


def test_foreign_key_constraints(conn):
    user_id = _insert_user(conn, email="s14-fk-user@example.com")
    system_id = _insert_design_system(conn, user_id)

    conn.execute("SAVEPOINT fk1")
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        _insert_collaborator(conn, uuid.uuid4(), user_id, user_id)
    conn.execute("ROLLBACK TO SAVEPOINT fk1")

    conn.execute("SAVEPOINT fk2")
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        _insert_collaborator(conn, system_id, uuid.uuid4(), user_id)
    conn.execute("ROLLBACK TO SAVEPOINT fk2")

    conn.execute("SAVEPOINT fk3")
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        _insert_collaborator(conn, system_id, user_id, uuid.uuid4())
    conn.execute("ROLLBACK TO SAVEPOINT fk3")
