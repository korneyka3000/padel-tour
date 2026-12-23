"""What every screen shares: the return type, the shared limits, escaping and nav rows."""

from __future__ import annotations

import re
from html import escape, unescape

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

#: A rendered screen: what to say and what to offer.
type Rendered = tuple[str, InlineKeyboardMarkup]

#: A court holds four; below that there is no tournament to run.
PLAYERS_PER_COURT = 4
#: How many of the standings fit in a photo caption without crowding the picture.
PODIUM = 3
MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}


def esc(text: str) -> str:
    return escape(text, quote=False)


def visible_length(html: str) -> int:
    """How much of Telegram's message limit this takes: tags are free, an emoji counts twice.

    The Bot API counts what is left after the markup is parsed. Counting UTF-16 units, as it
    does for entity offsets, is the stricter reading of "characters".
    """
    text = unescape(re.sub(r"<[^>]*>", "", html))
    return len(text.encode("utf-16-le")) // 2


def nav(*pairs: tuple[str, str]) -> list[InlineKeyboardButton]:
    """One row of plain callback buttons, from (label, callback data) pairs."""
    return [InlineKeyboardButton(text=label, callback_data=data) for label, data in pairs]
