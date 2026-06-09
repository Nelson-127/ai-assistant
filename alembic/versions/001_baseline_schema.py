"""Baseline Lewis schema and memory columns

Revision ID: 001
Revises:
Create Date: 2026-06-03

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_table(name: str) -> bool:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    return name in insp.get_table_names()


def _memory_has_column(column: str) -> bool:
    if not _has_table("memories"):
        return False
    bind = op.get_bind()
    insp = sa.inspect(bind)
    return column in {c["name"] for c in insp.get_columns("memories")}


def upgrade() -> None:
    if not _has_table("users"):
        op.create_table(
            "users",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("username", sa.String(64), nullable=False),
            sa.Column("display_name", sa.String(128), nullable=False),
            sa.Column("password_hash", sa.String(255), nullable=False),
            sa.Column("role", sa.String(16), nullable=False, server_default="user"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        )
        op.create_index("ix_users_username", "users", ["username"], unique=True)

    if not _has_table("conversations"):
        op.create_table(
            "conversations",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("user_message", sa.Text(), nullable=False),
            sa.Column("assistant_message", sa.Text(), nullable=False),
            sa.Column("model", sa.String(64), server_default="qwen3:4b"),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        )

    if not _has_table("memories"):
        op.create_table(
            "memories",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("memory", sa.Text(), nullable=False),
            sa.Column("category", sa.String(32), nullable=False, server_default="fact"),
            sa.Column("source", sa.String(32), nullable=False, server_default="manual"),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now()),
        )
        op.create_index("ix_memories_user_id", "memories", ["user_id"])
    else:
        if not _memory_has_column("category"):
            with op.batch_alter_table("memories") as batch:
                batch.add_column(
                    sa.Column(
                        "category",
                        sa.String(32),
                        nullable=False,
                        server_default="fact",
                    )
                )
        if not _memory_has_column("source"):
            with op.batch_alter_table("memories") as batch:
                batch.add_column(
                    sa.Column(
                        "source",
                        sa.String(32),
                        nullable=False,
                        server_default="manual",
                    )
                )
        if not _memory_has_column("updated_at"):
            with op.batch_alter_table("memories") as batch:
                batch.add_column(
                    sa.Column(
                        "updated_at",
                        sa.DateTime(),
                        server_default=sa.func.now(),
                    )
                )

    if not _has_table("chat_rooms"):
        op.create_table(
            "chat_rooms",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("name", sa.String(128), nullable=True),
            sa.Column("is_group", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        )

    if not _has_table("chat_members"):
        op.create_table(
            "chat_members",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("room_id", sa.Integer(), sa.ForeignKey("chat_rooms.id"), nullable=False),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("joined_at", sa.DateTime(), server_default=sa.func.now()),
            sa.UniqueConstraint("room_id", "user_id", name="uq_room_user"),
        )

    if not _has_table("chat_messages"):
        op.create_table(
            "chat_messages",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("room_id", sa.Integer(), sa.ForeignKey("chat_rooms.id"), nullable=False),
            sa.Column("sender_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("body", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        )
        op.create_index("ix_chat_messages_room_id", "chat_messages", ["room_id"])

    if not _has_table("api_keys"):
        op.create_table(
            "api_keys",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("name", sa.String(128), nullable=False),
            sa.Column("key_prefix", sa.String(16), nullable=False),
            sa.Column("key_hash", sa.String(255), nullable=False),
            sa.Column("scopes", sa.String(255), nullable=False, server_default="chat,ai"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("last_used_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        )
        op.create_index("ix_api_keys_key_prefix", "api_keys", ["key_prefix"])


def downgrade() -> None:
    pass
