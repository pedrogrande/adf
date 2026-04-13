"""
SQLAlchemy Core Table definition for the `template_dependency` table.

This object is used for query composition only. The authoritative DDL is in
agentia/db/migrations/005_create_template_dependency.sql — CHECK constraints and
indexes are expressed there, not here.
"""

import sqlalchemy as sa
from agentia.db.schema.users import metadata

template_dependency_table = sa.Table(
    "template_dependency",
    metadata,
    sa.Column(
        "id",
        sa.UUID(as_uuid=True),
        nullable=False,
        server_default=sa.text("gen_random_uuid()"),
    ),
    sa.Column("template_id", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("depends_on_template_id", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("dependency_type", sa.Text(), nullable=False),
    sa.Column("required_section_id", sa.UUID(as_uuid=True), nullable=True),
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
