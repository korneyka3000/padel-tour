"""Starting, redrawing, extending, advancing and finishing a tournament."""

from __future__ import annotations

import secrets
from typing import TYPE_CHECKING

from padel_tour import repositories
from padel_tour.db import Tournament, TournamentStatus, utc_now
from padel_tour.db.mapper import build_round_row, load_state, sync_state
from padel_tour.engine import (
    Format,
    TournamentConfig,
    create_americano,
    create_mexicano,
    extend,
    finish,
    next_round,
    reroll,
)
from padel_tour.services.errors import (
    ActiveTournamentExistsError,
)
from padel_tour.services.groups import get_group
from padel_tour.services.permissions import require_can_finish, require_member, require_organiser
from padel_tour.services.tournaments.queries import active_tournament, get_tournament
from padel_tour.services.tournaments.rows import (
    entries_for,
    load_row,
    refreshed_view,
    validate_roster,
)

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence
    from datetime import datetime

    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.services.actors import Caller
    from padel_tour.services.views import (
        TournamentView,
    )


_SEED_BITS = 32


async def start_tournament(
    session: AsyncSession,
    group_id: uuid.UUID,
    player_ids: Sequence[uuid.UUID],
    config: TournamentConfig,
    *,
    actor: Caller = None,
    seed: int | None = None,
) -> TournamentView:
    """Draw a new tournament for a group.

    Refuses if the group already has one running: the bot shows one screen per chat, and a
    second live tournament would make that screen ambiguous.
    """
    await get_group(session, group_id)
    await require_member(session, actor, group_id)

    # Check-then-insert: without the group's lock two starts side by side both find nothing
    # running and both draw, leaving the group with two live tournaments and the bot with
    # one screen that cannot say which it means.
    await repositories.lock_group(session, group_id)
    if await active_tournament(session, group_id) is not None:
        raise ActiveTournamentExistsError(
            "this group already has a tournament in progress — finish it first"
        )

    players = await validate_roster(session, group_id, player_ids)
    chosen_seed = seed if seed is not None else secrets.randbits(_SEED_BITS)

    engine_ids = [str(player.id) for player in players]
    state = (
        create_americano(engine_ids, config, chosen_seed)
        if config.format is Format.AMERICANO
        else create_mexicano(engine_ids, config, chosen_seed)
    )

    row = Tournament(
        group_id=group_id,
        format=config.format,
        points_per_match=config.points_per_match,
        pairing_pattern=config.pairing_pattern,
        total_rounds=state.total_rounds,
        seed=chosen_seed,
        status=TournamentStatus.ACTIVE,
        # Whoever starts it runs it, and may hand that over later.
        organiser_account_id=actor.id if actor is not None else None,
    )
    row.entries = entries_for(state)
    row.rounds = [build_round_row(rnd) for rnd in state.rounds]
    await repositories.save(session, row)
    return await get_tournament(session, row.id)


async def reroll_tournament(
    session: AsyncSession,
    tournament_id: uuid.UUID,
    *,
    actor: Caller = None,
    seed: int | None = None,
) -> TournamentView:
    """Redraw before the first result. The engine refuses once play has started."""
    await require_organiser(session, actor, tournament_id)
    row = await load_row(session, tournament_id, for_update=True)
    state = reroll(load_state(row), seed=seed)

    # A reroll replaces the draw wholesale — a new schedule and a new shuffle of the same
    # people — so rounds and entries are rebuilt rather than patched. Both are cleared and
    # flushed first: within one flush SQLAlchemy orders INSERTs before DELETEs, and since a
    # reshuffle is a permutation of values that are themselves unique, the new rows would
    # collide with the old ones still in the table.
    row.rounds.clear()
    row.entries.clear()
    await session.flush()

    row.entries.extend(entries_for(state))
    row.rounds.extend(build_round_row(rnd) for rnd in state.rounds)
    row.seed = state.seed

    return await refreshed_view(session, row)


async def advance_round(
    session: AsyncSession, tournament_id: uuid.UUID, *, actor: Caller = None
) -> TournamentView:
    """Draw the next Mexicano round from the current standing."""
    row = await load_row(session, tournament_id, for_update=True)
    # Wider than organising on purpose: the next round follows from the standing and nobody
    # chooses anything, so whoever enters the last score of a round draws the next one.
    await require_member(session, actor, row.group_id)
    state = next_round(load_state(row))
    sync_state(row, state)
    return await refreshed_view(session, row)


async def extend_tournament(
    session: AsyncSession, tournament_id: uuid.UUID, *, actor: Caller = None
) -> TournamentView:
    """Plan one more round.

    Organiser only. Drawing the next round is open to any member because nobody chooses
    anything — it follows from the standing — but deciding the group plays longer is a
    decision, and it belongs to whoever is running the evening.
    """
    await require_organiser(session, actor, tournament_id)
    row = await load_row(session, tournament_id, for_update=True)
    state = extend(load_state(row))
    row.total_rounds = state.total_rounds
    sync_state(row, state)
    return await refreshed_view(session, row)


async def finish_tournament(
    session: AsyncSession,
    tournament_id: uuid.UUID,
    *,
    actor: Caller = None,
    now: datetime | None = None,
) -> TournamentView:
    """End the tournament wherever it stands. Allowed at any round."""
    await require_can_finish(session, actor, tournament_id, now=now or utc_now())
    row = await load_row(session, tournament_id, for_update=True)
    state = finish(load_state(row))
    sync_state(row, state)
    return await refreshed_view(session, row)
