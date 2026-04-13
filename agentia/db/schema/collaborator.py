"""
SQLAlchemy Core Table definition for the `collaborator` table.

This object is used for query composition only. The authoritative DDL is in
agentia/db/migrations/015_create_collaborator.sql — CHECK constraints and
indexes are expressed there, not here.
"""

import sqlalchemy as sa
from agentia.db.schema.users import metadata

collaborator_table = sa.Table(
    "collaborator",
    metadata,
    sa.Column(
        "id",
        sa.UUID(as_uuid=True),
        nullable=False,
        server_default=sa.text("gen_random_uuid()"),
    ),
    sa.Column("system_id", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("user_id", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("role", sa.Text(), nullable=False),
    sa.Column("granted_by", sa.UUID(as_uuid=True), nullable=False),
    sa.Column(
        "granted_at",
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.text("now()"),
    ),
    sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    schema="public",
)
