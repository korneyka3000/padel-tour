"""Handlers refuse what they should: other people's tournaments, impossible scores, stale or
mangled buttons — and say so as an alert rather than crash."""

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

from padel_tour.bot import handlers
from padel_tour.bot.callbacks import (
    Action,
    Callback,
    Screen,
    claim,
    drop,
    plain,
    points,
    show,
    winner,
)
from padel_tour.services import active_tournament, add_player, create_group, list_players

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


# --------------------------------------------------------------------------- permissions


async def test_only_the_organiser_may_finish(session: AsyncSession, bot: FakeBot) -> None:
    await start_from_buttons(session, bot, user_id=ORGANISER)

    refused = await press(session, bot, plain(Action.FINISH), user_id=BYSTANDER)
    assert refused.answers[-1].alert
    assert "через 12 часов" in (refused.answers[-1].text or "")

    allowed = await press(session, bot, plain(Action.FINISH), user_id=ORGANISER)
    assert not allowed.answers[-1].alert


async def test_only_whoever_started_the_tournament_may_drop_a_player(
    session: AsyncSession, bot: FakeBot
) -> None:
    group_id = await start_from_buttons(session, bot, user_id=ORGANISER)
    anya = (await list_players(session, group_id))[0]

    refused = await press(session, bot, drop(anya.id), user_id=BYSTANDER)
    assert refused.answers[-1].alert
    assert "последний турнир" in (refused.answers[-1].text or "")
    assert anya in await list_players(session, group_id)

    await press(session, bot, drop(anya.id), user_id=ORGANISER)
    assert anya not in await list_players(session, group_id)


async def test_a_player_of_another_group_cannot_be_claimed(
    session: AsyncSession, bot: FakeBot
) -> None:
    """Player ids are public and a press carries whatever its sender put in it. Claiming one
    from a chat of your own would make you a member of somebody else's group."""
    elsewhere = await create_group(session, "Чужая группа")
    theirs = await add_player(session, elsewhere.id, "Аня")

    refused = await press(session, bot, claim(theirs.id), user_id=BYSTANDER)

    assert refused.answers[-1].alert
    assert "другой группы" in (refused.answers[-1].text or "")


async def test_anyone_may_enter_a_score(session: AsyncSession, bot: FakeBot) -> None:
    """On court the phone belongs to whoever is nearest."""
    group_id = await start_from_buttons(session, bot, user_id=ORGANISER)

    await press(session, bot, Callback(Action.COURT, "1").pack(), user_id=BYSTANDER)
    await press(session, bot, winner("b"), user_id=BYSTANDER)
    await press(session, bot, points(20), user_id=BYSTANDER)

    view = await active_tournament(session, group_id)
    assert view is not None
    assert view.rounds[0].matches[0].played


async def test_two_people_scoring_at_once_do_not_cross_wires(
    session: AsyncSession, bot: FakeBot
) -> None:
    """Two courts, two phones, one chat.

    The court is chosen in one press and used in the next, so where it waits decides whose
    match gets the score. Keyed by chat, the second person's choice overwrites the first
    person's, and the first person's score lands on a match they never watched.
    """
    group_id = await start_from_buttons(session, bot, user_id=ORGANISER)

    await press(session, bot, Callback(Action.COURT, "1").pack(), user_id=ORGANISER)
    await press(session, bot, Callback(Action.COURT, "2").pack(), user_id=BYSTANDER)

    await press(session, bot, winner("a"), user_id=ORGANISER)
    await press(session, bot, points(20), user_id=ORGANISER)

    view = await active_tournament(session, group_id)
    assert view is not None
    courts = {match.court: match for match in view.rounds[0].matches}
    assert (courts[1].score_a, courts[1].score_b) == (20, 4)
    assert not courts[2].played


# --------------------------------------------------------------------------- errors


async def test_a_score_that_cannot_win_is_refused(session: AsyncSession, bot: FakeBot) -> None:
    """The winner's score has to be a winning one.

    The keyboard only ever offers scores above half the target, so this press cannot come
    from the screen in front of you — but callback data is whatever arrives, and older
    messages from a shorter match are still sitting in the chat with their own buttons.
    Trusting the number would record the declared winner as having lost 10:14.
    """
    group_id = await start_from_buttons(session, bot)
    await press(session, bot, Callback(Action.COURT, "1").pack())
    await press(session, bot, winner("a"))

    await press(session, bot, points(10))

    view = await active_tournament(session, group_id)
    assert view is not None
    assert not view.rounds[0].matches[0].played


async def test_a_score_above_the_target_is_refused(session: AsyncSession, bot: FakeBot) -> None:
    """The other end of the same hole: 30 out of 24 would leave the loser on minus six."""
    group_id = await start_from_buttons(session, bot)
    await press(session, bot, Callback(Action.COURT, "1").pack())
    await press(session, bot, winner("a"))

    await press(session, bot, points(30))

    view = await active_tournament(session, group_id)
    assert view is not None
    assert not view.rounds[0].matches[0].played


async def test_a_court_outside_this_round_is_refused(session: AsyncSession, bot: FakeBot) -> None:
    """Eight players make two courts. A button for a third comes from another tournament."""
    await start_from_buttons(session, bot)

    query = await press(session, bot, Callback(Action.COURT, "9").pack())

    # Not an alert: an alert here would be an internal failure leaking out as a message,
    # because nothing in the flow raises on purpose for a court that is simply not there.
    assert not query.answers[-1].alert
    assert "Кто выиграл" not in bot.edited[-1].text


@pytest.mark.parametrize(
    "data",
    [
        Callback(Action.COURT, "one").pack(),
        Callback(Action.POINTS, "").pack(),
    ],
)
async def test_a_scoring_press_carrying_nonsense_does_nothing(
    session: AsyncSession, bot: FakeBot, data: str
) -> None:
    """Nothing we draw sends these, but callback data is whatever reaches the endpoint.

    ``int()`` on it raises, no handler catches ``ValueError``, and nothing above them turns
    an exception into a reply — so under a webhook the press answers 500 instead of nothing.
    """
    await start_from_buttons(session, bot)

    query = await press(session, bot, data)

    assert not query.answers[-1].alert


async def test_a_setup_press_carrying_nonsense_does_nothing(
    session: AsyncSession, bot: FakeBot
) -> None:
    """The same hole on the setup screen. Pressed while a draft exists, or it proves nothing."""
    await seeded_group(session)
    await press(session, bot, show(Screen.ROSTER))
    await press(session, bot, show(Screen.SETUP))

    query = await press(session, bot, Callback(Action.SETTING, "pts", "lots").pack())

    assert not query.answers[-1].alert
    # The bullet marks the chosen target: still 24, so nonsense changed nothing.
    assert "• до 24" in bot.edited[-1].buttons


async def test_an_error_is_shown_as_an_alert_not_a_crash(
    session: AsyncSession, bot: FakeBot
) -> None:
    await seeded_group(session)
    query = await press(session, bot, show(Screen.ROUND))
    assert query.answers[-1].alert
    assert "нет активного турнира" in (query.answers[-1].text or "")


async def test_stale_buttons_do_nothing(session: AsyncSession, bot: FakeBot) -> None:
    """A message from an older version of the bot is still sitting in someone's chat."""
    await seeded_group(session)
    assert Callback.parse("obsolete:thing") is None
    assert bot.edited == []
