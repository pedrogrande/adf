import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB
from .users import metadata

response_history_table = sa.Table(
    "response_history",
    metadata,
    sa.Column(
        "id",
        UUID(as_uuid=True),
        primary_key=True,
        nullable=False,
        server_default=sa.text("gen_random_uuid()"),
    ),
    sa.Column("response_id", UUID(as_uuid=True), nullable=False),
    sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
    sa.Column("response_text", sa.Text(), nullable=True),
    sa.Column("response_structured", JSONB(), nullable=True),
    sa.Column("changed_by", UUID(as_uuid=True), nullable=False),
    sa.Column(
        "changed_at",
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.text("now()"),
    ),
    sa.Column("change_reason", sa.Text(), nullable=True),
    sa.CheckConstraint("version >= 1", name="response_history_version_check"),
    sa.UniqueConstraint(
        "response_id", "version", name="response_history_response_version_unique"
    ),
    schema="public",
)
