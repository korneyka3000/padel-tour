"""Deleting groups and tournaments, after saying what goes with them, and reassigning owners."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from padel_tour import repositories
from padel_tour.services.errors import (
    ForbiddenError,
    GroupNotFoundError,
    TournamentNotFoundError,
)
from padel_tour.services.views import View

if TYPE_CHECKING:
    import uuid

    from sqlalchemy.ext.asyncio import AsyncSession


logger = logging.getLogger(__name__)


class Doomed(View):
    """What a delete would take with it. Answered before the delete, never after."""

    name: str
    players: int = 0
    tournaments: int = 0


async def group_impact(session: AsyncSession, group_id: uuid.UUID) -> Doomed:
    """What deleting this group would destroy."""
    group = await repositories.group_by_id(session, group_id)
    if group is None:
        raise GroupNotFoundError(f"no group with id {group_id}")
    players, tournaments = await repositories.counts_under(session, group_id)
    return Doomed(name=group.name, players=players, tournaments=tournaments)


async def delete_group(session: AsyncSession, group_id: uuid.UUID) -> Doomed:
    """Delete a group and everything under it. Answers what it took."""
    doomed = await group_impact(session, group_id)
    group = await repositories.group_by_id(session, group_id)
    if group is None:  # pragma: no cover - checked a line ago
        raise GroupNotFoundError(f"no group with id {group_id}")
    await repositories.drop_group(session, group)
    logger.warning(
        "admin deleted group %s (%s) with %d players and %d tournaments",
        group_id,
        doomed.name,
        doomed.players,
        doomed.tournaments,
    )
    return doomed


async def delete_tournament(session: AsyncSession, tournament_id: uuid.UUID) -> None:
    """Delete one tournament with its rounds and results. The group is left alone."""
    row = await repositories.tournament_row(session, tournament_id)
    if row is None:
        raise TournamentNotFoundError(f"no tournament with id {tournament_id}")
    await repositories.drop_tournament(session, row)
    logger.warning("admin deleted tournament %s", tournament_id)


async def set_owner(
    session: AsyncSession, group_id: uuid.UUID, account_id: uuid.UUID | None
) -> None:
    """Hand a group to somebody, or to nobody.

    ``None`` is a real choice, not a clearing: a group with no owner is the shape a chat
    makes, and the service layer reads it as "open to whoever is in it" rather than as
    "locked". Handing one back to nobody is how a group stuck behind a departed owner gets
    unstuck.
    """
    group = await repositories.group_by_id(session, group_id)
    if group is None:
        raise GroupNotFoundError(f"no group with id {group_id}")
    if account_id is not None and await repositories.account_by_id(session, account_id) is None:
        raise ForbiddenError("no such account")
    group.owner_account_id = account_id
    await session.flush()
    logger.warning("admin set owner of group %s to %s", group_id, account_id)
