"""
Tests for S6: `template_question` table schema.

Run with:
  pytest agentia/tests/test_s6_template_question.py -v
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


def create_base_template(conn):
    row = conn.execute(
        """
        INSERT INTO template_definition (template_type, title, version, ordering)
        VALUES (%s, %s, %s, %s)
        RETURNING id
        """,
        ("design", "Template for question tests", "1.0", 1),
    ).fetchone()
    return row[0]


def create_base_section(conn, template_id):
    row = conn.execute(
        """
        INSERT INTO template_section (template_id, section_number, section_title, ordering, section_role)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
        """,
        (template_id, "1", "Q section", 1, "standard"),
    ).fetchone()
    return row[0]


def test_template_question_table_exists(conn):
    result = conn.execute("SELECT to_regclass('public.template_question')").fetchone()
    assert result is not None
    assert result[0] is not None, "Table 'public.template_question' does not exist"


def test_all_columns_exist(conn):
    expected = {
        "id",
        "section_id",
        "component_label",
        "question_text",
        "question_order",
        "response_type",
        "is_required",
        "is_readiness_check",
        "is_identity_card_field",
        "guidance_text",
        "cross_ref_source_question_id",
        "cross_ref_population_rule",
        "template_version",
        "deprecated_at",
        "created_at",
        "updated_at",
    }
    rows = conn.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = 'template_question'
        """,
    ).fetchall()
    actual = {r[0] for r in rows}
    missing = expected - actual
    assert not missing, f"Missing columns: {missing}"


def test_section_id_fk_references_template_section(conn):
    tid = create_base_template(conn)
    sid = create_base_section(conn, tid)
    inserted = conn.execute(
        """
        INSERT INTO template_question (section_id, component_label, question_text, question_order, response_type, template_version)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id
        """,
        (
            sid,
            "2.1 — Agent Roster",
            "Who is in the agent roster?",
            1,
            "long_text",
            "1.0",
        ),
    ).fetchone()
    assert inserted is not None

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO template_question (section_id, component_label, question_text, question_order, response_type, template_version)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (uuid.uuid4(), "x", "invalid", 1, "short_text", "1.0"),
        )


def test_response_type_valid_and_invalid_values(conn):
    tid = create_base_template(conn)
    sid = create_base_section(conn, tid)
    valid_values = [
        "long_text",
        "short_text",
        "boolean",
        "select",
        "table_row",
        "checklist_item",
    ]
    for idx, rt in enumerate(valid_values, start=1):
        row = conn.execute(
            """
            INSERT INTO template_question (section_id, component_label, question_text, question_order, response_type, template_version)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING response_type
            """,
            (sid, f"{idx}", "test", idx, rt, "1.0"),
        ).fetchone()
        assert row[0] == rt

    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO template_question (section_id, component_label, question_text, question_order, response_type, template_version)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (sid, "X", "Invalid response type", 99, "bad_type", "1.0"),
        )


def test_question_order_constraints(conn):
    tid = create_base_template(conn)
    sid = create_base_section(conn, tid)
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO template_question (section_id, component_label, question_text, question_order, response_type, template_version)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (sid, "1", "bad order", 0, "short_text", "1.0"),
        )


def test_unique_constraint_section_and_question_order(conn):
    tid = create_base_template(conn)
    sid = create_base_section(conn, tid)

    conn.execute(
        """
        INSERT INTO template_question (section_id, component_label, question_text, question_order, response_type, template_version)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (sid, "2.1", "A", 1, "short_text", "1.0"),
    )

    with pytest.raises(psycopg.errors.UniqueViolation):
        conn.execute(
            """
            INSERT INTO template_question (section_id, component_label, question_text, question_order, response_type, template_version)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (sid, "2.2", "B", 1, "long_text", "1.0"),
        )


def test_unique_constraint_section_and_component_label(conn):
    tid = create_base_template(conn)
    sid = create_base_section(conn, tid)

    conn.execute(
        """
        INSERT INTO template_question (section_id, component_label, question_text, question_order, response_type, template_version)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (sid, "2.1", "A", 1, "short_text", "1.0"),
    )

    with pytest.raises(psycopg.errors.UniqueViolation):
        conn.execute(
            """
            INSERT INTO template_question (section_id, component_label, question_text, question_order, response_type, template_version)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (sid, "2.1", "B", 2, "long_text", "1.0"),
        )


def test_boolean_default_and_deprecated_field(conn):
    tid = create_base_template(conn)
    sid = create_base_section(conn, tid)
    row = conn.execute(
        """
        INSERT INTO template_question (section_id, component_label, question_text, question_order, response_type, template_version)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING is_required, is_readiness_check, is_identity_card_field, deprecated_at
        """,
        (sid, "2.1", "Default flag test", 1, "short_text", "1.0"),
    ).fetchone()

    assert row[0] is False
    assert row[1] is False
    assert row[2] is False
    assert row[3] is None

    row2 = conn.execute(
        """
        INSERT INTO template_question (section_id, component_label, question_text, question_order, response_type, is_required, is_readiness_check, is_identity_card_field, template_version, deprecated_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, now())
        RETURNING is_required, is_readiness_check, is_identity_card_field, deprecated_at IS NOT NULL
        """,
        (sid, "2.2", "Set true test", 2, "short_text", True, True, True, "1.0"),
    ).fetchone()

    assert row2 == (True, True, True, True)


def test_cross_ref_source_question_id_fk(conn):
    tid = create_base_template(conn)
    sid = create_base_section(conn, tid)

    q1 = conn.execute(
        """
        INSERT INTO template_question (section_id, component_label, question_text, question_order, response_type, template_version)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id
        """,
        (sid, "2.1", "Source question", 1, "short_text", "1.0"),
    ).fetchone()[0]

    q2 = conn.execute(
        """
        INSERT INTO template_question (section_id, component_label, question_text, question_order, response_type, cross_ref_source_question_id, template_version)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING id
        """,
        (sid, "2.2", "Target question", 2, "short_text", q1, "1.0"),
    ).fetchone()[0]

    row = conn.execute(
        "SELECT cross_ref_source_question_id FROM template_question WHERE id = %s",
        (q2,),
    ).fetchone()
    assert row[0] == q1

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO template_question (section_id, component_label, question_text, question_order, response_type, cross_ref_source_question_id, template_version)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (sid, "2.3", "Bad cross ref", 3, "short_text", uuid.uuid4(), "1.0"),
        )


def test_insert_lookup_cycle(conn):
    tid = create_base_template(conn)
    sid = create_base_section(conn, tid)

    qid = conn.execute(
        """
        INSERT INTO template_question (section_id, component_label, question_text, question_order, response_type, is_required, is_readiness_check, is_identity_card_field, template_version)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id
        """,
        (sid, "2.4", "Read circularity", 3, "long_text", True, True, False, "1.0"),
    ).fetchone()[0]

    fetch = conn.execute(
        "SELECT component_label, question_text, question_order, response_type, is_required, is_readiness_check, is_identity_card_field, template_version FROM template_question WHERE id = %s",
        (qid,),
    ).fetchone()
    assert fetch == (
        "2.4",
        "Read circularity",
        3,
        "long_text",
        True,
        True,
        False,
        "1.0",
    )


def test_migration_is_idempotent(conn):
    agentia.migrate.run()
    row = conn.execute("SELECT to_regclass('public.template_question')").fetchone()
    assert row[0] in ("public.template_question", "template_question")
