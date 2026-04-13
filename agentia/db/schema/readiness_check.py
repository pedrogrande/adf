"""
SQLAlchemy Core Table definition for the `readiness_check` table.
This object is used for query composition only. The authoritative DDL is in
agentia/db/migrations/011_create_readiness_check.sql — CHECK constraints and
indexes are expressed there, not here.
"""

import sqlalchemy as sa
from agentia.db.schema.users import metadata

readiness_check_table = sa.Table(
    "readiness_check",
    metadata,
    sa.Column(
        "id",
        sa.UUID(as_uuid=True),
        nullable=False,
        server_default=sa.text("gen_random_uuid()"),
    ),
    sa.Column("document_id", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("question_id", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'unchecked'")),
    sa.Column("notes", sa.Text(), nullable=True),
    sa.Column("checked_by", sa.UUID(as_uuid=True), nullable=True),
    sa.Column("checked_at", sa.DateTime(timezone=True), nullable=True),
    schema="public",
)
