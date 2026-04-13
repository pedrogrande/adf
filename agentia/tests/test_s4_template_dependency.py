"""
Tests for S4: `template_dependency` table schema.

Prerequisites:
  - Migrations should be run automatically by tests.
  - DB: postgresql+psycopg://ai:ai@localhost:5532/ai

Run with:
  pytest agentia/tests/test_s4_template_dependency.py -v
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


def create_two_templates(conn):
    row = conn.execute(
        """
        INSERT INTO template_definition (template_type, title, version, ordering)
        VALUES (%s, %s, %s, %s)
        RETURNING id
        """,
        ("design", "Template A", "1.0", 1),
    ).fetchone()
    id_a = row[0]

    row = conn.execute(
        """
        INSERT INTO template_definition (template_type, title, version, ordering)
        VALUES (%s, %s, %s, %s)
        RETURNING id
        """,
        ("design", "Template B", "1.0", 2),
    ).fetchone()
    id_b = row[0]

    return id_a, id_b


def test_template_dependency_table_exists(conn):
    result = conn.execute("SELECT to_regclass('public.template_dependency')").fetchone()
    assert result is not None
    assert result[0] is not None, "Table 'public.template_dependency' does not exist"


def test_all_columns_exist(conn):
    expected = {
        "id",
        "template_id",
        "depends_on_template_id",
        "dependency_type",
        "required_section_id",
        "created_at",
        "updated_at",
    }
    rows = conn.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = 'template_dependency'
        """,
    ).fetchall()
    actual = {r[0] for r in rows}
    missing = expected - actual
    assert not missing, f"Missing columns: {missing}"


def test_foreign_key_constraints_template_reference(conn):
    tid, did = create_two_templates(conn)
    inserted = conn.execute(
        """
        INSERT INTO template_dependency (template_id, depends_on_template_id, dependency_type)
        VALUES (%s, %s, %s)
        RETURNING id
        """,
        (tid, did, "must_complete"),
    ).fetchone()
    assert inserted is not None

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO template_dependency (template_id, depends_on_template_id, dependency_type)
            VALUES (%s, %s, %s)
            """,
            (uuid.uuid4(), did, "must_complete"),
        )


def test_dependency_type_valid_values(conn):
    tid, did = create_two_templates(conn)
    for value in ["must_complete", "section_complete", "informs"]:
        data = {
            "template_id": tid,
            "depends_on_template_id": did,
            "dependency_type": value,
            "required_section_id": (
                uuid.uuid4() if value == "section_complete" else None
            ),
        }
        row = conn.execute(
            """
            INSERT INTO template_dependency (template_id, depends_on_template_id, dependency_type, required_section_id)
            VALUES (%s, %s, %s, %s)
            RETURNING dependency_type, required_section_id
            """,
            (
                data["template_id"],
                data["depends_on_template_id"],
                data["dependency_type"],
                data["required_section_id"],
            ),
        ).fetchone()
        assert row[0] == value
        if value == "section_complete":
            assert row[1] is not None
        else:
            assert row[1] is None


def test_dependency_type_invalid_value(conn):
    tid, did = create_two_templates(conn)
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO template_dependency (template_id, depends_on_template_id, dependency_type)
            VALUES (%s, %s, %s)
            """,
            (tid, did, "invalid_type"),
        )


def test_section_complete_required_section_id_check(conn):
    tid, did = create_two_templates(conn)
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO template_dependency (template_id, depends_on_template_id, dependency_type)
            VALUES (%s, %s, %s)
            """,
            (tid, did, "section_complete"),
        )


def test_unique_dependency_edge(conn):
    tid, did = create_two_templates(conn)
    conn.execute(
        """
        INSERT INTO template_dependency (template_id, depends_on_template_id, dependency_type, required_section_id)
        VALUES (%s, %s, %s, %s)
        """,
        (tid, did, "must_complete", None),
    )

    with pytest.raises(psycopg.errors.UniqueViolation):
        conn.execute(
            """
            INSERT INTO template_dependency (template_id, depends_on_template_id, dependency_type, required_section_id)
            VALUES (%s, %s, %s, %s)
            """,
            (tid, did, "must_complete", None),
        )


def test_insert_and_select_depends_on(conn):
    tid, did = create_two_templates(conn)
    created = conn.execute(
        """
        INSERT INTO template_dependency (template_id, depends_on_template_id, dependency_type)
        VALUES (%s, %s, %s)
        RETURNING id, template_id, depends_on_template_id, dependency_type
        """,
        (tid, did, "informs"),
    ).fetchone()
    row = conn.execute(
        """
        SELECT id, template_id, depends_on_template_id, dependency_type
        FROM template_dependency
        WHERE id = %s
        """,
        (created[0],),
    ).fetchone()
    assert row is not None
    assert row[1] == tid
    assert row[2] == did
    assert row[3] == "informs"
