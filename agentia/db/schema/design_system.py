"""
SQLAlchemy Core Table definition for the `design_system` table.

This object is used for query composition only. The authoritative DDL is in
agentia/db/migrations/002_create_design_system.sql — CHECK constraints and
indexes are expressed there, not here.
"""

import sqlalchemy as sa
from agentia.db.schema.users import metadata

design_system_table = sa.Table(
    "design_system",
    metadata,
    sa.Column(
        "id",
        sa.UUID(as_uuid=True),
        nullable=False,
        server_default=sa.text("gen_random_uuid()"),
    ),
    sa.Column("owner_id", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("name", sa.Text(), nullable=False),
    sa.Column("description", sa.Text(), nullable=True),
    sa.Column(
        "status",
        sa.Text(),
        nullable=False,
        server_default=sa.text("'draft'"),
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
