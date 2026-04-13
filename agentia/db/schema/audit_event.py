"""
SQLAlchemy Core Table definition for the `audit_event` table.
This object is used for query composition only. The authoritative DDL is in
agentia/db/migrations/016_create_audit_event.sql — CHECK constraints and indexes
are expressed there, not here.
"""

import sqlalchemy as sa
from agentia.db.schema.users import metadata

audit_event_table = sa.Table(
    "audit_event",
    metadata,
    sa.Column(
        "id",
        sa.UUID(as_uuid=True),
        nullable=False,
        server_default=sa.text("gen_random_uuid()"),
    ),
    sa.Column("event_type", sa.Text(), nullable=False),
    sa.Column("resource_type", sa.Text(), nullable=True),
    sa.Column("resource_id", sa.UUID(as_uuid=True), nullable=True),
    sa.Column("performed_by", sa.UUID(as_uuid=True), nullable=True),
    sa.Column(
        "performed_at",
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.text("now()"),
    ),
    sa.Column("details", sa.JSON(), nullable=True),
    schema="public",
)
