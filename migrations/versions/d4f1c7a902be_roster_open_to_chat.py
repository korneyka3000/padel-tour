"""Whether the whole chat may edit a group's roster

``groups.roster_open``: off means whoever keeps the roster, on means anybody in the chat.
Every existing group gets off, which is the rule they already live by.

Additive with a server default, so code from before it keeps inserting groups. The model
maps the column, so migrate before deploying (the deploy workflow does, in that order).

Revision ID: d4f1c7a902be
Revises: c3d8a1f27b90
Create Date: 2026-12-22 20:30:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d4f1c7a902be"
down_revision: str | None = "c3d8a1f27b90"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "groups",
        sa.Column("roster_open", sa.Boolean(), server_default=sa.false(), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("groups", "roster_open")
