"""Which language the bot speaks in a chat: the question, and the press that answers it."""

from __future__ import annotations

from typing import TYPE_CHECKING

from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from padel_tour.bot.callbacks import language
from padel_tour.bot.wording import Lang, say, speaking, tr
from padel_tour.services import ServiceError
from padel_tour.services.groups import set_group_language

from .shared import current_screen, paint, router

if TYPE_CHECKING:
    import uuid

    from aiogram import Bot
    from aiogram.types import CallbackQuery, Message
    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.services.actors import ChatMember

#: Each name in its own language, so whoever cannot read the current one can still find theirs.
NAMES = {Lang.RU: "🇷🇺 Русский", Lang.EN: "🇬🇧 English"}


@router.message(Command("language"))
async def on_language(message: Message) -> None:
    """Offer the two languages. The choice is the chat's, not one person's."""
    buttons = [
        InlineKeyboardButton(text=name, callback_data=language(lang.value))
        for lang, name in NAMES.items()
    ]
    await message.reply(
        tr("language.choose"), reply_markup=InlineKeyboardMarkup(inline_keyboard=[buttons])
    )


async def switch(
    bot: Bot,
    session: AsyncSession,
    query: CallbackQuery,
    *,
    group_id: uuid.UUID,
    code: str,
    actor: ChatMember,
) -> None:
    """Store the choice, say so in the new language, and redraw the chat's screen in it."""
    if code not in set(Lang) or query.message is None:
        await query.answer()
        return
    chat_id = query.message.chat.id
    try:
        await set_group_language(session, group_id, code, actor=actor)
    except ServiceError as exc:
        await query.answer(say(exc), show_alert=True)
        return

    with speaking(Lang(code)):
        await query.answer()
        await bot.edit_message_text(
            text=tr("language.set"), chat_id=chat_id, message_id=query.message.message_id
        )
        await paint(bot, session, chat_id, await current_screen(session, group_id))
