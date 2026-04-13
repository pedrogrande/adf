"""
SQLAlchemy Core Table definition for the `template_definition` table.

This object is used for query composition only. The authoritative DDL is in
agentia/db/migrations/004_create_template_definition.sql — CHECK constraints and
indexes are expressed there, not here.
"""

import sqlalchemy as sa
from agentia.db.schema.users import metadata

template_definition_table = sa.Table(
    "template_definition",
    metadata,
    sa.Column(
        "id",
        sa.UUID(as_uuid=True),
        nullable=False,
        server_default=sa.text("gen_random_uuid()"),
    ),
    sa.Column("template_type", sa.Text(), nullable=False),
    sa.Column("title", sa.Text(), nullable=False),
    sa.Column("description", sa.Text(), nullable=True),
    sa.Column("version", sa.Text(), nullable=False),
    sa.Column("ordering", sa.Integer(), nullable=False),
    sa.Column(
        "allows_multiple_instances",
        sa.Boolean(),
        nullable=False,
        server_default=sa.text("FALSE"),
    ),
    sa.Column(
        "created_at",
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.text("now()"),
    ),
    sa.Column(
        "updated_at",
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.text("now()"),
    ),
    schema="public",
)
