"""Button presses through the real entry point, ``on_press``.

``test_handlers.py`` drives the dispatcher directly, which skips what ``on_press`` itself
decides: turning a refusal into an alert and putting the screen back, the chart that is a
photo rather than a screen, and the card posted once when a tournament ends.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

import pytest
from aiogram.types import Chat, Message
from fakes import CHAT_ID, ORGANISER, FakeBot, FakeQuery, FakeUser, query

from conftest import NAMES
from padel_tour.bot import handlers
from padel_tour.bot.callbacks import Action, Screen, court, plain, points, setting, show, winner
from padel_tour.db import PROVIDER_TELEGRAM
from padel_tour.services import (
    active_tournament,
    add_player,
    create_group,
    group_for_link,
    link_group,
)

if TYPE_CHECKING:
    import uuid

    from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture(autouse=True)
def _clean_state() -> None:
    handlers.drafts.clear(CHAT_ID)
    handlers.pending_score.clear()


@pytest.fixture
def bot() -> FakeBot:
    return FakeBot()


async def press(
    session: AsyncSession, bot: FakeBot, data: str, *, user_id: int = ORGANISER
) -> FakeQuery:
    pressed = query(data, user_id=user_id)
    await handlers.on_press(pressed.as_query(), session, bot.as_bot())
    return pressed


async def seeded_group(session: AsyncSession) -> uuid.UUID:
    group = await create_group(session, "Вторничный падел")
    await link_group(session, group.id, PROVIDER_TELEGRAM, str(CHAT_ID))
    for name in NAMES:
        await add_player(session, group.id, name)
    return group.id


async def started(session: AsyncSession, bot: FakeBot) -> uuid.UUID:
    group_id = await seeded_group(session)
    for data in (show(Screen.ROSTER), show(Screen.SETUP), plain(Action.BEGIN)):
        await press(session, bot, data)
    return group_id


async def score_first_court(session: AsyncSession, bot: FakeBot, group_id: uuid.UUID) -> None:
    view = await active_tournament(session, group_id)
    assert view is not None
    await press(session, bot, court(1))
    await press(session, bot, winner("a"))
    await press(session, bot, points(view.points_per_match))


async def test_a_press_that_is_not_ours_is_acknowledged_and_ignored(
    session: AsyncSession, bot: FakeBot
) -> None:
    pressed = await press(session, bot, "not-a-callback")

    assert [answer.text for answer in pressed.answers] == [None]
    assert bot.edited == []


async def test_presses_rewrite_the_one_screen(session: AsyncSession, bot: FakeBot) -> None:
    group_id = await started(session, bot)
    await score_first_court(session, bot, group_id)

    assert bot.sent == []
    assert {edit.message_id for edit in bot.edited} == {1001}
    view = await active_tournament(session, group_id)
    assert view is not None
    assert view.rounds[0].matches[0].score_a == view.points_per_match


async def test_a_refusal_is_an_alert_and_the_screen_is_put_back(
    session: AsyncSession, bot: FakeBot
) -> None:
    group_id = await started(session, bot)
    await score_first_court(session, bot, group_id)
    edits_before = len(bot.edited)

    pressed = await press(session, bot, plain(Action.REROLL))

    assert pressed.answers[-1].alert
    assert len(bot.edited) == edits_before + 1


async def test_a_refusal_with_nothing_running_only_explains(
    session: AsyncSession, bot: FakeBot
) -> None:
    await seeded_group(session)

    pressed = await press(session, bot, plain(Action.ADVANCE))

    assert pressed.answers[-1].alert
    assert bot.edited == []


async def test_the_chart_needs_a_tournament(session: AsyncSession, bot: FakeBot) -> None:
    await seeded_group(session)

    pressed = await press(session, bot, show(Screen.CHART))

    assert pressed.answers[-1].alert
    assert bot.photos == []


async def test_the_chart_needs_a_played_round(session: AsyncSession, bot: FakeBot) -> None:
    await started(session, bot)

    pressed = await press(session, bot, show(Screen.CHART))

    assert pressed.answers[-1].alert
    assert bot.photos == []


async def test_the_chart_is_a_photo_and_goes_away_on_the_next_press(
    session: AsyncSession, bot: FakeBot
) -> None:
    group_id = await started(session, bot)
    await score_first_court(session, bot, group_id)

    await press(session, bot, show(Screen.CHART))
    assert len(bot.photos) == 1

    await press(session, bot, show(Screen.ROUND))
    assert len(bot.deleted) == 1


async def test_finishing_posts_the_final_card_once(session: AsyncSession, bot: FakeBot) -> None:
    group_id = await started(session, bot)
    await score_first_court(session, bot, group_id)

    await press(session, bot, plain(Action.CONFIRM))
    await press(session, bot, plain(Action.FINISH))
    await press(session, bot, show(Screen.TABLE))

    assert len(bot.photos) == 1
    assert "берёт турнир" in bot.photos[0]
    assert await active_tournament(session, group_id) is None


async def test_a_chat_that_refuses_photos_still_gets_its_table(
    session: AsyncSession, bot: FakeBot
) -> None:
    group_id = await started(session, bot)
    await score_first_court(session, bot, group_id)
    bot.refuse_photos = True
    edits_before = len(bot.edited)

    await press(session, bot, plain(Action.FINISH))

    assert bot.photos == []
    assert len(bot.edited) == edits_before + 1


async def test_the_table_shows_the_last_tournament_once_it_is_over(
    session: AsyncSession, bot: FakeBot
) -> None:
    group_id = await started(session, bot)
    await score_first_court(session, bot, group_id)
    await press(session, bot, plain(Action.FINISH))
    edits_before = len(bot.edited)

    await press(session, bot, show(Screen.TABLE))

    assert len(bot.edited) == edits_before + 1


async def test_options_change_on_the_setup_screen(session: AsyncSession, bot: FakeBot) -> None:
    await seeded_group(session)
    await press(session, bot, show(Screen.ROSTER))
    await press(session, bot, show(Screen.SETUP))

    for name, value in (("pts", "32"), ("rnd", "+1"), ("rnd", "-1"), ("pat", "split")):
        await press(session, bot, setting(name, value))

    draft = handlers.drafts.get(CHAT_ID)
    assert draft is not None
    assert draft.points_per_match == 32


async def test_a_press_in_a_new_private_chat_names_it_after_the_person(
    session: AsyncSession, bot: FakeBot
) -> None:
    """A button can outlive its group, so a press may be what makes the new one."""
    message = Message(message_id=1, date=datetime.now(UTC), chat=Chat(id=77, type="private"))
    pressed = FakeQuery(show(Screen.HOME), message, FakeUser(77, "Анна К"))

    await handlers.on_press(pressed.as_query(), session, bot.as_bot())

    group = await group_for_link(session, PROVIDER_TELEGRAM, "77")
    assert group is not None
    assert group.name == "Анна К"
