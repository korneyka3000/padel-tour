"""The command menu Telegram shows after a slash, in the language the chat is spoken to in.

Telegram picks a menu in this order: one set for the chat, then one set for the app's
language, then the default. So the default is English, every app language the bot answers
in Russian gets the Russian list, and a chat that chose a language with ``/language`` gets
its own list — otherwise somebody whose app is in Russian would read a Russian menu in a
chat the bot speaks English to.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from aiogram.exceptions import TelegramAPIError
from aiogram.types import BotCommand, BotCommandScopeChat

from .wording import RUSSIAN_READERS, Lang, speaking, tr

if TYPE_CHECKING:
    from aiogram import Bot

logger = logging.getLogger(__name__)

#: Only a menu — an unlisted command still reaches its handler — but a command nobody can
#: discover is a command nobody uses, and /login was exactly that.
COMMAND_NAMES = ("start", "help", "add", "rename", "tournament", "language", "login", "feedback")


def commands() -> list[BotCommand]:
    """The menu, in the current language."""
    return [BotCommand(command=name, description=tr(f"command.{name}")) for name in COMMAND_NAMES]


async def publish_commands(bot: Bot) -> None:
    """The menus every chat starts with: English by default, Russian for Russian readers."""
    with speaking(Lang.EN):
        await bot.set_my_commands(commands())
    with speaking(Lang.RU):
        for code in sorted(RUSSIAN_READERS):
            await bot.set_my_commands(commands(), language_code=code)


async def pin_menu(bot: Bot, chat_id: int) -> None:
    """Give one chat the menu in the language it is spoken to in now.

    Best effort: a chat that cannot get its own menu still works, it just keeps the one its
    members' apps pick.
    """
    try:
        await bot.set_my_commands(commands(), scope=BotCommandScopeChat(chat_id=chat_id))
    except TelegramAPIError:
        logger.info("could not set the menu for chat %s", chat_id)


__all__ = ["COMMAND_NAMES", "commands", "pin_menu", "publish_commands"]
