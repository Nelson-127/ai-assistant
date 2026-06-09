"""Memory graph: branches, canvas positions, links

Revision ID: 002
Revises: 001
Create Date: 2026-06-03

"""

import math
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_table(name: str) -> bool:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    return name in insp.get_table_names()


def _memory_columns() -> set[str]:
    if not _has_table("memories"):
        return set()
    bind = op.get_bind()
    insp = sa.inspect(bind)
    return {c["name"] for c in insp.get_columns("memories")}


def upgrade() -> None:
    cols = _memory_columns()
    if _has_table("memories"):
        if "title" not in cols:
            op.add_column("memories", sa.Column("title", sa.String(256), nullable=True))
        if "parent_id" not in cols:
            op.add_column("memories", sa.Column("parent_id", sa.Integer(), nullable=True))
        if "canvas_x" not in cols:
            op.add_column(
                "memories",
                sa.Column("canvas_x", sa.Float(), nullable=False, server_default="0"),
            )
        if "canvas_y" not in cols:
            op.add_column(
                "memories",
                sa.Column("canvas_y", sa.Float(), nullable=False, server_default="0"),
            )

        bind = op.get_bind()
        rows = bind.execute(
            sa.text("SELECT id, memory FROM memories WHERE title IS NULL OR title = ''")
        ).fetchall()
        for row in rows:
            title = (row.memory or "").strip().split("\n", 1)[0][:120]
            if len(title) > 80:
                title = title[:77] + "..."
            bind.execute(
                sa.text("UPDATE memories SET title = :t WHERE id = :id"),
                {"t": title or f"Заметка {row.id}", "id": row.id},
            )

        n = bind.execute(sa.text("SELECT COUNT(*) FROM memories")).scalar() or 0
        for i, row in enumerate(
            bind.execute(sa.text("SELECT id FROM memories ORDER BY id")).fetchall()
        ):
            angle = (2 * math.pi * i) / max(n, 1)
            x = 320 + 220 * math.cos(angle)
            y = 280 + 180 * math.sin(angle)
            bind.execute(
                sa.text(
                    "UPDATE memories SET canvas_x = :x, canvas_y = :y "
                    "WHERE id = :id AND (canvas_x = 0 OR canvas_x IS NULL)"
                ),
                {"x": x, "y": y, "id": row.id},
            )

    if not _has_table("memory_links"):
        op.create_table(
            "memory_links",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
            sa.Column(
                "source_id",
                sa.Integer(),
                sa.ForeignKey("memories.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "target_id",
                sa.Integer(),
                sa.ForeignKey("memories.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("relation", sa.String(32), nullable=False, server_default="related"),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
            sa.UniqueConstraint(
                "source_id", "target_id", "relation", name="uq_memory_link"
            ),
        )
        op.create_index("ix_memory_links_user_id", "memory_links", ["user_id"])


def downgrade() -> None:
    if _has_table("memory_links"):
        op.drop_table("memory_links")
