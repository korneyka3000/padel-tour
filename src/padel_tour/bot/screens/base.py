"""What every screen shares: the return type, the shared limits, escaping and nav rows."""

from __future__ import annotations

from html import escape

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


def nav(*pairs: tuple[str, str]) -> list[InlineKeyboardButton]:
    """One row of plain callback buttons, from (label, callback data) pairs."""
    return [InlineKeyboardButton(text=label, callback_data=data) for label, data in pairs]
