"""Handlers for moving around and for the roster: home, history, squad, and saying which
player you are."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from press_kit import (
    BYSTANDER,
    CHAT_ID,
    ORGANISER,
    FakeBot,
    press,
    seeded_group,
    start_from_buttons,
)

from conftest import NAMES
from padel_tour.bot import handlers, menu, screens
from padel_tour.bot.callbacks import Action, Callback, Screen, access, drop, plain, show, toggle
from padel_tour.services import (
    add_player,
    list_players,
    player_for_account,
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


# --------------------------------------------------------------------------- navigation


async def test_history_lists_what_has_been_played(session: AsyncSession, bot: FakeBot) -> None:
    await start_from_buttons(session, bot)
    await press(session, bot, plain(Action.FINISH))

    await press(session, bot, show(Screen.HISTORY))
    assert "Американо" in bot.edited[-1].text


async def test_going_home_abandons_a_half_built_draft(session: AsyncSession, bot: FakeBot) -> None:
    group_id = await seeded_group(session)
    await press(session, bot, show(Screen.ROSTER))
    first = (await list_players(session, group_id))[0]
    await press(session, bot, toggle(first.id))

    await press(session, bot, show(Screen.HOME))
    assert handlers.drafts.get(CHAT_ID) is None

    await press(session, bot, show(Screen.ROSTER))
    # A fresh draft, so everybody is back in — the abandoned untick did not survive.
    assert "Выбрано: <b>8</b> из 8" in bot.edited[-1].text


async def test_the_home_screen_names_the_group(session: AsyncSession, bot: FakeBot) -> None:
    await seeded_group(session)
    await press(session, bot, show(Screen.HOME))
    assert "Вторничный падел" in bot.edited[-1].text


def test_rendered_screens_always_carry_a_keyboard() -> None:
    """A screen with no buttons is a dead end in a chat."""
    text, markup = screens.home("Клуб", [])
    assert text
    assert markup.inline_keyboard


# --------------------------------------------------------------------------- the roster


async def test_the_squad_screen_can_take_somebody_off(session: AsyncSession, bot: FakeBot) -> None:
    """Until now the roster could only be added to, and only by command."""
    group_id = await seeded_group(session)
    roster = await list_players(session, group_id)
    await press(session, bot, show(Screen.SQUAD))
    assert f"✕ {roster[0].name}" in bot.edited[-1].buttons

    await press(session, bot, Callback(Action.DROP, roster[0].id.hex).pack())

    remaining = await list_players(session, group_id)
    assert roster[0].name not in [player.name for player in remaining]
    assert f"✕ {roster[0].name}" not in bot.edited[-1].buttons


async def test_somebody_taken_off_can_be_added_back(session: AsyncSession, bot: FakeBot) -> None:
    """Which is why one tap is enough and there is no confirmation in the way."""
    group_id = await seeded_group(session)
    roster = await list_players(session, group_id)
    await press(session, bot, Callback(Action.DROP, roster[0].id.hex).pack())

    await add_player(session, group_id, roster[0].name)

    back = await list_players(session, group_id)
    assert roster[0].name in [player.name for player in back]


async def test_whoever_started_it_can_open_the_roster_to_the_chat(
    session: AsyncSession, bot: FakeBot
) -> None:
    group_id = await start_from_buttons(session, bot, user_id=ORGANISER)
    anya = (await list_players(session, group_id))[0]

    await press(session, bot, show(Screen.SQUAD), user_id=ORGANISER)
    assert "тот, кто начал последний турнир" in bot.edited[-1].text
    assert "🔓 Разрешить менять всем в чате" in bot.edited[-1].buttons

    opened = await press(session, bot, access(is_open=True), user_id=ORGANISER)
    assert opened.answers[-1].text == "Теперь состав может менять любой в чате"
    assert "🔒 Оставить только начавшему турнир" in bot.edited[-1].buttons

    await press(session, bot, drop(anya.id), user_id=BYSTANDER)
    assert anya not in await list_players(session, group_id)


async def test_the_switch_is_offered_only_to_whoever_may_use_it(
    session: AsyncSession, bot: FakeBot
) -> None:
    await start_from_buttons(session, bot, user_id=ORGANISER)

    await press(session, bot, show(Screen.SQUAD), user_id=BYSTANDER)
    assert "тот, кто начал последний турнир" in bot.edited[-1].text
    assert "🔓 Разрешить менять всем в чате" not in bot.edited[-1].buttons

    # The keeper's own screen is in the same chat, so the button can still be pressed.
    refused = await press(session, bot, access(is_open=True), user_id=BYSTANDER)
    assert refused.answers[-1].alert


async def test_before_the_first_tournament_there_is_nothing_to_switch(
    session: AsyncSession, bot: FakeBot
) -> None:
    await seeded_group(session)

    await press(session, bot, show(Screen.SQUAD))

    assert "Состав меняет" not in bot.edited[-1].text


async def test_the_home_screen_stacks_the_roster(session: AsyncSession, bot: FakeBot) -> None:
    """Comma-joined, eight names are a paragraph nobody reads and nobody can point at."""
    await seeded_group(session)

    await press(session, bot, show(Screen.HOME))

    text = bot.edited[-1].text
    assert all(f"· {name}" in text for name in NAMES)


def test_every_command_the_bot_answers_is_in_its_menu() -> None:
    """A command nobody can discover is a command nobody uses.

    /login shipped without a menu entry and went unnoticed until somebody asked why it did
    not work — it did, they just had no way to find out it existed.
    """
    answered = {
        str(command)
        for handler in handlers.router.message.handlers
        for filt in handler.filters or []
        for command in getattr(getattr(filt, "callback", None), "commands", ()) or ()
    }
    listed = set(menu.COMMAND_NAMES)

    # Guard the guard: a traversal that finds nothing would pass this test forever.
    assert answered, "found no command filters — the introspection has drifted"

    assert answered <= listed, f"not in the menu: {sorted(answered - listed)}"


# --------------------------------------------------------------------------- "это я"


async def test_saying_which_player_you_are_makes_a_history_yours(
    session: AsyncSession, bot: FakeBot
) -> None:
    """The link everything personal hangs from.

    Matches are recorded against a player, and the bot only ever knew an account. Until one
    holds the other, "my statistics" has nothing to point at — which is why eight players
    with three tournaments each belonged to nobody.
    """
    group_id = await seeded_group(session)
    roster = await list_players(session, group_id)
    await press(session, bot, show(Screen.SQUAD))
    assert "это я" in bot.edited[-1].buttons

    await press(session, bot, Callback(Action.CLAIM, roster[0].id.hex).pack())

    actor = await handlers.account_for(session, ORGANISER)
    mine = await player_for_account(session, group_id, actor)
    assert mine is not None
    assert mine.name == roster[0].name
    assert "это я ✓" in bot.edited[-1].buttons


async def test_a_player_somebody_else_holds_cannot_be_taken(
    session: AsyncSession, bot: FakeBot
) -> None:
    """Otherwise the first person to tap owns everybody's history."""
    group_id = await seeded_group(session)
    roster = await list_players(session, group_id)
    await press(session, bot, Callback(Action.CLAIM, roster[0].id.hex).pack(), user_id=ORGANISER)

    refused = await press(
        session, bot, Callback(Action.CLAIM, roster[0].id.hex).pack(), user_id=BYSTANDER
    )

    assert refused.answers[-1].alert
    actor = await handlers.account_for(session, ORGANISER)
    mine = await player_for_account(session, group_id, actor)
    assert mine is not None
    assert mine.name == roster[0].name


async def test_nobody_plays_as_two_people_in_one_group(session: AsyncSession, bot: FakeBot) -> None:
    group_id = await seeded_group(session)
    roster = await list_players(session, group_id)
    await press(session, bot, Callback(Action.CLAIM, roster[0].id.hex).pack())

    refused = await press(session, bot, Callback(Action.CLAIM, roster[1].id.hex).pack())

    assert refused.answers[-1].alert
    actor = await handlers.account_for(session, ORGANISER)
    mine = await player_for_account(session, group_id, actor)
    assert mine is not None
    assert mine.name == roster[0].name


async def test_a_mistap_can_be_undone(session: AsyncSession, bot: FakeBot) -> None:
    """Which is what lets claiming be one tap instead of a confirmation dialogue."""
    group_id = await seeded_group(session)
    roster = await list_players(session, group_id)
    await press(session, bot, Callback(Action.CLAIM, roster[0].id.hex).pack())

    await press(session, bot, Callback(Action.RELEASE, roster[0].id.hex).pack())

    actor = await handlers.account_for(session, ORGANISER)
    assert await player_for_account(session, group_id, actor) is None
    assert "это я" in bot.edited[-1].buttons


async def test_you_cannot_release_somebody_you_do_not_hold(
    session: AsyncSession, bot: FakeBot
) -> None:
    group_id = await seeded_group(session)
    roster = await list_players(session, group_id)
    await press(session, bot, Callback(Action.CLAIM, roster[0].id.hex).pack(), user_id=ORGANISER)

    refused = await press(
        session, bot, Callback(Action.RELEASE, roster[0].id.hex).pack(), user_id=BYSTANDER
    )

    assert refused.answers[-1].alert
    actor = await handlers.account_for(session, ORGANISER)
    assert await player_for_account(session, group_id, actor) is not None
