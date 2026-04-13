"""
SQLAlchemy Core Table definition for the `users` table.

This object is used for query composition only. The authoritative DDL is in
agentia/db/migrations/001_create_users.sql — CHECK constraints and partial
indexes are expressed there, not here.
"""

import sqlalchemy as sa

metadata = sa.MetaData()

users_table = sa.Table(
    "users",
    metadata,
    sa.Column(
        "id",
        sa.UUID(as_uuid=True),
        nullable=False,
        server_default=sa.text("gen_random_uuid()"),
    ),
    sa.Column("email", sa.Text(), nullable=False),
    sa.Column("display_name", sa.Text(), nullable=False),
    sa.Column("hashed_password", sa.Text(), nullable=True),
    sa.Column("auth_provider", sa.Text(), nullable=True),
    sa.Column("auth_provider_id", sa.Text(), nullable=True),
    sa.Column(
        "is_active", sa.Boolean(), nullable=False, server_default=sa.text("TRUE")
    ),
    sa.Column("deactivated_at", sa.DateTime(timezone=True), nullable=True),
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
    sa.Column("last_active_at", sa.DateTime(timezone=True), nullable=True),
    schema="public",
)
