"""
Tests for S8: `response` table schema.

Run with:
  pytest agentia/tests/test_s8_response.py -v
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
        (owner_id, "S8 Design System"),
    ).fetchone()
    return row[0]


def _insert_template_definition(conn):
    row = conn.execute(
        """
        INSERT INTO template_definition (template_type, title, version, ordering)
        VALUES (%s, %s, %s, %s)
        RETURNING id
        """,
        ("design", "S8 Template", "1.0", 1),
    ).fetchone()
    return row[0]


def _insert_template_section(conn, template_id):
    row = conn.execute(
        """
        INSERT INTO template_section (template_id, section_number, section_title, ordering, section_role)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
        """,
        (template_id, "1", "S8 Section", 1, "standard"),
    ).fetchone()
    return row[0]


def _insert_template_question(conn, section_id, question_order=1):
    row = conn.execute(
        """
        INSERT INTO template_question (section_id, component_label, question_text, question_order, response_type, template_version)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id
        """,
        (
            section_id,
            f"S8Q{question_order}",
            "What is the response?",
            question_order,
            "long_text",
            "1.0",
        ),
    ).fetchone()
    return row[0]


def _insert_document_instance(
    conn, system_id, template_id, user_id, instance_label="S8 Document Instance"
):
    row = conn.execute(
        """
        INSERT INTO document_instance (system_id, template_id, instance_label, template_version_at_creation, created_by)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
        """,
        (system_id, template_id, instance_label, "1.0", user_id),
    ).fetchone()
    return row[0]


def _setup_full_context(conn, *, email="user@example.com", display_name="Test User"):
    user_id = _insert_user(conn, email=email, display_name=display_name)
    system_id = _insert_design_system(conn, user_id)
    template_id = _insert_template_definition(conn)
    section_id = _insert_template_section(conn, template_id)
    question_id = _insert_template_question(conn, section_id)
    document_id = _insert_document_instance(conn, system_id, template_id, user_id)
    return user_id, system_id, template_id, section_id, question_id, document_id


def test_response_table_exists(conn):
    result = conn.execute("SELECT to_regclass('public.response')").fetchone()
    assert result is not None
    assert result[0] is not None, "Table 'public.response' does not exist"


def test_all_columns_exist(conn):
    expected = {
        "id",
        "document_id",
        "question_id",
        "response_text",
        "response_structured",
        "is_auto_populated",
        "source_response_id",
        "current_version",
        "responded_by",
        "responded_at",
        "is_flagged",
        "flag_reason",
    }
    rows = conn.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = 'response'
        """,
    ).fetchall()
    actual = {r[0] for r in rows}
    missing = expected - actual
    assert not missing, f"Missing columns: {missing}"


def test_sqlalchemy_table_object():
    try:
        from agentia.db.schema.response import response_table  # type: ignore[import]
    except ImportError:
        pytest.skip("agentia.db.schema.response not yet implemented")

    expected = {
        "id",
        "document_id",
        "question_id",
        "response_text",
        "response_structured",
        "is_auto_populated",
        "source_response_id",
        "current_version",
        "responded_by",
        "responded_at",
        "is_flagged",
        "flag_reason",
    }
    actual = set(response_table.c.keys())
    assert expected <= actual


def test_defaults_and_checks(conn):
    user_id = _insert_user(
        conn, email="defaults-user@example.com", display_name="Defaults User"
    )
    system_id = _insert_design_system(conn, user_id)
    template_id = _insert_template_definition(conn)
    section_id = _insert_template_section(conn, template_id)
    question_id = _insert_template_question(conn, section_id)
    document_id = _insert_document_instance(conn, system_id, template_id, user_id)

    row = conn.execute(
        """
        INSERT INTO response (document_id, question_id, response_text, responded_by)
        VALUES (%s, %s, %s, %s)
        RETURNING is_auto_populated, current_version, responded_at, is_flagged, source_response_id
        """,
        (document_id, question_id, "Answer", user_id),
    ).fetchone()

    assert row[0] is False
    assert row[1] == 1
    assert row[2] is not None
    assert row[3] is False
    assert row[4] is None


def test_current_version_check(conn):
    user_id = _insert_user(
        conn,
        email="current-version-user@example.com",
        display_name="Current Version User",
    )
    system_id = _insert_design_system(conn, user_id)
    template_id = _insert_template_definition(conn)
    section_id = _insert_template_section(conn, template_id)
    question_id = _insert_template_question(conn, section_id)
    document_id = _insert_document_instance(conn, system_id, template_id, user_id)

    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO response (document_id, question_id, response_text, current_version, responded_by)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (document_id, question_id, "Bad", 0, user_id),
        )
    conn.rollback()


def test_unique_constraint_on_document_and_question(conn):
    user_id = _insert_user(
        conn, email="unique-user@example.com", display_name="Unique User"
    )
    system_id = _insert_design_system(conn, user_id)
    template_id = _insert_template_definition(conn)
    section_id = _insert_template_section(conn, template_id)
    question_id = _insert_template_question(conn, section_id)
    document_id = _insert_document_instance(conn, system_id, template_id, user_id)

    conn.execute(
        """
        INSERT INTO response (document_id, question_id, response_text, responded_by)
        VALUES (%s, %s, %s, %s)
        """,
        (document_id, question_id, "First answer", user_id),
    )

    with pytest.raises(psycopg.errors.UniqueViolation):
        conn.execute(
            """
            INSERT INTO response (document_id, question_id, response_text, responded_by)
            VALUES (%s, %s, %s, %s)
            """,
            (document_id, question_id, "Duplicate answer", user_id),
        )


def test_auto_populated_requires_source(conn):
    user_id, system_id, template_id, section_id, question_id, document_id = (
        _setup_full_context(
            conn,
            email="autopop-user@example.com",
            display_name="AutoPop User",
        )
    )

    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO response (document_id, question_id, response_text, is_auto_populated, responded_by)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (document_id, question_id, "Autofill", True, user_id),
        )
    conn.rollback()

    # re-create baseline objects after rollback
    user_id, system_id, template_id, section_id, question_id, document_id = (
        _setup_full_context(
            conn,
            email="autopop-user-2@example.com",
            display_name="AutoPop User 2",
        )
    )

    # create a second question so we can insert both source and auto-populated rows
    question_id_2 = _insert_template_question(conn, section_id, question_order=2)

    source_id = conn.execute(
        """
        INSERT INTO response (document_id, question_id, response_text, responded_by)
        VALUES (%s, %s, %s, %s)
        RETURNING id
        """,
        (document_id, question_id_2, "Source", user_id),
    ).fetchone()[0]

    document_id_2 = _insert_document_instance(
        conn, system_id, template_id, user_id, instance_label="S8 Document Instance 2"
    )

    row = conn.execute(
        """
        INSERT INTO response (document_id, question_id, response_text, is_auto_populated, source_response_id, responded_by)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING source_response_id
        """,
        (document_id_2, question_id_2, "Copied", True, source_id, user_id),
    ).fetchone()
    assert row[0] == source_id


def test_fk_violations(conn):
    user_id = _insert_user(conn, email="fk-user@example.com", display_name="FK User")
    system_id = _insert_design_system(conn, user_id)
    template_id = _insert_template_definition(conn)
    section_id = _insert_template_section(conn, template_id)
    question_id = _insert_template_question(conn, section_id)
    document_id = _insert_document_instance(conn, system_id, template_id, user_id)

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO response (document_id, question_id, response_text, responded_by)
            VALUES (%s, %s, %s, %s)
            """,
            (uuid.uuid4(), question_id, "Bad", user_id),
        )
    conn.rollback()

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO response (document_id, question_id, response_text, responded_by)
            VALUES (%s, %s, %s, %s)
            """,
            (document_id, uuid.uuid4(), "Bad", user_id),
        )
    conn.rollback()

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO response (document_id, question_id, response_text, responded_by)
            VALUES (%s, %s, %s, %s)
            """,
            (document_id, question_id, "Bad", uuid.uuid4()),
        )
    conn.rollback()

    # source_response id foreign key
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO response (document_id, question_id, response_text, source_response_id, responded_by)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (document_id, question_id, "Bad", uuid.uuid4(), user_id),
        )
