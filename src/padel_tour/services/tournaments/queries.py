"""Reading tournaments back: one in full, or a list of archive lines."""

from __future__ import annotations

from typing import TYPE_CHECKING

from padel_tour import repositories
from padel_tour.db.mapper import load_state
from padel_tour.services.groups import get_group
from padel_tour.services.tournaments.rows import load_row
from padel_tour.services.tournaments.shaping import to_summary, to_view

if TYPE_CHECKING:
    import uuid

    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.db import Account
    from padel_tour.services.views import (
        TournamentSummary,
        TournamentView,
    )


async def active_tournament(session: AsyncSession, group_id: uuid.UUID) -> TournamentView | None:
    """The group's tournament in progress, if one is running."""
    row = await repositories.active_tournament_row(session, group_id)
    return None if row is None else to_view(row, load_state(row))


async def get_tournament(session: AsyncSession, tournament_id: uuid.UUID) -> TournamentView:
    """Read a tournament back in full."""
    row = await load_row(session, tournament_id)
    return to_view(row, load_state(row))


async def list_tournaments(
    session: AsyncSession, group_id: uuid.UUID, *, limit: int = 20, offset: int = 0
) -> list[TournamentSummary]:
    """A group's tournaments, newest first.

    Summaries are built from the same loaded rows as a full view, because naming the winner
    means ranking the players, and ranking means running the engine's tie-break cascade.
    Cheap at group scale, and it guarantees the archive agrees with the detail page.
    """
    await get_group(session, group_id)
    rows = await repositories.tournaments_of_group(session, group_id, limit=limit, offset=offset)
    return [to_summary(row) for row in rows]


async def my_tournaments(
    session: AsyncSession, account: Account, *, limit: int = 20, offset: int = 0
) -> list[TournamentSummary]:
    """Everything one person has played, newest first, across every group they play in.

    A group's archive answers "what has this group played"; nothing answered "what have I
    played", and a person in two groups had to visit both and read past everyone else.

    Group names come from one extra query for the whole page rather than a relationship on
    each row: a list that spans groups needs to say which, and loading a group per tournament
    to print one word is the N+1 this repository layer exists to avoid.
    """
    rows = await repositories.tournaments_of_account(
        session, account.id, limit=limit, offset=offset
    )
    names = await repositories.group_names(session, {row.group_id for row in rows})
    return [
        to_summary(row, for_account=account.id, group_name=names.get(row.group_id)) for row in rows
    ]


async def player_history(session: AsyncSession, player_id: uuid.UUID) -> list[TournamentSummary]:
    """Every tournament a player took part in, newest first."""
    rows = await repositories.tournaments_of_player(session, player_id)
    return [to_summary(row) for row in rows]


async def count_tournaments(session: AsyncSession, group_id: uuid.UUID) -> int:
    """How many tournaments a group has run. For paging the archive."""
    return await repositories.count_tournaments_of(session, group_id)
