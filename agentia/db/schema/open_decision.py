"""
SQLAlchemy Core Table definition for the `open_decision` table.
This object is used for query composition only. The authoritative DDL is in
agentia/db/migrations/012_create_open_decision.sql — CHECK constraints and
indexes are expressed there, not here.
"""

import sqlalchemy as sa
from agentia.db.schema.users import metadata

open_decision_table = sa.Table(
    "open_decision",
    metadata,
    sa.Column(
        "id",
        sa.UUID(as_uuid=True),
        nullable=False,
        server_default=sa.text("gen_random_uuid()"),
    ),
    sa.Column("document_id", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("question_id", sa.UUID(as_uuid=True), nullable=True),
    sa.Column("description", sa.Text(), nullable=False),
    sa.Column("impact_if_unresolved", sa.Text(), nullable=True),
    sa.Column("owner_id", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("target_resolution_date", sa.Date(), nullable=True),
    sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'open'")),
    sa.Column("resolution", sa.Text(), nullable=True),
    sa.Column("resolved_by", sa.UUID(as_uuid=True), nullable=True),
    sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
    sa.Column(
        "created_at",
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.text("now()"),
    ),
    schema="public",
)
