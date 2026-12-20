"""Handlers, driven through a fake bot.

The point of these is the one thing screen tests cannot show: that pressing buttons rewrites
a single message instead of posting new ones, and that the state behind it actually moves.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from press_kit import (
    CHAT_ID,
    FakeBot,
    press,
    round_of,
    seeded_group,
    start_from_buttons,
)

from conftest import NAMES
from padel_tour.bot import handlers
from padel_tour.bot.callbacks import Action, Callback, Screen, plain, points, show, toggle, winner
from padel_tour.db import PROVIDER_TELEGRAM, Tournament
from padel_tour.services import (
    active_tournament,
    add_player,
    create_group,
    link_group,
    list_players,
)

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture(autouse=True)
def _clean_drafts() -> None:
    """Drafts are module-level state; one test must not leak into the next."""
    handlers.drafts.clear(CHAT_ID)
    handlers.pending_score.clear()


@pytest.fixture
def bot() -> FakeBot:
    return FakeBot()


# --------------------------------------------------------------------------- one message


async def test_pressing_buttons_never_posts_a_second_message(
    session: AsyncSession, bot: FakeBot
) -> None:
    """The whole point of the design: one screen, rewritten."""
    await start_from_buttons(session, bot)
    for data in (show(Screen.TABLE), show(Screen.CHART), show(Screen.ROUND)):
        await press(session, bot, data)

    assert bot.sent == []
    assert {edit.message_id for edit in bot.edited} == {1001}


async def test_the_screen_location_is_stored_for_a_restart(
    session: AsyncSession, bot: FakeBot
) -> None:
    group_id = await start_from_buttons(session, bot)
    view = await active_tournament(session, group_id)
    assert view is not None

    row = await session.get(Tournament, view.id)
    assert row is not None
    assert (row.screen_chat_id, row.screen_message_id) == (CHAT_ID, 1001)


# --------------------------------------------------------------------------- setting up


async def test_unticking_a_player_redraws_without_the_tick(
    session: AsyncSession, bot: FakeBot
) -> None:
    """Everyone starts in, so the press that matters is the one taking somebody out."""
    group_id = await seeded_group(session)
    await press(session, bot, show(Screen.ROSTER))
    first = (await list_players(session, group_id))[0]
    assert f"✅ {first.name}" in bot.edited[-1].buttons

    await press(session, bot, toggle(first.id))

    assert f"▫️ {first.name}" in bot.edited[-1].buttons


async def test_the_draw_appears_once_everyone_is_ticked(
    session: AsyncSession, bot: FakeBot
) -> None:
    group_id = await start_from_buttons(session, bot)
    view = await active_tournament(session, group_id)

    assert view is not None
    assert len(view.rounds) == 7
    assert "Жеребьёвка" in bot.edited[-1].text


async def test_settings_survive_between_presses(session: AsyncSession, bot: FakeBot) -> None:
    await seeded_group(session)
    await press(session, bot, show(Screen.ROSTER))

    await press(session, bot, Callback(Action.SETTING, "pts", "32").pack())
    assert "• до 32" in bot.edited[-1].buttons


# --------------------------------------------------------------------------- scoring


async def test_two_taps_record_a_score(session: AsyncSession, bot: FakeBot) -> None:
    group_id = await start_from_buttons(session, bot)

    await press(session, bot, Callback(Action.COURT, "1").pack())
    assert "Кто выиграл" in bot.edited[-1].text

    await press(session, bot, winner("a"))
    assert "Сколько очков" in bot.edited[-1].text

    await press(session, bot, points(17))

    view = await active_tournament(session, group_id)
    assert view is not None
    scored = view.rounds[0].matches[0]
    assert (scored.score_a, scored.score_b) == (17, 7)


async def test_a_draw_skips_the_second_step(session: AsyncSession, bot: FakeBot) -> None:
    group_id = await start_from_buttons(session, bot)

    await press(session, bot, Callback(Action.COURT, "1").pack())
    await press(session, bot, winner("draw"))

    view = await active_tournament(session, group_id)
    assert view is not None
    assert view.rounds[0].matches[0].score_a == 12
    assert view.rounds[0].matches[0].score_b == 12


async def test_cancelling_a_half_entered_score_goes_back(
    session: AsyncSession, bot: FakeBot
) -> None:
    group_id = await start_from_buttons(session, bot)
    await press(session, bot, Callback(Action.COURT, "1").pack())
    await press(session, bot, winner("a"))

    await press(session, bot, plain(Action.CANCEL))

    view = await active_tournament(session, group_id)
    assert view is not None
    assert not view.rounds[0].matches[0].played
    assert "Раунд 1" in bot.edited[-1].text


async def test_a_mexicano_draws_its_next_round_by_itself(
    session: AsyncSession, bot: FakeBot
) -> None:
    """Finishing a round should not need a separate 'next round' tap."""
    group = await create_group(session, "Вторник")
    await link_group(session, group.id, PROVIDER_TELEGRAM, str(CHAT_ID))
    for name in NAMES:
        await add_player(session, group.id, name)

    await press(session, bot, show(Screen.ROSTER))
    await press(session, bot, Callback(Action.SETTING, "fmt", "mexicano").pack())
    await press(session, bot, plain(Action.BEGIN))

    view = await active_tournament(session, group.id)
    assert view is not None
    for match in view.rounds[0].matches:
        await press(session, bot, Callback(Action.COURT, str(match.court)).pack())
        await press(session, bot, winner("a"))
        await press(session, bot, points(15))

    view = await active_tournament(session, group.id)
    assert view is not None
    assert len(view.rounds) == 2
    assert "Раунд 2" in bot.edited[-1].text


# --------------------------------------------------------------------------- one more


async def test_a_played_out_mexicano_offers_another_round(
    session: AsyncSession, bot: FakeBot
) -> None:
    """The fork at the end of the plan, which is where "one more?" actually gets asked."""
    group_id = await seeded_group(session)
    await press(session, bot, show(Screen.ROSTER))
    await press(session, bot, show(Screen.SETUP))
    await press(session, bot, Callback(Action.SETTING, "fmt", "mexicano").pack())
    await press(session, bot, plain(Action.BEGIN))

    view = await active_tournament(session, group_id)
    assert view is not None
    for number in range(1, view.total_rounds + 1):
        for match in (await round_of(session, group_id, number)).matches:
            await press(session, bot, Callback(Action.COURT, str(match.court)).pack())
            await press(session, bot, winner("a"))
            await press(session, bot, points(17))

    assert "➕ Ещё раунд" in bot.edited[-1].buttons
