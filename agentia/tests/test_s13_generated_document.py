"""
Tests for S13: `generated_document` table schema.

Run with:
  pytest agentia/tests/test_s13_generated_document.py -v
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
        (owner_id, "S13 Design System"),
    ).fetchone()
    return row[0]


def _insert_template_definition(conn):
    row = conn.execute(
        """
        INSERT INTO template_definition (template_type, title, version, ordering)
        VALUES (%s, %s, %s, %s)
        RETURNING id
        """,
        ("design", "S13 Template", "1.0", 1),
    ).fetchone()
    return row[0]


def _insert_template_section(conn, template_id):
    row = conn.execute(
        """
        INSERT INTO template_section (template_id, section_number, section_title, ordering, section_role)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
        """,
        (template_id, "1", "S13 Section", 1, "standard"),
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
        (section_id, component_label, "S13 Q", question_order, "long_text", "1.0"),
    ).fetchone()
    return row[0]


def _insert_document_instance(
    conn,
    system_id,
    template_id,
    created_by,
    instance_label="S13 Doc",
    status="complete",
):
    row = conn.execute(
        """
        INSERT INTO document_instance (system_id, template_id, instance_label, template_version_at_creation, created_by, status)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id
        """,
        (system_id, template_id, instance_label, "1.0", created_by, status),
    ).fetchone()
    return row[0]


def _insert_generated_document(
    conn,
    document_id,
    generated_by,
    format_="markdown",
    content="abc",
    content_hash="hash",
    completeness_at_generation=100,
    version=1,
    is_current=True,
):
    row = conn.execute(
        """
        INSERT INTO generated_document
        (document_id, format, content, content_hash, completeness_at_generation, generated_by, version, is_current)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id, generated_at
        """,
        (
            document_id,
            format_,
            content,
            content_hash,
            completeness_at_generation,
            generated_by,
            version,
            is_current,
        ),
    ).fetchone()
    return row


def _setup_fixture(conn):
    user_id = _insert_user(conn)
    system_id = _insert_design_system(conn, user_id)
    template_id = _insert_template_definition(conn)
    section_id = _insert_template_section(conn, template_id)
    _insert_template_question(conn, section_id)
    document_id = _insert_document_instance(conn, system_id, template_id, user_id)
    return user_id, system_id, template_id, section_id, document_id


def test_table_exists(conn):
    result = conn.execute("SELECT to_regclass('public.generated_document')").fetchone()
    assert result is not None
    assert result[0] in ("public.generated_document", "generated_document")


def test_column_presence(conn):
    expected = {
        "id",
        "document_id",
        "format",
        "content",
        "content_hash",
        "completeness_at_generation",
        "generated_at",
        "generated_by",
        "version",
        "is_current",
    }
    rows = conn.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'generated_document'
        """,
    ).fetchall()
    actual = {r[0] for r in rows}
    missing = expected - actual
    assert not missing, f"Missing columns: {missing}"


def test_sqlalchemy_table_object():
    try:
        from agentia.db.schema.generated_document import generated_document_table  # type: ignore[import]
    except ImportError:
        pytest.skip("agentia.db.schema.generated_document not yet implemented")

    expected = {
        "id",
        "document_id",
        "format",
        "content",
        "content_hash",
        "completeness_at_generation",
        "generated_at",
        "generated_by",
        "version",
        "is_current",
    }
    actual = set(generated_document_table.c.keys())
    assert expected <= actual


def test_insert_and_defaults(conn):
    user_id, _, _, _, document_id = _setup_fixture(conn)
    inserted_id, generated_at = _insert_generated_document(conn, document_id, user_id)
    assert inserted_id is not None
    assert generated_at is not None


def test_format_enum_constraint(conn):
    user_id, _, _, _, document_id = _setup_fixture(conn)
    for fmt in ["markdown", "pdf", "docx"]:
        _insert_generated_document(
            conn, document_id, user_id, format_=fmt, content_hash=f"h-{fmt}"
        )

    with pytest.raises(
        (psycopg.errors.CheckViolation, psycopg.errors.InvalidTextRepresentation)
    ):
        _insert_generated_document(conn, document_id, user_id, format_="bad-format")


def test_completeness_range_constraints(conn):
    user_id, _, _, _, document_id = _setup_fixture(conn)
    _insert_generated_document(
        conn,
        document_id,
        user_id,
        completeness_at_generation=0,
        version=1,
        is_current=True,
    )
    _insert_generated_document(
        conn,
        document_id,
        user_id,
        completeness_at_generation=100,
        version=2,
        is_current=False,
    )

    conn.execute("SAVEPOINT completeness_sp1")
    with pytest.raises(psycopg.errors.CheckViolation):
        _insert_generated_document(
            conn, document_id, user_id, completeness_at_generation=-1, version=3
        )
    conn.execute("ROLLBACK TO SAVEPOINT completeness_sp1")

    conn.execute("SAVEPOINT completeness_sp2")
    with pytest.raises(psycopg.errors.CheckViolation):
        _insert_generated_document(
            conn, document_id, user_id, completeness_at_generation=101, version=4
        )
    conn.execute("ROLLBACK TO SAVEPOINT completeness_sp2")


def test_version_constraint(conn):
    user_id, _, _, _, document_id = _setup_fixture(conn)
    _insert_generated_document(conn, document_id, user_id, version=1, content_hash="h1")

    with pytest.raises(psycopg.errors.CheckViolation):
        _insert_generated_document(
            conn, document_id, user_id, version=0, content_hash="h0"
        )


def test_content_hash_not_blank(conn):
    user_id, _, _, _, document_id = _setup_fixture(conn)
    with pytest.raises(psycopg.errors.CheckViolation):
        _insert_generated_document(conn, document_id, user_id, content_hash="")


def test_unique_current_per_document_format(conn):
    user_id, _, _, _, document_id = _setup_fixture(conn)
    _insert_generated_document(
        conn,
        document_id,
        user_id,
        format_="markdown",
        version=1,
        content_hash="h1",
        is_current=True,
    )

    conn.execute("SAVEPOINT unique_current_sp")
    with pytest.raises(psycopg.errors.UniqueViolation):
        _insert_generated_document(
            conn,
            document_id,
            user_id,
            format_="markdown",
            version=2,
            content_hash="h2",
            is_current=True,
        )
    conn.execute("ROLLBACK TO SAVEPOINT unique_current_sp")

    _insert_generated_document(
        conn,
        document_id,
        user_id,
        format_="markdown",
        version=2,
        content_hash="h2",
        is_current=False,
    )


def test_document_format_version_unique(conn):
    user_id, _, _, _, document_id = _setup_fixture(conn)
    _insert_generated_document(
        conn, document_id, user_id, format_="pdf", version=1, content_hash="h1"
    )

    with pytest.raises(psycopg.errors.UniqueViolation):
        _insert_generated_document(
            conn, document_id, user_id, format_="pdf", version=1, content_hash="h1b"
        )


def test_foreign_key_constraints(conn):
    user_id, _, _, _, document_id = _setup_fixture(conn)
    _insert_generated_document(
        conn, document_id, user_id, content_hash="h1", version=1, is_current=True
    )

    conn.execute("SAVEPOINT fk_sp1")
    # Non-existent document_id triggers status-check raise (document not found in allowed statuses)
    with pytest.raises(psycopg.errors.RaiseException):
        _insert_generated_document(
            conn, uuid.uuid4(), user_id, content_hash="h2", version=2, is_current=False
        )
    conn.execute("ROLLBACK TO SAVEPOINT fk_sp1")

    conn.execute("SAVEPOINT fk_sp2")
    # Existing document_id but invalid generated_by should throw FK violation
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        _insert_generated_document(
            conn,
            document_id,
            uuid.uuid4(),
            content_hash="h2",
            version=2,
            is_current=False,
        )
    conn.execute("ROLLBACK TO SAVEPOINT fk_sp2")


def test_document_status_enforced(conn):
    user_id, system_id, template_id, _, document_id = _setup_fixture(conn)
    # Insert an in-progress document to ensure the status trigger rejects.
    bad_document_id = _insert_document_instance(
        conn,
        system_id,
        template_id,
        user_id,
        instance_label="S13 Doc InProgress",
        status="in_progress",
    )

    conn.execute("SAVEPOINT status_sp")
    with pytest.raises(psycopg.errors.RaiseException):
        _insert_generated_document(
            conn, bad_document_id, user_id, content_hash="h-status"
        )
    conn.execute("ROLLBACK TO SAVEPOINT status_sp")
