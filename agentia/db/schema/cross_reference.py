"""
SQLAlchemy Core Table definition for the `cross_reference` table.

This object is used for query composition only. The authoritative DDL is in
agentia/db/migrations/013_create_cross_reference.sql — CHECK constraints and
indexes are expressed there, not here.
"""

import sqlalchemy as sa
from agentia.db.schema.users import metadata

cross_reference_table = sa.Table(
    "cross_reference",
    metadata,
    sa.Column(
        "id",
        sa.UUID(as_uuid=True),
        nullable=False,
        server_default=sa.text("gen_random_uuid()"),
    ),
    sa.Column("source_document_id", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("source_question_id", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("target_document_id", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("target_question_id", sa.UUID(as_uuid=True), nullable=False),
    sa.Column(
        "reference_type",
        sa.Enum(
            "populates",
            "constrains",
            "validates",
            "informs",
            name="cross_reference_type",
        ),
        nullable=False,
        server_default=sa.text("'informs'"),
    ),
    sa.Column(
        "is_auto_generated",
        sa.Boolean(),
        nullable=False,
        server_default=sa.text("false"),
    ),
    sa.Column(
        "created_at",
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.text("now()"),
    ),
    schema="public",
)
