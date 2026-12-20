"""One database session per update, and the language to answer it in.

Handlers take a ``session`` argument and never manage the transaction themselves. An update
either succeeds and commits, or fails and rolls back whole — there is no state where half a
score got written.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from aiogram import BaseMiddleware

from padel_tour.bot.wording import Lang, lang_for, speaking
from padel_tour.db import PROVIDER_TELEGRAM
from padel_tour.services.groups import language_for_link

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from aiogram.types import Chat, TelegramObject, User
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

logger = logging.getLogger(__name__)

#: aiogram's middleware contract is `Any` in and `Any` out — a handler may return anything,
#: and the framework passes it along untouched. Narrowing it here would be a lie about what
#: actually arrives.
type Data = dict[str, Any]
type Handler = Callable[[TelegramObject, Data], Awaitable[Any]]


class SessionMiddleware(BaseMiddleware):
    """Give each handler a session, and commit it if the handler returns cleanly."""

    def __init__(self, factory: async_sessionmaker[AsyncSession]) -> None:
        self._factory = factory

    async def __call__(
        self,
        handler: Handler,
        event: TelegramObject,
        data: Data,
    ) -> Any:  # noqa: ANN401 - aiogram's contract, see Data
        async with self._factory() as session:
            data["session"] = session
            try:
                result = await handler(event, data)
            except BaseException:
                await session.rollback()
                raise
            await session.commit()
            return result


class LanguageMiddleware(BaseMiddleware):
    """Answer each update in its chat's language.

    The group behind the chat decides. A chat with no group yet is somebody arriving for
    the first time, so the guess comes from their Telegram app's language — and the group
    created a moment later keeps that guess (see ``handlers.shared.group_for``).

    Registered on the router rather than the dispatcher: there are two dispatchers, one for
    polling and one for the webhook, and both include the router.
    """

    async def __call__(
        self,
        handler: Handler,
        event: TelegramObject,
        data: Data,
    ) -> object:
        chat: Chat | None = data.get("event_chat")
        user: User | None = data.get("event_from_user")
        stored = None
        if chat is not None:
            stored = await language_for_link(data["session"], PROVIDER_TELEGRAM, str(chat.id))
        lang = Lang(stored) if stored else lang_for(user.language_code if user else None)
        with speaking(lang):
            return await handler(event, data)
