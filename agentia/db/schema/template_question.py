"""
SQLAlchemy Core Table definition for the `template_question` table.
This object is used for query composition only. The authoritative DDL is in
agentia/db/migrations/007_create_template_question.sql — CHECK constraints and
indexes are expressed there, not here.
"""

import sqlalchemy as sa
from agentia.db.schema.users import metadata

template_question_table = sa.Table(
    "template_question",
    metadata,
    sa.Column(
        "id",
        sa.UUID(as_uuid=True),
        nullable=False,
        server_default=sa.text("gen_random_uuid()"),
    ),
    sa.Column("section_id", sa.UUID(as_uuid=True), nullable=False),
    sa.Column("component_label", sa.Text(), nullable=False),
    sa.Column("question_text", sa.Text(), nullable=False),
    sa.Column("question_order", sa.Integer(), nullable=False),
    sa.Column("response_type", sa.Text(), nullable=False),
    sa.Column(
        "is_required", sa.Boolean(), nullable=False, server_default=sa.text("FALSE")
    ),
    sa.Column(
        "is_readiness_check",
        sa.Boolean(),
        nullable=False,
        server_default=sa.text("FALSE"),
    ),
    sa.Column(
        "is_identity_card_field",
        sa.Boolean(),
        nullable=False,
        server_default=sa.text("FALSE"),
    ),
    sa.Column("guidance_text", sa.Text(), nullable=True),
    sa.Column("cross_ref_source_question_id", sa.UUID(as_uuid=True), nullable=True),
    sa.Column("cross_ref_population_rule", sa.Text(), nullable=True),
    sa.Column("template_version", sa.Text(), nullable=False),
    sa.Column("deprecated_at", sa.DateTime(timezone=True), nullable=True),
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
