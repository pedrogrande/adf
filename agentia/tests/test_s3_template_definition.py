"""
Tests for S3: `template_definition` table schema.

Prerequisites:
  - Migrations should be run automatically by tests.
  - DB: postgresql+psycopg://ai:ai@localhost:5532/ai

Run with:
  pytest agentia/tests/test_s3_template_definition.py -v
"""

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


def test_template_definition_table_exists(conn):
    result = conn.execute("SELECT to_regclass('public.template_definition')").fetchone()
    assert result is not None
    assert result[0] is not None, "Table 'public.template_definition' does not exist"


def test_all_columns_exist(conn):
    expected = {
        "id",
        "template_type",
        "title",
        "description",
        "version",
        "ordering",
        "allows_multiple_instances",
        "created_at",
        "updated_at",
    }
    rows = conn.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = 'template_definition'
        """,
    ).fetchall()
    actual = {r[0] for r in rows}
    missing = expected - actual
    assert not missing, f"Missing columns: {missing}"


def test_template_type_constraint_allows_valid_values(conn):
    row = conn.execute(
        """
        INSERT INTO template_definition (template_type, title, version, ordering)
        VALUES (%s, %s, %s, %s)
        RETURNING template_type
        """,
        ("design", "Design Test", "1.0", 1),
    ).fetchone()
    assert row[0] == "design"


def test_template_type_constraint_rejects_invalid(conn):
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO template_definition (template_type, title, version, ordering)
            VALUES (%s, %s, %s, %s)
            """,
            ("bad_type", "Bad Test", "1.0", 1),
        )


def test_ordering_range_constraints(conn):
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO template_definition (template_type, title, version, ordering)
            VALUES (%s, %s, %s, %s)
            """,
            ("design", "Low", "1.0", 0),
        )
    conn.rollback()

    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO template_definition (template_type, title, version, ordering)
            VALUES (%s, %s, %s, %s)
            """,
            ("design", "High", "1.0", 8),
        )
    conn.rollback()


def test_title_not_empty_constraint(conn):
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO template_definition (template_type, title, version, ordering)
            VALUES (%s, %s, %s, %s)
            """,
            ("design", "", "1.0", 1),
        )


def test_version_not_empty_constraint(conn):
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO template_definition (template_type, title, version, ordering)
            VALUES (%s, %s, %s, %s)
            """,
            ("design", "Valid Title", "", 1),
        )


def test_allows_multiple_instances_behavior(conn):
    row = conn.execute(
        """
        INSERT INTO template_definition (template_type, title, version, ordering)
        VALUES (%s, %s, %s, %s)
        RETURNING allows_multiple_instances
        """,
        ("design", "Design Template", "1.0", 1),
    ).fetchone()
    assert row[0] is False

    row = conn.execute(
        """
        INSERT INTO template_definition (template_type, title, version, ordering, allows_multiple_instances)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING allows_multiple_instances
        """,
        ("agent_spec", "Agent Spec Template", "1.0", 2, True),
    ).fetchone()
    assert row[0] is True


def test_allows_multiple_instances_constraint_on_non_agent_spec(conn):
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO template_definition (template_type, title, version, ordering, allows_multiple_instances)
            VALUES (%s, %s, %s, %s, %s)
            """,
            ("design", "Design Template", "1.0", 3, True),
        )
