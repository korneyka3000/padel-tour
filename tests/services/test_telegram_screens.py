"""Where a tournament's Telegram messages are: the bot's screen and its chart photo."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from padel_tour.engine import Format, TournamentConfig
from padel_tour.services import add_player, create_group, start_tournament
from padel_tour.services.telegram_screens import (
    ChartSlot,
    chart_on_show,
    chart_slot,
    remember_screen,
    screen_location,
    set_chart_message,
)

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.services import TournamentView

CHAT_ID = -100500


async def a_tournament(session: AsyncSession) -> TournamentView:
    group = await create_group(session, "Вторничный падел")
    players = [(await add_player(session, group.id, name)).id for name in "ABCD"]
    config = TournamentConfig(Format.AMERICANO, points_per_match=24)
    return await start_tournament(session, group.id, players, config, seed=7)


async def test_a_tournament_with_no_screen_has_no_location(session: AsyncSession) -> None:
    view = await a_tournament(session)
    assert await screen_location(session, view.id) is None


async def test_a_remembered_screen_is_found_again(session: AsyncSession) -> None:
    view = await a_tournament(session)
    await remember_screen(session, view.id, CHAT_ID, 1001)
    assert await screen_location(session, view.id) == (CHAT_ID, 1001)


async def test_a_vanished_tournament_has_no_screen_and_no_chart(session: AsyncSession) -> None:
    gone = uuid.uuid7()
    await remember_screen(session, gone, CHAT_ID, 1001)
    await set_chart_message(session, gone, 2002)
    assert await screen_location(session, gone) is None
    assert await chart_slot(session, gone) is None


async def test_the_chart_on_show_is_found_by_group_until_cleared(session: AsyncSession) -> None:
    view = await a_tournament(session)
    assert await chart_slot(session, view.id) == ChartSlot(view.id, None)
    assert await chart_on_show(session, view.group_id) is None

    await set_chart_message(session, view.id, 2002)
    await session.flush()
    assert await chart_on_show(session, view.group_id) == ChartSlot(view.id, 2002)

    await set_chart_message(session, view.id, None)
    await session.flush()
    assert await chart_on_show(session, view.group_id) is None
