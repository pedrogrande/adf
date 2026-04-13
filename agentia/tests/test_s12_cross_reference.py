"""
Tests for S12: `cross_reference` table schema.

Run with:
  pytest agentia/tests/test_s12_cross_reference.py -v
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
        (owner_id, "S12 Design System"),
    ).fetchone()
    return row[0]


def _insert_template_definition(conn):
    row = conn.execute(
        """
        INSERT INTO template_definition (template_type, title, version, ordering)
        VALUES (%s, %s, %s, %s)
        RETURNING id
        """,
        ("design", "S12 Template", "1.0", 1),
    ).fetchone()
    return row[0]


def _insert_template_section(conn, template_id):
    row = conn.execute(
        """
        INSERT INTO template_section (template_id, section_number, section_title, ordering, section_role)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
        """,
        (template_id, "1", "S12 Section", 1, "standard"),
    ).fetchone()
    return row[0]


def _insert_template_question(
    conn, section_id, component_label="1.1", question_order=1
):
    row = conn.execute(
        """
        INSERT INTO template_question (section_id, component_label, question_text, question_order, response_type, template_version)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id
        """,
        (section_id, component_label, "S12 Q", question_order, "long_text", "1.0"),
    ).fetchone()
    return row[0]


def _insert_document_instance(
    conn, system_id, template_id, created_by, instance_label="S12 Doc"
):
    row = conn.execute(
        """
        INSERT INTO document_instance (system_id, template_id, instance_label, template_version_at_creation, created_by)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
        """,
        (system_id, template_id, instance_label, "1.0", created_by),
    ).fetchone()
    return row[0]


def _setup_fixture(conn):
    user_id = _insert_user(conn)
    system_id = _insert_design_system(conn, user_id)
    template_id = _insert_template_definition(conn)
    section_id = _insert_template_section(conn, template_id)
    question_id = _insert_template_question(conn, section_id)
    document_id = _insert_document_instance(conn, system_id, template_id, user_id)
    return user_id, system_id, template_id, section_id, question_id, document_id


def test_table_exists(conn):
    result = conn.execute("SELECT to_regclass('public.cross_reference')").fetchone()
    assert result is not None
    assert result[0] in ("public.cross_reference", "cross_reference")


def test_column_presence(conn):
    expected = {
        "id",
        "source_document_id",
        "source_question_id",
        "target_document_id",
        "target_question_id",
        "reference_type",
        "is_auto_generated",
        "created_at",
    }
    rows = conn.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'cross_reference'
        """,
    ).fetchall()
    actual = {r[0] for r in rows}
    missing = expected - actual
    assert not missing, f"Missing columns: {missing}"


def test_sqlalchemy_table_object():
    try:
        from agentia.db.schema.cross_reference import cross_reference_table  # type: ignore[import]
    except ImportError:
        pytest.skip("agentia.db.schema.cross_reference not yet implemented")

    expected = {
        "id",
        "source_document_id",
        "source_question_id",
        "target_document_id",
        "target_question_id",
        "reference_type",
        "is_auto_generated",
        "created_at",
    }
    actual = set(cross_reference_table.c.keys())
    assert expected <= actual


def test_reference_type_default_and_enum(conn):
    user_id, system_id, template_id, section_id, question_id, document_id = (
        _setup_fixture(conn)
    )
    target_question_id = _insert_template_question(
        conn, section_id, component_label="2.1", question_order=2
    )
    target_document_id = _insert_document_instance(
        conn, system_id, template_id, user_id, instance_label="S12 Doc 2"
    )

    row = conn.execute(
        """
        INSERT INTO cross_reference (source_document_id, source_question_id, target_document_id, target_question_id)
        VALUES (%s, %s, %s, %s)
        RETURNING reference_type, is_auto_generated
        """,
        (document_id, question_id, target_document_id, target_question_id),
    ).fetchone()
    assert row[0] == "informs"
    assert row[1] is False

    with pytest.raises(
        (psycopg.errors.CheckViolation, psycopg.errors.InvalidTextRepresentation),
    ):
        conn.execute(
            """
            INSERT INTO cross_reference (source_document_id, source_question_id, target_document_id, target_question_id, reference_type)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                document_id,
                question_id,
                target_document_id,
                target_question_id,
                "bad_type",
            ),
        )


def test_foreign_key_constraints(conn):
    user_id, system_id, template_id, section_id, question_id, document_id = (
        _setup_fixture(conn)
    )
    another_question_id = _insert_template_question(
        conn, section_id, component_label="2.1", question_order=2
    )
    another_document_id = _insert_document_instance(
        conn, system_id, template_id, user_id, instance_label="S12 Doc 2"
    )

    conn.execute(
        """
        INSERT INTO cross_reference (source_document_id, source_question_id, target_document_id, target_question_id, reference_type)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (
            document_id,
            question_id,
            another_document_id,
            another_question_id,
            "validates",
        ),
    )

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO cross_reference (source_document_id, source_question_id, target_document_id, target_question_id)
            VALUES (%s, %s, %s, %s)
            """,
            (uuid.uuid4(), question_id, another_document_id, another_question_id),
        )
    conn.rollback()

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO cross_reference (source_document_id, source_question_id, target_document_id, target_question_id)
            VALUES (%s, %s, %s, %s)
            """,
            (document_id, uuid.uuid4(), another_document_id, another_question_id),
        )
    conn.rollback()

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO cross_reference (source_document_id, source_question_id, target_document_id, target_question_id)
            VALUES (%s, %s, %s, %s)
            """,
            (document_id, question_id, uuid.uuid4(), another_question_id),
        )
    conn.rollback()

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO cross_reference (source_document_id, source_question_id, target_document_id, target_question_id)
            VALUES (%s, %s, %s, %s)
            """,
            (document_id, question_id, another_document_id, uuid.uuid4()),
        )
    conn.rollback()


def test_no_self_reference(conn):
    _, _, _, _, question_id, document_id = _setup_fixture(conn)

    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO cross_reference (source_document_id, source_question_id, target_document_id, target_question_id)
            VALUES (%s, %s, %s, %s)
            """,
            (document_id, question_id, document_id, question_id),
        )
