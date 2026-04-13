"""
Tests for S10: `readiness_check` table schema.

Run with:
  pytest agentia/tests/test_s10_readiness_check.py -v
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
        (owner_id, "S10 Design System"),
    ).fetchone()
    return row[0]


def _insert_template_definition(conn):
    row = conn.execute(
        """
        INSERT INTO template_definition (template_type, title, version, ordering)
        VALUES (%s, %s, %s, %s)
        RETURNING id
        """,
        ("design", "S10 Template", "1.0", 1),
    ).fetchone()
    return row[0]


def _insert_template_section(conn, template_id):
    row = conn.execute(
        """
        INSERT INTO template_section (template_id, section_number, section_title, ordering, section_role)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
        """,
        (template_id, "1", "S10 Section", 1, "readiness_checklist"),
    ).fetchone()
    return row[0]


def _insert_template_question(conn, section_id):
    row = conn.execute(
        """
        INSERT INTO template_question (section_id, component_label, question_text, question_order, response_type, template_version)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id
        """,
        (section_id, "1.1", "S10 Q", 1, "boolean", "1.0"),
    ).fetchone()
    return row[0]


def _insert_document_instance(conn, system_id, template_id, created_by):
    row = conn.execute(
        """
        INSERT INTO document_instance (system_id, template_id, instance_label, template_version_at_creation, created_by)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
        """,
        (system_id, template_id, "S10 Doc", "1.0", created_by),
    ).fetchone()
    return row[0]


def test_table_exists(conn):
    result = conn.execute("SELECT to_regclass('public.readiness_check')").fetchone()
    assert result is not None
    assert result[0] in ("public.readiness_check", "readiness_check")


def test_column_presence(conn):
    expected = {
        "id",
        "document_id",
        "question_id",
        "status",
        "notes",
        "checked_by",
        "checked_at",
    }
    rows = conn.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'readiness_check'
        """,
    ).fetchall()
    actual = {r[0] for r in rows}
    missing = expected - actual
    assert not missing, f"Missing columns: {missing}"


def test_sqlalchemy_table_object():
    try:
        from agentia.db.schema.readiness_check import readiness_check_table  # type: ignore[import]
    except ImportError:
        pytest.skip("agentia.db.schema.readiness_check not yet implemented")

    expected = {
        "id",
        "document_id",
        "question_id",
        "status",
        "notes",
        "checked_by",
        "checked_at",
    }
    actual = set(readiness_check_table.c.keys())
    assert expected <= actual


def test_status_default_and_enum(conn):
    user_id = _insert_user(conn)
    system_id = _insert_design_system(conn, user_id)
    template_id = _insert_template_definition(conn)
    section_id = _insert_template_section(conn, template_id)
    question_id = _insert_template_question(conn, section_id)
    document_id = _insert_document_instance(conn, system_id, template_id, user_id)

    row = conn.execute(
        """
        INSERT INTO readiness_check (document_id, question_id)
        VALUES (%s, %s)
        RETURNING status
        """,
        (document_id, question_id),
    ).fetchone()
    assert row[0] == "unchecked"

    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO readiness_check (document_id, question_id, status)
            VALUES (%s, %s, %s)
            """,
            (document_id, question_id, "bad_status"),
        )


def test_foreign_key_constraints(conn):
    user_id = _insert_user(conn)
    system_id = _insert_design_system(conn, user_id)
    template_id = _insert_template_definition(conn)
    section_id = _insert_template_section(conn, template_id)
    question_id = _insert_template_question(conn, section_id)
    document_id = _insert_document_instance(conn, system_id, template_id, user_id)

    conn.execute(
        """
        INSERT INTO readiness_check (document_id, question_id, status, checked_by)
        VALUES (%s, %s, %s, %s)
        """,
        (document_id, question_id, "pass", user_id),
    )


def test_fk_document_id_constraint(conn):
    user_id = _insert_user(conn)
    system_id = _insert_design_system(conn, user_id)
    template_id = _insert_template_definition(conn)
    section_id = _insert_template_section(conn, template_id)
    question_id = _insert_template_question(conn, section_id)
    document_id = _insert_document_instance(conn, system_id, template_id, user_id)

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO readiness_check (document_id, question_id, status)
            VALUES (%s, %s, %s)
            """,
            (uuid.uuid4(), question_id, "pass"),
        )


def test_fk_question_id_constraint(conn):
    user_id = _insert_user(conn)
    system_id = _insert_design_system(conn, user_id)
    template_id = _insert_template_definition(conn)
    section_id = _insert_template_section(conn, template_id)
    question_id = _insert_template_question(conn, section_id)
    document_id = _insert_document_instance(conn, system_id, template_id, user_id)

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO readiness_check (document_id, question_id, status)
            VALUES (%s, %s, %s)
            """,
            (document_id, uuid.uuid4(), "pass"),
        )


def test_fk_checked_by_constraint(conn):
    user_id = _insert_user(conn)
    system_id = _insert_design_system(conn, user_id)
    template_id = _insert_template_definition(conn)
    section_id = _insert_template_section(conn, template_id)
    question_id = _insert_template_question(conn, section_id)
    document_id = _insert_document_instance(conn, system_id, template_id, user_id)

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO readiness_check (document_id, question_id, status, checked_by)
            VALUES (%s, %s, %s, %s)
            """,
            (document_id, question_id, "pass", uuid.uuid4()),
        )


def test_unique_document_question_constraint(conn):
    user_id = _insert_user(conn)
    system_id = _insert_design_system(conn, user_id)
    template_id = _insert_template_definition(conn)
    section_id = _insert_template_section(conn, template_id)
    question_id = _insert_template_question(conn, section_id)
    document_id = _insert_document_instance(conn, system_id, template_id, user_id)

    conn.execute(
        """
        INSERT INTO readiness_check (document_id, question_id, status)
        VALUES (%s, %s, %s)
        """,
        (document_id, question_id, "pass"),
    )

    with pytest.raises(psycopg.errors.UniqueViolation):
        conn.execute(
            """
            INSERT INTO readiness_check (document_id, question_id, status)
            VALUES (%s, %s, %s)
            """,
            (document_id, question_id, "fail"),
        )
