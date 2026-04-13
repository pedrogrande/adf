"""
Tests for S5: `template_section` table schema.

Prerequisites:
  - Migrations should be run automatically by tests.
  - DB: postgresql+psycopg://ai:ai@localhost:5532/ai

Run with:
  pytest agentia/tests/test_s5_template_section.py -v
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
        ("design", "Template for section tests", "1.0", 1),
    ).fetchone()
    return row[0]


def test_template_section_table_exists(conn):
    result = conn.execute("SELECT to_regclass('public.template_section')").fetchone()
    assert result is not None
    assert result[0] is not None, "Table 'public.template_section' does not exist"


def test_all_columns_exist(conn):
    expected = {
        "id",
        "template_id",
        "section_number",
        "section_title",
        "section_description",
        "ordering",
        "section_role",
        "created_at",
        "updated_at",
    }
    rows = conn.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = 'template_section'
        """,
    ).fetchall()
    actual = {r[0] for r in rows}
    missing = expected - actual
    assert not missing, f"Missing columns: {missing}"


def test_template_id_fk_references_template_definition(conn):
    tid = create_base_template(conn)
    inserted = conn.execute(
        """
        INSERT INTO template_section (template_id, section_number, section_title, ordering, section_role)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
        """,
        (tid, "1", "Intro", 1, "standard"),
    ).fetchone()
    assert inserted is not None

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO template_section (template_id, section_number, section_title, ordering, section_role)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (uuid.uuid4(), "1", "Intro", 1, "standard"),
        )


def test_section_role_valid_and_invalid_values(conn):
    tid = create_base_template(conn)
    valid_values = [
        "standard",
        "identity_card",
        "register_table",
        "readiness_checklist",
        "open_decisions",
    ]
    for role in valid_values:
        row = conn.execute(
            """
            INSERT INTO template_section (template_id, section_number, section_title, ordering, section_role)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING section_role
            """,
            (tid, f"{role}", "test", 1 + valid_values.index(role), role),
        ).fetchone()
        assert row[0] == role

    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO template_section (template_id, section_number, section_title, ordering, section_role)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (tid, "X", "Invalid Role", 99, "bad_role"),
        )


def test_ordering_constraints(conn):
    tid = create_base_template(conn)
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO template_section (template_id, section_number, section_title, ordering, section_role)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (tid, "1", "Low order", 0, "standard"),
        )


def test_not_null_constraints_for_section_number_and_title(conn):
    tid = create_base_template(conn)
    with pytest.raises(psycopg.errors.NotNullViolation):
        conn.execute(
            """
            INSERT INTO template_section (template_id, section_number, section_title, ordering, section_role)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (tid, None, "No number", 1, "standard"),
        )

    with pytest.raises(psycopg.errors.NotNullViolation):
        conn.execute(
            """
            INSERT INTO template_section (template_id, section_number, section_title, ordering, section_role)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (tid, "2", None, 2, "standard"),
        )


def test_unique_constraints_template_and_section_number_ordering(conn):
    tid = create_base_template(conn)
    conn.execute(
        """
        INSERT INTO template_section (template_id, section_number, section_title, ordering, section_role)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (tid, "1", "A", 1, "standard"),
    )

    with pytest.raises(psycopg.errors.UniqueViolation):
        conn.execute(
            """
            INSERT INTO template_section (template_id, section_number, section_title, ordering, section_role)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (tid, "1", "B", 2, "standard"),
        )

    with pytest.raises(psycopg.errors.UniqueViolation):
        conn.execute(
            """
            INSERT INTO template_section (template_id, section_number, section_title, ordering, section_role)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (tid, "2", "C", 1, "standard"),
        )


def test_migration_is_idempotent(conn):
    # running migrations again should not fail
    agentia.migrate.run()
    row = conn.execute("SELECT to_regclass('public.template_section')").fetchone()
    assert row[0] == "public.template_section"
