"""
SQLAlchemy Core Table definition for the `document_instance` table.
This object is used for query composition only. The authoritative DDL is in
agentia/db/migrations/008_create_document_instance.sql — CHECK constraints and
indexes are expressed there, not here.
"""

import sqlalchemy as sa
from agentia.db.schema.users import metadata


document_instance_table = sa.Table(
    "document_instance",
    metadata,
    sa.Column(
        "id",
        sa.UUID(as_uuid=True),
        nullable=False,
        server_default=sa.text("gen_random_uuid()"),
    ),
    sa.Column("system_id", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("template_id", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("instance_label", sa.Text(), nullable=False),
    sa.Column(
        "status", sa.Text(), nullable=False, server_default=sa.text("'not_started'")
    ),
    sa.Column(
        "completion_percentage",
        sa.Integer(),
        nullable=False,
        server_default=sa.text("0"),
    ),
    sa.Column(
        "readiness_checklist_passed",
        sa.Boolean(),
        nullable=False,
        server_default=sa.text("FALSE"),
    ),
    sa.Column(
        "open_decisions_count",
        sa.Integer(),
        nullable=False,
        server_default=sa.text("0"),
    ),
    sa.Column("template_version_at_creation", sa.Text(), nullable=False),
    sa.Column(
        "created_at",
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.text("now()"),
    ),
    sa.Column("created_by", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    sa.Column("locked_at", sa.DateTime(timezone=True), nullable=True),
    schema="public",
)
