"""
Tests for S7: `document_instance` table schema.

Run with:
  pytest agentia/tests/test_s7_document_instance.py -v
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
        (owner_id, "S7 Design System"),
    ).fetchone()
    return row[0]


def _insert_template_definition(conn):
    row = conn.execute(
        """
        INSERT INTO template_definition (template_type, title, version, ordering)
        VALUES (%s, %s, %s, %s)
        RETURNING id
        """,
        ("design", "S7 Template", "1.0", 1),
    ).fetchone()
    return row[0]


def test_document_instance_table_exists(conn):
    result = conn.execute("SELECT to_regclass('public.document_instance')").fetchone()
    assert result is not None
    assert result[0] is not None, "Table 'public.document_instance' does not exist"


def test_all_columns_exist(conn):
    expected = {
        "id",
        "system_id",
        "template_id",
        "instance_label",
        "status",
        "completion_percentage",
        "readiness_checklist_passed",
        "open_decisions_count",
        "template_version_at_creation",
        "created_at",
        "created_by",
        "completed_at",
        "locked_at",
    }
    rows = conn.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = 'document_instance'
        """,
    ).fetchall()
    actual = {r[0] for r in rows}
    missing = expected - actual
    assert not missing, f"Missing columns: {missing}"


def test_sqlalchemy_table_object():
    try:
        from agentia.db.schema.document_instance import document_instance_table  # type: ignore[import]
    except ImportError:
        pytest.skip("agentia.db.schema.document_instance not yet implemented")

    expected = {
        "id",
        "system_id",
        "template_id",
        "instance_label",
        "status",
        "completion_percentage",
        "readiness_checklist_passed",
        "open_decisions_count",
        "template_version_at_creation",
        "created_at",
        "created_by",
        "completed_at",
        "locked_at",
    }
    actual = set(document_instance_table.c.keys())
    assert expected <= actual


def test_status_defaults_to_not_started(conn):
    user_id = _insert_user(
        conn, email="status-user@example.com", display_name="Status User"
    )
    system_id = _insert_design_system(conn, user_id)
    template_id = _insert_template_definition(conn)

    row = conn.execute(
        """
        INSERT INTO document_instance (system_id, template_id, instance_label, template_version_at_creation, created_by)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING status
        """,
        (system_id, template_id, "Instance A", "1.0", user_id),
    ).fetchone()

    assert row[0] == "not_started"


def test_status_constraint_valid_and_invalid(conn):
    user_id = _insert_user(
        conn, email="status-valid@example.com", display_name="Status Valid"
    )
    system_id = _insert_design_system(conn, user_id)
    template_id = _insert_template_definition(conn)

    row = conn.execute(
        """
        INSERT INTO document_instance (system_id, template_id, instance_label, status, template_version_at_creation, created_by)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING status
        """,
        (system_id, template_id, "Instance B", "in_progress", "1.0", user_id),
    ).fetchone()
    assert row[0] == "in_progress"

    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO document_instance (system_id, template_id, instance_label, status, template_version_at_creation, created_by)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (system_id, template_id, "Instance C", "bad_status", "1.0", user_id),
        )


def test_completion_percentage_checks(conn):
    user_id = _insert_user(
        conn, email="completion-user@example.com", display_name="Completion User"
    )
    system_id = _insert_design_system(conn, user_id)
    template_id = _insert_template_definition(conn)

    row = conn.execute(
        """
        INSERT INTO document_instance (system_id, template_id, instance_label, completion_percentage, template_version_at_creation, created_by)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING completion_percentage
        """,
        (system_id, template_id, "Instance D", 25, "1.0", user_id),
    ).fetchone()
    assert row[0] == 25

    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO document_instance (system_id, template_id, instance_label, completion_percentage, template_version_at_creation, created_by)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (system_id, template_id, "Instance E", -1, "1.0", user_id),
        )
    conn.rollback()

    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO document_instance (system_id, template_id, instance_label, completion_percentage, template_version_at_creation, created_by)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (system_id, template_id, "Instance F", 101, "1.0", user_id),
        )
    conn.rollback()


def test_open_decisions_count_check(conn):
    user_id = _insert_user(
        conn, email="open-decisions@example.com", display_name="Open Decisions"
    )
    system_id = _insert_design_system(conn, user_id)
    template_id = _insert_template_definition(conn)

    row = conn.execute(
        """
        INSERT INTO document_instance (system_id, template_id, instance_label, open_decisions_count, template_version_at_creation, created_by)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING open_decisions_count
        """,
        (system_id, template_id, "Instance G", 2, "1.0", user_id),
    ).fetchone()
    assert row[0] == 2

    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            """
            INSERT INTO document_instance (system_id, template_id, instance_label, open_decisions_count, template_version_at_creation, created_by)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (system_id, template_id, "Instance H", -1, "1.0", user_id),
        )


def test_foreign_key_violations(conn):
    user_id = _insert_user(conn, email="fk-user@example.com", display_name="FK User")
    system_id = _insert_design_system(conn, user_id)
    template_id = _insert_template_definition(conn)

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO document_instance (system_id, template_id, instance_label, template_version_at_creation, created_by)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (uuid.uuid4(), template_id, "Instance I", "1.0", user_id),
        )
    conn.rollback()

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO document_instance (system_id, template_id, instance_label, template_version_at_creation, created_by)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (system_id, uuid.uuid4(), "Instance J", "1.0", user_id),
        )
    conn.rollback()

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            """
            INSERT INTO document_instance (system_id, template_id, instance_label, template_version_at_creation, created_by)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (system_id, template_id, "Instance K", "1.0", uuid.uuid4()),
        )
    conn.rollback()


def test_unique_constraint(conn):
    user_id = _insert_user(
        conn, email="unique-user@example.com", display_name="Unique User"
    )
    system_id = _insert_design_system(conn, user_id)
    template_id = _insert_template_definition(conn)

    conn.execute(
        """
        INSERT INTO document_instance (system_id, template_id, instance_label, template_version_at_creation, created_by)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (system_id, template_id, "Unique Instance", "1.0", user_id),
    )

    with pytest.raises(psycopg.errors.UniqueViolation):
        conn.execute(
            """
            INSERT INTO document_instance (system_id, template_id, instance_label, template_version_at_creation, created_by)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (system_id, template_id, "Unique Instance", "1.0", user_id),
        )
