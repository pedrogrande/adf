"""
SQLAlchemy Core Table definition for the `generated_document` table.
This object is used for query composition only. The authoritative DDL is in
agentia/db/migrations/014_create_generated_document.sql — CHECK constraints and
indexes are expressed there, not here.
"""

import sqlalchemy as sa
from agentia.db.schema.users import metadata


generated_document_table = sa.Table(
    "generated_document",
    metadata,
    sa.Column(
        "id",
        sa.UUID(as_uuid=True),
        nullable=False,
        server_default=sa.text("gen_random_uuid()"),
    ),
    sa.Column("document_id", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("format", sa.Text(), nullable=False),
    sa.Column("content", sa.Text(), nullable=False),
    sa.Column("content_hash", sa.Text(), nullable=False),
    sa.Column("completeness_at_generation", sa.Integer(), nullable=False),
    sa.Column(
        "generated_at",
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.text("now()"),
    ),
    sa.Column("generated_by", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
    sa.Column(
        "is_current", sa.Boolean(), nullable=False, server_default=sa.text("TRUE")
    ),
    schema="public",
)
