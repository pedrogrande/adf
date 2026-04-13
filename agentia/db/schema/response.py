"""
SQLAlchemy Core Table definition for the `response` table.
This object is used for query composition only. The authoritative DDL is in
agentia/db/migrations/009_create_response.sql — CHECK constraints and indexes
are expressed there, not here.
"""

import sqlalchemy as sa
from agentia.db.schema.users import metadata

response_table = sa.Table(
    "response",
    metadata,
    sa.Column(
        "id",
        sa.UUID(as_uuid=True),
        nullable=False,
        server_default=sa.text("gen_random_uuid()"),
    ),
    sa.Column("document_id", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("question_id", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("response_text", sa.Text(), nullable=True),
    sa.Column("response_structured", sa.JSON(), nullable=True),
    sa.Column(
        "is_auto_populated",
        sa.Boolean(),
        nullable=False,
        server_default=sa.text("FALSE"),
    ),
    sa.Column("source_response_id", sa.UUID(as_uuid=True), nullable=True),
    sa.Column(
        "current_version", sa.Integer(), nullable=False, server_default=sa.text("1")
    ),
    sa.Column("responded_by", sa.UUID(as_uuid=True), nullable=False),
    sa.Column(
        "responded_at",
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.text("now()"),
    ),
    sa.Column(
        "is_flagged", sa.Boolean(), nullable=False, server_default=sa.text("FALSE")
    ),
    sa.Column("flag_reason", sa.Text(), nullable=True),
    schema="public",
)
