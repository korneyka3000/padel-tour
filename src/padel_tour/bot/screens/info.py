"""Screens outside a tournament's life: the help text and the group's history."""

from __future__ import annotations

from typing import TYPE_CHECKING

from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from padel_tour.bot.callbacks import Screen, show
from padel_tour.bot.screens.base import MEDALS, PODIUM, Rendered, esc, nav
from padel_tour.bot.wording import Lang, current, format_label, noun, tr

if TYPE_CHECKING:
    from collections.abc import Sequence

    from padel_tour.services import TournamentSummary


def help_screen(site: str) -> Rendered:
    """What this bot is and what to press, in one screen.

    One screen on purpose. A manual in a chat is a wall nobody reads on a court, so this
    answers only what somebody needs while standing on one; the difference between the two
    formats and the rules behind the table live on the site, where there is room and where
    somebody reading them is sitting down.
    """
    lines = [tr("help.body")]
    # The site has an address per language, and without one it opens in Russian.
    guide = "/en/guide" if current() is Lang.EN else "/guide"
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text=tr("help.guide"), url=f"{site}{guide}"))
    return "\n".join(lines), builder.as_markup()


def history_screen(entries: Sequence[TournamentSummary]) -> Rendered:
    """What the group has played.

    Each line used to name the winner and nobody else, which turned a record of eight
    people into a record of one. The podium goes in, and the rest are counted rather than
    reduced to a number with no faces attached.
    """
    lines = [tr("history.title"), ""]
    if not entries:
        lines.append(tr("history.empty"))

    for entry in entries:
        when = entry.created_at.strftime("%d.%m")
        status = tr("history.running") if not entry.finished else ""
        lines.append(f"<b>{when}</b> · {format_label(entry.format)}{status}")

        podium = entry.placings[:PODIUM]
        if podium:
            lines.append(
                "  "
                + " · ".join(f"{MEDALS[place]} {esc(name)}" for place, name in enumerate(podium, 1))
            )
            rest = entry.player_count - len(podium)
            if rest > 0:
                lines.append(tr("history.rest", count=rest, players=noun("player", rest)))
        else:
            lines.append(tr("history.unplayed"))
        lines.append("")

    builder = InlineKeyboardBuilder()
    builder.row(*nav((tr("nav.home"), show(Screen.HOME))))
    return "\n".join(lines), builder.as_markup()
