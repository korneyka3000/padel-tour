"""The draw: every pair readable at a glance, and never too long for Telegram to accept."""

from __future__ import annotations

from typing import TYPE_CHECKING

from conftest import NAMES, make_tournament
from padel_tour.bot import screens
from padel_tour.bot.callbacks import Action, Callback
from padel_tour.bot.screens.base import visible_length
from padel_tour.engine import Format

if TYPE_CHECKING:
    from aiogram.types import InlineKeyboardMarkup
    from sqlalchemy.ext.asyncio import AsyncSession


def actions(markup: InlineKeyboardMarkup) -> set[Action]:
    data = [button.callback_data for row in markup.inline_keyboard for button in row]
    presses = [Callback.parse(item) for item in data if item]
    return {press.action for press in presses if press}


async def test_americano_draw_shows_every_round(session: AsyncSession) -> None:
    view = await make_tournament(session)
    text, markup = screens.draw_screen(view)
    for number in range(1, 8):
        assert f"Раунд {number}" in text
    assert Action.REROLL in actions(markup)


async def test_the_draw_gives_each_pair_its_own_line(session: AsyncSession) -> None:
    view = await make_tournament(session)
    text, _ = screens.draw_screen(view)

    first, second = view.rounds[0].matches
    assert (
        "<b>Раунд 1</b>\n<blockquote>"
        f"Корт 1\n🔵 {' + '.join(first.team_a)}\n🟠 {' + '.join(first.team_b)}\n\n"
        f"Корт 2\n🔵 {' + '.join(second.team_a)}\n🟠 {' + '.join(second.team_b)}"
        "</blockquote>"
    ) in text


async def test_later_rounds_are_folded_when_there_are_several_courts(session: AsyncSession) -> None:
    view = await make_tournament(session)
    text, _ = screens.draw_screen(view)

    opening, folded = text.split("<b>Раунды 2–7</b>\n<blockquote expandable>")
    assert "Раунд 1" in opening
    assert "Раунд 2" not in opening
    assert all(f"<b>Раунд {number}</b>" in folded for number in range(2, 8))
    assert folded.endswith("</blockquote>")


async def test_a_single_court_is_shown_without_folding(session: AsyncSession) -> None:
    view = await make_tournament(session, names=NAMES[:4])
    text, _ = screens.draw_screen(view)
    assert "expandable" not in text
    assert all(f"<b>Раунд {number}</b>" in text for number in range(1, 4))


async def test_the_only_court_is_not_numbered(session: AsyncSession) -> None:
    view = await make_tournament(session, names=NAMES[:4])
    text, _ = screens.draw_screen(view)
    assert "Корт" not in text


async def test_a_name_cannot_break_out_of_the_draw(session: AsyncSession) -> None:
    view = await make_tournament(session, names=["</blockquote>", "Боря", "Вера", "Гена"])
    text, _ = screens.draw_screen(view)
    assert "&lt;/blockquote&gt;" in text
    assert text.count("</blockquote>") == len(view.rounds)


async def test_the_draw_of_a_big_field_still_fits_a_message(session: AsyncSession) -> None:
    """Twenty-four players make 138 matches, which is more than Telegram takes at once."""
    names = [f"Александр {number}" for number in range(1, 25)]
    view = await make_tournament(session, names=names)
    text, markup = screens.draw_screen(view)

    shown = text.count("<b>Раунд ")
    assert visible_length(text) <= 4000
    assert text.count("</") <= 100
    assert 0 < shown < len(view.rounds)
    assert f"…и ещё {len(view.rounds) - shown} " in text
    assert Action.REROLL in actions(markup)


def test_visible_length_ignores_markup_and_counts_emoji_twice() -> None:
    assert visible_length("<b>Аня</b> &amp; 🔵") == len("Аня & ") + 2


async def test_names_of_the_longest_kind_still_fit(session: AsyncSession) -> None:
    """The second round does not fit next to the first: say so, without an empty block."""
    names = [f"{number:02}" + "я" * 98 for number in range(1, 25)]
    view = await make_tournament(session, names=names)
    text, _ = screens.draw_screen(view)

    assert visible_length(text) <= 4000
    assert "expandable" not in text
    assert "…и ещё 22 раунда" in text


async def test_mexicano_draw_shows_only_the_first_round(session: AsyncSession) -> None:
    view = await make_tournament(session, fmt=Format.MEXICANO, rounds=3)
    text, _ = screens.draw_screen(view)
    assert "Раундов: 3" in text
    assert "Корт 1" in text
