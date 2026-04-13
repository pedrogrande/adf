"""
SQLAlchemy Core Table definition for the `template_section` table.
This object is used for query composition only. The authoritative DDL is in
agentia/db/migrations/006_create_template_section.sql — CHECK constraints and
indexes are expressed there, not here.
"""

import sqlalchemy as sa
from agentia.db.schema.users import metadata

template_section_table = sa.Table(
    "template_section",
    metadata,
    sa.Column(
        "id",
        sa.UUID(as_uuid=True),
        nullable=False,
        server_default=sa.text("gen_random_uuid()"),
    ),
    sa.Column("template_id", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("section_number", sa.Text(), nullable=False),
    sa.Column("section_title", sa.Text(), nullable=False),
    sa.Column("section_description", sa.Text(), nullable=True),
    sa.Column("ordering", sa.Integer(), nullable=False),
    sa.Column("section_role", sa.Text(), nullable=False),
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
