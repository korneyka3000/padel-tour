"""Screens outside a tournament's life: the help text and the group's history."""

from __future__ import annotations

from typing import TYPE_CHECKING

from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from padel_tour.bot.callbacks import Screen, show
from padel_tour.bot.screens.base import MEDALS, PODIUM, Rendered, esc, nav
from padel_tour.bot.wording import FORMAT_LABEL, plural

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
    lines = [
        "<b>Padel Tour</b> — турниры прямо в чате.",
        "",
        "Добавьте бота в чат вашей компании, соберите состав, и он сам разложит,",
        "кто с кем играет каждый раунд, посчитает очки и покажет таблицу.",
        "",
        "<b>С чего начать</b>",
        "1. <code>/add Аня, Боря, Вика</code> — соберите состав",
        "2. «🎾 Новый турнир» — выберите, кто сегодня играет, и формат",
        "3. После каждого матча жмите счёт — таблица пересчитается сама",
        "",
        "<b>Команды</b>",
        "· <code>/add</code> — добавить игроков",
        "· <code>/rename Аня = Анна</code> — исправить имя",
        "· <code>/tournament</code> — показать турнир заново",
        "· <code>/login</code> — ссылка на сайт (только в личке)",
        "· <code>/feedback текст</code> — написать нам, чего не хватает",
        "",
        "Чем американо отличается от мексикано и как считается таблица — в руководстве.",
    ]
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="📖 Руководство", url=f"{site}/guide"))
    return "\n".join(lines), builder.as_markup()


def history_screen(entries: Sequence[TournamentSummary]) -> Rendered:
    """What the group has played.

    Each line used to name the winner and nobody else, which turned a record of eight
    people into a record of one. The podium goes in, and the rest are counted rather than
    reduced to a number with no faces attached.
    """
    lines = ["<b>Прошедшие турниры</b>", ""]
    if not entries:
        lines.append("Пока ни одного.")

    for entry in entries:
        when = entry.created_at.strftime("%d.%m")
        status = " <i>(идёт)</i>" if not entry.finished else ""
        lines.append(f"<b>{when}</b> · {FORMAT_LABEL[entry.format]}{status}")

        podium = entry.placings[:PODIUM]
        if podium:
            lines.append(
                "  "
                + " · ".join(f"{MEDALS[place]} {esc(name)}" for place, name in enumerate(podium, 1))
            )
            rest = entry.player_count - len(podium)
            if rest > 0:
                lines.append(f"  <i>и ещё {rest} {plural(rest, 'игрок', 'игрока', 'игроков')}</i>")
        else:
            lines.append("  <i>ещё не сыграно ни одного раунда</i>")
        lines.append("")

    builder = InlineKeyboardBuilder()
    builder.row(*nav(("🏠 В начало", show(Screen.HOME))))
    return "\n".join(lines), builder.as_markup()
