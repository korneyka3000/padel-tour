"""Two people pressing the same button at the same moment.

Every write to a tournament is read-modify-write: load the whole tournament, let the engine
decide, write back the difference. Two of those running side by side each decide against a
copy the other is about to make stale. At the end of a round that is not hypothetical — four
courts finish within a minute of each other, and every phone on every court is a writer.

Each test runs the first writer in an open transaction, starts the second while the first is
still uncommitted, then commits the first. That is the interleaving a real race produces,
made deterministic: the second writer must either wait and then see the first one's result,
or it is deciding on stale data.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import pytest

from conftest import americano_config, mexicano_config
from padel_tour.engine import ResultAlreadyRecordedError, RoundIncompleteError
from padel_tour.services import (
    ActiveTournamentExistsError,
    advance_round,
    get_tournament,
    record_score,
    start_tournament,
)

if TYPE_CHECKING:
    import uuid
    from collections.abc import Awaitable, Callable

    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

type Step = Callable[[AsyncSession], Awaitable[object]]

#: Long enough for a second writer that is not blocked to finish its work.
SETTLE_SECONDS = 0.3


async def _race(
    factory: async_sessionmaker[AsyncSession], first: Step, second: Step
) -> BaseException | None:
    """Run ``first`` uncommitted, start ``second`` beside it, commit ``first``.

    Returns whatever ``second`` raised, or ``None`` if it went through.
    """

    async def run_second() -> None:
        async with factory() as other:
            await second(other)
            await other.commit()

    async with factory() as one:
        await first(one)
        racer = asyncio.create_task(run_second())
        await asyncio.sleep(SETTLE_SECONDS)
        await one.commit()

    try:
        await racer
    except Exception as exc:
        return exc
    return None


async def test_the_same_court_scored_twice_keeps_the_first_and_refuses_the_second(
    session: AsyncSession,
    factory: async_sessionmaker[AsyncSession],
    group_id: uuid.UUID,
    eight_players: list[uuid.UUID],
) -> None:
    view = await start_tournament(session, group_id, eight_players, americano_config())
    await session.commit()

    def score(a: int, b: int) -> Step:
        return lambda s: record_score(s, view.id, round_no=1, court=1, score_a=a, score_b=b)

    error = await _race(factory, score(14, 10), score(10, 14))

    assert isinstance(error, ResultAlreadyRecordedError)
    async with factory() as check:
        stored = (await get_tournament(check, view.id)).rounds[0].matches[0]
    assert (stored.score_a, stored.score_b) == (14, 10)


async def test_two_presses_of_next_round_draw_one_round(
    session: AsyncSession,
    factory: async_sessionmaker[AsyncSession],
    group_id: uuid.UUID,
    eight_players: list[uuid.UUID],
) -> None:
    view = await start_tournament(session, group_id, eight_players, mexicano_config())
    for match in view.rounds[0].matches:
        view = await record_score(
            session, view.id, round_no=1, court=match.court, score_a=14, score_b=10
        )
    await session.commit()

    def advance(s: AsyncSession) -> Awaitable[object]:
        return advance_round(s, view.id)

    error = await _race(factory, advance, advance)

    # Not an IntegrityError from the unique round number: the second press must see the
    # round the first one drew, and the engine refuses a round that has not been played.
    assert isinstance(error, RoundIncompleteError)
    async with factory() as check:
        assert len((await get_tournament(check, view.id)).rounds) == 2


async def test_two_starts_in_one_group_leave_one_tournament_running(
    session: AsyncSession,
    factory: async_sessionmaker[AsyncSession],
    group_id: uuid.UUID,
    eight_players: list[uuid.UUID],
) -> None:
    await session.commit()

    def start(s: AsyncSession) -> Awaitable[object]:
        return start_tournament(s, group_id, eight_players, americano_config())

    error = await _race(factory, start, start)

    assert isinstance(error, ActiveTournamentExistsError)


@pytest.mark.parametrize("courts", [(1, 2)])
async def test_different_courts_scored_together_both_land(
    session: AsyncSession,
    factory: async_sessionmaker[AsyncSession],
    group_id: uuid.UUID,
    eight_players: list[uuid.UUID],
    courts: tuple[int, int],
) -> None:
    """The common case, and the one a lock must not break: it waits, it does not refuse."""
    view = await start_tournament(session, group_id, eight_players, americano_config())
    await session.commit()

    def score(court: int) -> Step:
        return lambda s: record_score(s, view.id, round_no=1, court=court, score_a=14, score_b=10)

    error = await _race(factory, score(courts[0]), score(courts[1]))

    assert error is None
    async with factory() as check:
        matches = (await get_tournament(check, view.id)).rounds[0].matches
    assert all(match.played for match in matches)
