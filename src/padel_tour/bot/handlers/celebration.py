"""What a chat gets when a tournament ends: the final card, and the winner's own on request."""

from __future__ import annotations

import logging
from contextlib import suppress
from typing import TYPE_CHECKING

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from padel_tour.bot import podium, screens, story
from padel_tour.bot.callbacks import parse_id
from padel_tour.bot.wording import say, tr
from padel_tour.services import ServiceError, get_tournament, win_number

if TYPE_CHECKING:
    import uuid

    from aiogram import Bot
    from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


async def celebrate(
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


async def send_story(
    bot: Bot, session: AsyncSession, query: CallbackQuery, *, group_id: uuid.UUID, arg: str
) -> None:
    """Post the winner's card for Stories, and take the button for it away.

    One card per tournament is enough for a chat, and the button is under a message everybody
    can press. It goes only after the card is up, so a failed send can be tried again.
    """
    tournament_id = parse_id(arg)
    if tournament_id is None or not isinstance(query.message, Message):
        await query.answer()
        return
    try:
        view = await get_tournament(session, tournament_id)
    except ServiceError as exc:
        await query.answer(say(exc), show_alert=True)
        return
    if view.group_id != group_id or not view.finished:
        await query.answer()
        return

    chat_id = query.message.chat.id
    winner = view.standings[0]
    scene = story.scene_for(winner.player_id, await win_number(session, view))
    try:
        await bot.send_photo(
            chat_id=chat_id,
            photo=BufferedInputFile(story.render(winner.name, scene), filename="story.jpg"),
            caption=tr("story.caption"),
        )
    except TelegramBadRequest:
        logger.info("could not post the story card to %s", chat_id)
        await query.answer(tr("story.refused"), show_alert=True)
        return
    await query.answer()

    _, markup = screens.podium_caption(view, with_story=False)
    # Two quick presses take the same button away twice, and Telegram objects to the second.
    with suppress(TelegramBadRequest):
        await bot.edit_message_reply_markup(
            chat_id=chat_id, message_id=query.message.message_id, reply_markup=markup
        )
