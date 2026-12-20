"""Entering and correcting match scores."""

from __future__ import annotations

from typing import TYPE_CHECKING

from padel_tour.db.mapper import load_state, sync_state
from padel_tour.engine import (
    amend_result,
    record_result,
)
from padel_tour.services.permissions import require_can_score
from padel_tour.services.tournaments.rows import load_row, players_on, refreshed_view

if TYPE_CHECKING:
    import uuid

    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.db import Account
    from padel_tour.services.views import (
        TournamentView,
    )


async def record_score(
    session: AsyncSession,
    tournament_id: uuid.UUID,
    *,
    round_no: int,
    court: int,
    score_a: int,
    score_b: int,
    actor: Account | None = None,
) -> TournamentView:
    """Score a match that has not been scored yet."""
    row = await load_row(session, tournament_id, for_update=True)
    await require_can_score(session, actor, tournament_id, players_on(row, round_no, court))
    state = record_result(load_state(row), round_no, court, score_a, score_b)
    sync_state(row, state)
    return await refreshed_view(session, row)


async def amend_score(
    session: AsyncSession,
    tournament_id: uuid.UUID,
    *,
    round_no: int,
    court: int,
    score_a: int,
    score_b: int,
    actor: Account | None = None,
) -> TournamentView:
    """Correct a score entered wrong. Standings and the chart recompute from it."""
    row = await load_row(session, tournament_id, for_update=True)
    await require_can_score(session, actor, tournament_id, players_on(row, round_no, court))
    state = amend_result(load_state(row), round_no, court, score_a, score_b)
    sync_state(row, state)
    return await refreshed_view(session, row)
