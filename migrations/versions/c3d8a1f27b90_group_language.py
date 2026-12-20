"""The language the bot speaks in a group's chat

``groups.language``: ``ru`` or ``en``. Nullable, and every existing group stays ``NULL``,
which the bot reads as Russian: they all predate the choice and all speak Russian.

Additive, but the model maps the column, so every read of a group names it: migrate before
deploying (the deploy workflow does, in that order).

Revision ID: c3d8a1f27b90
Revises: b7e2f0c41d55
Create Date: 2026-12-20 20:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c3d8a1f27b90"
down_revision: str | None = "b7e2f0c41d55"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("groups", sa.Column("language", sa.String(length=8), nullable=True))


def downgrade() -> None:
    op.drop_column("groups", "language")
