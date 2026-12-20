"""The leaderboard: while playing, at the end, and under the chart."""

from __future__ import annotations

from typing import TYPE_CHECKING

from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from padel_tour.bot.callbacks import Action, Screen, confirm, plain, show
from padel_tour.bot.screens.base import MEDALS, PODIUM, Rendered, esc, nav
from padel_tour.settings import mini_app_url

if TYPE_CHECKING:
    from padel_tour.services import TournamentView

#: Longest name the table shows in full. Wider and the columns stop fitting a phone.
NAME_WIDTH = 11


def _standing_lines(view: TournamentView) -> list[str]:
    """The table, in columns that actually line up.

    Three attempts, and the reasons for the last one are the reasons the first two failed.

    ``<pre>`` aligns, because it is monospaced — but Telegram renders it as a code listing
    with a "copy" header bolted on, and wraps it once a line passes the chat width, which
    folded every row of an eight-player table in half on a phone.

    Proportional text has no header and no wrapping problem, and no alignment either: it
    turned the table into a list of sentences, which is what it looked like and not what it
    is. A table whose numbers do not stack is a table you cannot read down.

    So: inline ``<code>``, one span per row. Monospaced, therefore aligned, and without the
    block chrome — Telegram only draws the copy header for ``<pre>``. The medals sit
    *outside* the span, at the end of the line, because an emoji is double-width and one in
    the middle of a monospaced row throws every column after it out by a character.
    """
    lines = []
    for row in view.standings:
        name = row.name if len(row.name) <= NAME_WIDTH else row.name[: NAME_WIDTH - 1] + "…"
        cells = f"{row.rank:>2}  {name:<{NAME_WIDTH}} {row.points_for:>4} {row.diff:>+5}"
        medal = f" {MEDALS[row.rank]}" if row.rank in MEDALS else ""
        lines.append(f"<code>{esc(cells)}</code>{medal}")
    return lines


def _table_header() -> str:
    """Column names, in the same monospaced grid as the rows underneath them."""
    return f"<code>{'':>2}  {'игрок':<{NAME_WIDTH}} {'очки':>4} {'разн':>5}</code>"


def table_screen(view: TournamentView) -> Rendered:
    """The leaderboard while play is going on."""
    if view.finished:
        return finish_screen(view)

    played = sum(1 for rnd in view.rounds if rnd.complete)
    lines = [
        f"<b>Таблица</b> · сыграно {played} из {view.total_rounds}",
        "",
        _table_header(),
        *_standing_lines(view),
    ]

    builder = InlineKeyboardBuilder()
    builder.row(*nav(("🎾 К раунду", show(Screen.ROUND)), ("📈 График", show(Screen.CHART))))
    builder.row(*nav(("🏁 Завершить", confirm(Action.FINISH))))
    return "\n".join(lines), builder.as_markup()


def finish_screen(view: TournamentView) -> Rendered:
    """The ending, and it should feel like one.

    A tournament that stops by quietly greying out its buttons is an anticlimax after two
    hours on court. So: the winner is named on their own line, the podium is called out, and
    everybody else is still listed — seven of the eight also turned up.
    """
    table = view.standings
    lines = ["🏆 <b>Турнир завершён</b>", ""]

    if table:
        champion = table[0]
        lines.append(f"Победитель — <b>{esc(champion.name)}</b>, {champion.points_for} очков")
        lines.append("")

    lines.append(_table_header())
    lines.extend(_standing_lines(view))

    if len(table) > PODIUM:
        # The people who did not make the podium are the reason there was a tournament.
        lines.append("")
        lines.append(f"<i>Сыграли все {len(table)}. Спасибо каждому.</i>")

    builder = InlineKeyboardBuilder()
    builder.row(*nav(("📈 График", show(Screen.CHART)), ("📜 История", show(Screen.HISTORY))))
    builder.row(*nav(("🏠 В начало", show(Screen.HOME))))
    return "\n".join(lines), builder.as_markup()


def confirm_finish(view: TournamentView) -> Rendered:
    """Ending a tournament early is fine, but it should not happen by a stray tap."""
    played = sum(1 for rnd in view.rounds if rnd.complete)
    lines = [
        "<b>Завершить турнир?</b>",
        "",
        f"Сыграно {played} из {view.total_rounds}. Таблица останется как есть.",
    ]
    builder = InlineKeyboardBuilder()
    builder.row(*nav(("🏁 Да, завершить", plain(Action.FINISH)), ("← Нет", show(Screen.TABLE))))
    return "\n".join(lines), builder.as_markup()


def chart_caption(view: TournamentView) -> Rendered:
    """What goes under the picture.

    Short on purpose. A caption is capped at 1024 characters, which an eight-player table
    fits inside and a twenty-four-player one does not — so rather than have the screen work
    for small groups and silently truncate for large ones, it always shows the top three and
    points at the full table, which is one button away.
    """
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    lines = ["<b>Ход турнира</b>", "", "Места по раундам.", ""]
    lines.extend(
        f"{medals.get(row.rank, row.rank)} {esc(row.name)} — {row.points_for}"
        for row in view.standings[:PODIUM]
    )

    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="📊 Открыть график", url=mini_app_url(f"t_{view.id}")))
    if view.finished:
        builder.row(*nav(("📊 Таблица", show(Screen.TABLE)), ("🏠 В начало", show(Screen.HOME))))
    else:
        builder.row(*nav(("🎾 К раунду", show(Screen.ROUND)), ("📊 Таблица", show(Screen.TABLE))))
    return "\n".join(lines), builder.as_markup()
