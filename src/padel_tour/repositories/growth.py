"""Queries behind the growth numbers and the feedback inbox.

The funnel reads two narrow projections — groups and tournaments, a few columns each — and
does the arithmetic in Python. At hundreds of groups that is one round trip each and a few
kilobytes; doing the cohort maths in SQL would be faster at a scale this product has not
reached, and much harder to read and test while it has not.
"""

from __future__ import annotations

from datetime import datetime  # noqa: TC003 - NamedTuple fields are read at runtime
from typing import TYPE_CHECKING, NamedTuple

from sqlalchemy import func, select

from padel_tour.db import Account, Feedback, Group, Tournament

if TYPE_CHECKING:
    import uuid

    from sqlalchemy.ext.asyncio import AsyncSession


#: Any number, as long as nothing else in this database takes an advisory lock on it.
_GUEST_STARTS = 5_705_701


class GroupRow(NamedTuple):
    id: uuid.UUID
    created_at: datetime
    source: str | None


class TournamentRow(NamedTuple):
    group_id: uuid.UUID
    created_at: datetime
    finished_at: datetime | None


async def group_rows(session: AsyncSession) -> list[GroupRow]:
    result = await session.execute(select(Group.id, Group.created_at, Group.source))
    return [GroupRow(*row) for row in result.all()]


async def tournament_rows(session: AsyncSession) -> list[TournamentRow]:
    result = await session.execute(
        select(Tournament.group_id, Tournament.created_at, Tournament.finished_at).order_by(
            Tournament.created_at
        )
    )
    return [TournamentRow(*row) for row in result.all()]


async def count_groups_since(
    session: AsyncSession,
    since: datetime,
    *,
    source_prefix: str = "",
    owner_id: uuid.UUID | None = None,
) -> int:
    """Groups made since then, narrowed to one kind of tag or to one owner."""
    query = select(func.count(Group.id)).where(Group.created_at >= since)
    if source_prefix:
        query = query.where(Group.source.startswith(source_prefix, autoescape=True))
    if owner_id is not None:
        query = query.where(Group.owner_account_id == owner_id)
    return int(await session.scalar(query) or 0)


async def lock_guest_starts(session: AsyncSession) -> None:
    """Make strangers starting a tournament queue up until the end of the transaction.

    Their hourly limit is count-then-insert with no row to lock: a burst of parallel
    requests would each count the same number and all pass.
    """
    await session.execute(select(func.pg_advisory_xact_lock(_GUEST_STARTS)))


async def count_feedback_since(
    session: AsyncSession, since: datetime, *, account_id: uuid.UUID | None
) -> int:
    """How much one account wrote since then — or, for ``None``, every stranger together."""
    author = (
        Feedback.account_id.is_(None) if account_id is None else Feedback.account_id == account_id
    )
    query = select(func.count(Feedback.id)).where(Feedback.created_at >= since, author)
    return int(await session.scalar(query) or 0)


async def recent_feedback(
    session: AsyncSession, *, limit: int, offset: int
) -> list[tuple[Feedback, str | None]]:
    """Newest first, each with the display name of whoever wrote it, if anyone."""
    result = await session.execute(
        select(Feedback, Account.display_name)
        .outerjoin(Account, Account.id == Feedback.account_id)
        .order_by(Feedback.created_at.desc(), Feedback.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return [(row[0], row[1]) for row in result.all()]
