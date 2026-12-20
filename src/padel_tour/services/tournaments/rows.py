"""Loading, checking and re-reading the rows a tournament write works on."""

from __future__ import annotations

from typing import TYPE_CHECKING

from padel_tour import repositories
from padel_tour.db import Player, Tournament, TournamentPlayer
from padel_tour.db.mapper import load_state, to_uuid
from padel_tour.services.errors import (
    InactivePlayerError,
    PlayerNotInGroupError,
    TournamentNotFoundError,
)
from padel_tour.services.tournaments.shaping import to_view

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.engine import (
        TournamentState,
    )
    from padel_tour.services.views import (
        TournamentView,
    )


async def load_row(
    session: AsyncSession, tournament_id: uuid.UUID, *, for_update: bool = False
) -> Tournament:
    """The tournament, whole. Writers pass ``for_update`` — see the repository for why."""
    row = await repositories.tournament_by_id(session, tournament_id, for_update=for_update)
    if row is None:
        raise TournamentNotFoundError(f"no tournament with id {tournament_id}")
    return row


def entries_for(state: TournamentState) -> list[TournamentPlayer]:
    """Roster rows carrying the draw order the engine settled on."""
    return [
        TournamentPlayer(player_id=to_uuid(player_id), draw_position=position)
        for position, player_id in enumerate(state.draw_order)
    ]


def players_on(row: Tournament, round_no: int, court: int) -> set[uuid.UUID]:
    """The four player ids on one court, for deciding who may score it."""
    for round_row in row.rounds:
        if round_row.number != round_no:
            continue
        for match in round_row.matches:
            if match.court == court:
                return {match.team_a1, match.team_a2, match.team_b1, match.team_b2}
    return set()


async def refreshed_view(session: AsyncSession, row: Tournament) -> TournamentView:
    """Flush pending changes, then build a view from what is now stored.

    The tournament is re-selected with its eager-load options rather than refreshed field by
    field. Rows created during this call — a new Mexicano round, or the entries a reroll
    rebuilt — have nothing loaded behind them, and reaching through to a player's name would
    then attempt lazy IO, which an async session cannot do.
    """
    await session.flush()
    refreshed = await repositories.tournament_by_id(session, row.id, fresh=True)
    if refreshed is None:  # pragma: no cover - it was just flushed
        raise TournamentNotFoundError(f"tournament {row.id} vanished mid-update")
    return to_view(refreshed, load_state(refreshed))


async def validate_roster(
    session: AsyncSession, group_id: uuid.UUID, player_ids: Sequence[uuid.UUID]
) -> list[Player]:
    """Every entered player must exist, be active, and belong to this group."""
    players = list(await repositories.players_by_ids(session, player_ids))
    found = {player.id: player for player in players}

    missing = [pid for pid in player_ids if pid not in found]
    if missing:
        raise PlayerNotInGroupError(f"unknown players: {', '.join(str(pid) for pid in missing)}")

    outsiders = [p.name for p in players if p.group_id != group_id]
    if outsiders:
        raise PlayerNotInGroupError(f"not in this group: {', '.join(sorted(outsiders))}")

    retired = [p.name for p in players if not p.is_active]
    if retired:
        raise InactivePlayerError(f"no longer on the roster: {', '.join(sorted(retired))}")

    return [found[pid] for pid in player_ids]
