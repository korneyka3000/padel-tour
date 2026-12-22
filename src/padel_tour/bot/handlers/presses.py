"""Button presses: one entry point, then a dispatcher per phase of the evening."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from aiogram import F
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from padel_tour.bot import chart, podium, screens
from padel_tour.bot.callbacks import Action, Callback, Screen, parse_number
from padel_tour.bot.screen_store import hide_chart, show_chart
from padel_tour.bot.wording import say, tr
from padel_tour.engine import PadelEngineError
from padel_tour.services import (
    ServiceError,
    active_tournament,
    advance_round,
    extend_tournament,
    get_tournament,
)
from padel_tour.services.actors import ChatMember

from .language import switch
from .navigation import show
from .scoring import court, finish, points, winner
from .setup import begin, claim, drop, open_roster, release, reroll, setting, toggle
from .shared import (
    NOTHING,
    Outcome,
    account_for,
    active_or_last,
    group_for,
    paint,
    pending_score,
    require_active,
    round_outcome,
    router,
)

if TYPE_CHECKING:
    import uuid

    from aiogram import Bot
    from sqlalchemy.ext.asyncio import AsyncSession


logger = logging.getLogger(__name__)


@router.callback_query(F.data)
async def on_press(query: CallbackQuery, session: AsyncSession, bot: Bot) -> None:
    """Every button in the bot arrives here."""
    parsed = Callback.parse(query.data or "")
    if parsed is None or not isinstance(query.message, Message):
        await query.answer()
        return

    chat_id = query.message.chat.id
    message_id = query.message.message_id
    account = await account_for(session, query.from_user.id, display_name=query.from_user.full_name)
    group_id = await group_for(session, chat_id, query.message.chat.title or "")
    actor = ChatMember(account, group_id)

    if parsed.action is Action.LANGUAGE:
        await switch(bot, session, query, group_id=group_id, code=parsed.arg, actor=actor)
        return

    if parsed.action is Action.SHOW and parsed.arg == Screen.CHART:
        await _chart(bot, session, chat_id, group_id, query)
        return

    # Which tournament was running before this press, so the one press that ends one can be
    # told apart from every press afterwards. Compared rather than flagged: the alternative
    # is threading "did it just finish" back through four handlers that have no other reason
    # to know.
    running = await active_tournament(session, group_id)

    # Any other press means the chat has moved on, and the picture goes with it. Done here
    # rather than in each handler so nobody has to remember.
    await hide_chart(bot, session, chat_id, group_id)

    try:
        rendered, tournament_id, note = await dispatch(session, parsed, chat_id, group_id, actor)
    except (PadelEngineError, ServiceError) as exc:
        # These messages are written for people. Show the reason, then put the screen back
        # in step with what is actually stored.
        await query.answer(say(exc), show_alert=True)
        view = await active_tournament(session, group_id)
        if view is not None:
            await paint(
                bot,
                session,
                chat_id,
                screens.round_screen(view),
                tournament_id=view.id,
                message_id=message_id,
            )
        return

    await query.answer(note or None)
    if running is not None and await active_tournament(session, group_id) is None:
        await _celebrate(bot, session, chat_id, running.id)
    if rendered is not None:
        await paint(
            bot, session, chat_id, rendered, tournament_id=tournament_id, message_id=message_id
        )


async def dispatch(
    session: AsyncSession,
    press: Callback,
    chat_id: int,
    group_id: uuid.UUID,
    actor: ChatMember,
) -> Outcome:
    """Work out what a press means.

    Split by phase rather than handled in one long match: assembling a tournament, scoring
    one, and ending one are three separate concerns that happen not to share a button bar.
    Each sub-dispatcher returns ``None`` for presses that are not its business.
    """
    if press.action is Action.SHOW:
        return await show(session, press.arg, chat_id, group_id, actor)

    for phase in (_squad_action, _setup_action, _scoring_action, _lifecycle_action):
        outcome = await phase(session, press, chat_id, group_id, actor)
        if outcome is not None:
            return outcome
    return NOTHING


async def _setup_action(
    session: AsyncSession,
    press: Callback,
    chat_id: int,
    group_id: uuid.UUID,
    actor: ChatMember,
) -> Outcome | None:
    """Assembling a tournament: roster, options, draw."""
    match press.action:
        case Action.TOGGLE:
            return await toggle(session, press.arg, chat_id, group_id)
        case Action.SETTING:
            return setting(press, chat_id)
        case Action.BEGIN:
            return await begin(session, chat_id, group_id, actor)
        case Action.REROLL:
            return await reroll(session, group_id, actor)
    return None


async def _squad_action(
    session: AsyncSession,
    press: Callback,
    chat_id: int,
    group_id: uuid.UUID,
    actor: ChatMember,
) -> Outcome | None:
    """The group's roster: who is in it, and which of them is you.

    Separate from assembling a tournament, which is what the roster is *for* — one is about
    the group and outlives every tournament, the other is about tonight.
    """
    _ = chat_id
    match press.action:
        case Action.DROP:
            return await drop(session, press.arg, group_id, actor)
        case Action.CLAIM:
            return await claim(session, press.arg, group_id, actor)
        case Action.RELEASE:
            return await release(session, press.arg, group_id, actor)
        case Action.ACCESS:
            return await open_roster(session, press.arg, group_id, actor)
    return None


async def _scoring_action(
    session: AsyncSession,
    press: Callback,
    chat_id: int,
    group_id: uuid.UUID,
    actor: ChatMember,
) -> Outcome | None:
    """Entering a result, in its two steps."""
    match press.action:
        case Action.COURT if (court_no := parse_number(press.arg)) is not None:
            return await court(session, group_id, chat_id, court_no, actor)
        case Action.WINNER:
            return await winner(session, group_id, chat_id, press.arg, actor)
        case Action.POINTS if (value := parse_number(press.arg)) is not None:
            return await points(session, group_id, chat_id, value, actor)
        case Action.CANCEL:
            pending_score.pop((chat_id, actor.id), None)
            return await round_outcome(session, group_id)
    return None


async def _lifecycle_action(
    session: AsyncSession,
    press: Callback,
    chat_id: int,
    group_id: uuid.UUID,
    actor: ChatMember,
) -> Outcome | None:
    """Moving a tournament on, or ending it."""
    _ = chat_id
    match press.action:
        case Action.CONFIRM:
            view = await require_active(session, group_id)
            return screens.confirm_finish(view), view.id, ""
        case Action.FINISH:
            return await finish(session, group_id, actor)
        case Action.ADVANCE:
            active = await require_active(session, group_id)
            view = await advance_round(session, active.id, actor=actor)
            return screens.round_screen(view), view.id, ""
        case Action.EXTEND:
            active = await require_active(session, group_id)
            view = await extend_tournament(session, active.id, actor=actor)
            view = await advance_round(session, view.id, actor=actor)
            return screens.round_screen(view), view.id, tr("note.extended")
    return None


async def _celebrate(
    bot: Bot, session: AsyncSession, chat_id: int, tournament_id: uuid.UUID
) -> None:
    """Post the final card, once, at the moment a tournament ends.

    Its own message, and unlike the chart it is not taken down again. Two hours on court
    end in something the group can scroll back to and send to whoever missed it — deleting
    that on the next button press would be the opposite of the point.

    A failure here is swallowed. The tournament is over either way, and a chat that cannot
    receive a photo should still see its final table.
    """
    view = await get_tournament(session, tournament_id)
    card = podium.render(view)
    if card is None:  # pragma: no cover - a tournament with no played round cannot finish here
        return
    caption, markup = screens.podium_caption(view)
    try:
        await bot.send_photo(
            chat_id=chat_id,
            photo=BufferedInputFile(card, filename="podium.png"),
            caption=caption,
            reply_markup=markup,
        )
    except TelegramBadRequest:
        logger.info("could not post the final card to %s", chat_id)


async def _chart(
    bot: Bot,
    session: AsyncSession,
    chat_id: int,
    group_id: uuid.UUID,
    query: CallbackQuery,
) -> None:
    """Draw the chart and put it up as its own message.

    Outside the ordinary dispatch because everything else on this screen is text, and a
    text message cannot become a photo one. A tournament with nothing played yet has no
    chart to show, so it says so instead of posting an empty grid.
    """
    try:
        view = await active_or_last(session, group_id)
    except ServiceError as exc:
        await query.answer(say(exc), show_alert=True)
        return

    png = chart.render(view)
    if png is None:
        await query.answer(tr("chart.nothing"), show_alert=True)
        return

    await query.answer()
    await show_chart(bot, session, chat_id, view.id, png, screens.chart_caption(view))
