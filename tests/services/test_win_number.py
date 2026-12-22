"""Which win a tournament is for its winner. Counted from the tournaments, never stored."""

from __future__ import annotations

from typing import TYPE_CHECKING

from padel_tour.engine import Format, TournamentConfig
from padel_tour.services import (
    add_player,
    create_group,
    finish_tournament,
    record_score,
    start_tournament,
    win_number,
)

if TYPE_CHECKING:
    import uuid

    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.services import TournamentView

NAMES = ("Аня", "Боря", "Вика", "Гриша")


async def roster(session: AsyncSession) -> tuple[uuid.UUID, dict[str, uuid.UUID]]:
    group = await create_group(session, "Вторничный падел")
    return group.id, {name: (await add_player(session, group.id, name)).id for name in NAMES}


async def won_by(
    session: AsyncSession, group_id: uuid.UUID, players: dict[str, uuid.UUID], winner: str
) -> TournamentView:
    """An Americano in which one player takes every match and so comes first."""
    view = await start_tournament(
        session, group_id, list(players.values()), TournamentConfig(Format.AMERICANO, 24), seed=7
    )
    for rnd in view.rounds:
        for match in rnd.matches:
            ahead = winner in match.team_a
            view = await record_score(
                session,
                view.id,
                round_no=rnd.number,
                court=match.court,
                score_a=20 if ahead else 4,
                score_b=4 if ahead else 20,
            )
    assert view.standings[0].name == winner
    # Creation time is the transaction's, and two real tournaments never share one.
    await session.commit()
    return view


async def test_wins_are_numbered_per_player(session: AsyncSession) -> None:
    group_id, players = await roster(session)
    first = await won_by(session, group_id, players, "Аня")
    other = await won_by(session, group_id, players, "Боря")
    second = await won_by(session, group_id, players, "Аня")

    assert await win_number(session, second) == 2
    assert await win_number(session, other) == 1
    # Asked again later, the first is still the first.
    assert await win_number(session, first) == 1


async def test_a_tournament_nobody_played_is_nobodys_win(session: AsyncSession) -> None:
    group_id, players = await roster(session)
    for seed in range(4):
        empty = await start_tournament(
            session,
            group_id,
            list(players.values()),
            TournamentConfig(Format.AMERICANO, 24),
            seed=seed,
        )
        await finish_tournament(session, empty.id)

    view = await won_by(session, group_id, players, "Аня")

    assert await win_number(session, view) == 1
