"""Telling the administrators something happened.

The same three shapes as ``mail``: one that sends, one that logs so a fresh checkout needs
nothing, and one that remembers, for tests.

**Plain Bot API over aiohttp, not aiogram.** The API process deliberately starts without
aiogram — building its types is most of a cold start (``api/telegram.py``) — and a feedback
form on the website must not be what brings that cost back. aiohttp is already installed,
since aiogram runs on it, and is imported inside the call so even it costs nothing until the
first message.

**Best effort.** A notification that fails is logged and dropped. The feedback itself is in
the database by then and visible in the admin panel; refusing somebody's message because
Telegram was slow would lose the one thing that matters to save the one that does not.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from padel_tour.settings import settings

logger = logging.getLogger(__name__)

#: Telegram caps a message at 4096 characters. Feedback is capped well below that, but the
#: header and contact line come on top, so trim rather than have the API refuse it.
TELEGRAM_LIMIT = 4096

#: Seconds before giving up on Telegram. The person pressing "send" is waiting on this.
TIMEOUT = 5


@runtime_checkable
class Notifier(Protocol):
    """Anything that can tell the administrators one line of news."""

    async def notify(self, text: str) -> None: ...


@dataclass(slots=True)
class InMemoryNotifier:
    """Remembers instead of sending. For tests."""

    sent: list[str] = field(default_factory=list)

    async def notify(self, text: str) -> None:
        self.sent.append(text)


@dataclass(slots=True)
class LoggingNotifier:
    """What a deployment with no bot token or no admins gets. Warning level, as in ``mail``."""

    async def notify(self, text: str) -> None:
        logger.warning("admin notification (no bot or no admins configured):\n%s", text)


@dataclass(frozen=True, slots=True)
class TelegramNotifier:
    """Sends a private message to every listed admin, through the bot."""

    token: str
    chat_ids: tuple[str, ...]

    async def notify(self, text: str) -> None:
        import aiohttp  # noqa: PLC0415 - see the module docstring

        url = f"https://api.telegram.org/bot{self.token}/sendMessage"
        timeout = aiohttp.ClientTimeout(total=TIMEOUT)
        try:
            async with aiohttp.ClientSession(timeout=timeout) as client:
                for chat_id in self.chat_ids:
                    payload = {
                        "chat_id": chat_id,
                        "text": text[:TELEGRAM_LIMIT],
                        "disable_web_page_preview": True,
                    }
                    async with client.post(url, json=payload) as response:
                        if response.status != 200:  # noqa: PLR2004 - HTTP OK
                            logger.warning(
                                "telegram refused an admin notification: %s %s",
                                response.status,
                                (await response.text())[:200],
                            )
        except aiohttp.ClientError, TimeoutError:
            logger.exception("could not notify admins through telegram")


def notifier_from_env() -> Notifier:
    """The notifier this process should use: Telegram when there is a bot and somebody to
    tell, the log otherwise."""
    current = settings()
    token = current.bot_token.strip()
    admins = tuple(sorted(current.admins))
    if not token or not admins:
        return LoggingNotifier()
    return TelegramNotifier(token=token, chat_ids=admins)


__all__ = [
    "InMemoryNotifier",
    "LoggingNotifier",
    "Notifier",
    "TelegramNotifier",
    "notifier_from_env",
]
