"""Feedback and where a group came from

Two additions for running the product without meeting its users.

``feedback`` is the channel back: anyone may write, from the bot or from the site, and an
account is attached only when there is one. Indexed on ``created_at`` because the flood guard
counts the last hour on every write, and the inbox reads newest first.

``groups.source`` is the tag on the link a group arrived through. Nullable, and every
existing group stays ``NULL`` — they came before there were tags, which is exactly what
``NULL`` says.

Additive on both counts, but the model maps ``groups.source``, so every read of a group names
it: migrate before deploying (the deploy workflow does, in that order).

Revision ID: b7e2f0c41d55
Revises: a1c4b90f7e28
Create Date: 2026-12-20 12:30:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

import padel_tour.db.models

UtcDateTime = padel_tour.db.models.UtcDateTime

revision: str = "b7e2f0c41d55"
down_revision: str | None = "a1c4b90f7e28"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

INDEX = "ix_feedback_created_at"


def upgrade() -> None:
    op.add_column("groups", sa.Column("source", sa.String(length=32), nullable=True))
    op.create_table(
        "feedback",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("account_id", sa.Uuid(), nullable=True),
        sa.Column("channel", sa.String(length=10), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("contact", sa.String(length=320), nullable=True),
        sa.Column("origin", sa.String(length=300), nullable=True),
        sa.Column(
            "created_at",
            UtcDateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["account_id"], ["accounts.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(INDEX, "feedback", ["created_at"])


def downgrade() -> None:
    op.drop_index(INDEX, table_name="feedback")
    op.drop_table("feedback")
    op.drop_column("groups", "source")
