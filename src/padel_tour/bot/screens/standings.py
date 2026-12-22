"""The leaderboard: while playing, at the end, and under the chart."""

from __future__ import annotations

from typing import TYPE_CHECKING

from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from padel_tour.bot.callbacks import Action, Screen, confirm, plain, show, story
from padel_tour.bot.screens.base import MEDALS, PODIUM, Rendered, esc, nav
from padel_tour.bot.wording import tr
from padel_tour.settings import base_url, invite_url, mini_app_url

if TYPE_CHECKING:
    from padel_tour.services import TournamentView

#: Longest name the table shows in full. Wider and the columns stop fitting a phone.
NAME_WIDTH = 11

#: Tags on the links the ending carries, so the admin funnel can count what each brings in.
PODIUM_SOURCE = "podium"
RESULTS_SOURCE = "results"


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
    player, points, diff = tr("table.player"), tr("table.points"), tr("table.diff")
    return f"<code>{'':>2}  {player:<{NAME_WIDTH}} {points:>4} {diff:>5}</code>"


def table_screen(view: TournamentView) -> Rendered:
    """The leaderboard while play is going on."""
    if view.finished:
        return finish_screen(view)

    played = sum(1 for rnd in view.rounds if rnd.complete)
    lines = [
        tr("table.title", played=played, total=view.total_rounds),
        "",
        _table_header(),
        *_standing_lines(view),
    ]

    builder = InlineKeyboardBuilder()
    builder.row(
        *nav((tr("nav.to_round"), show(Screen.ROUND)), (tr("nav.chart"), show(Screen.CHART)))
    )
    builder.row(*nav((tr("nav.finish"), confirm(Action.FINISH))))
    return "\n".join(lines), builder.as_markup()


def finish_screen(view: TournamentView) -> Rendered:
    """The ending, and it should feel like one.

    A tournament that stops by quietly greying out its buttons is an anticlimax after two
    hours on court. So: the winner is named on their own line, the podium is called out, and
    everybody else is still listed — seven of the eight also turned up.
    """
    table = view.standings
    lines = [tr("finish.title"), ""]

    if table:
        champion = table[0]
        lines.append(tr("finish.winner", name=esc(champion.name), points=champion.points_for))
        lines.append("")

    lines.append(_table_header())
    lines.extend(_standing_lines(view))

    if len(table) > PODIUM:
        # The people who did not make the podium are the reason there was a tournament.
        lines.append("")
        lines.append(tr("finish.thanks", count=len(table)))

    builder = InlineKeyboardBuilder()
    builder.row(
        *nav((tr("nav.chart"), show(Screen.CHART)), (tr("nav.history"), show(Screen.HISTORY)))
    )
    builder.row(*nav((tr("nav.home"), show(Screen.HOME))))
    # The people who just played are the likeliest to run one for another crowd. Tagged
    # apart from the card, so the funnel can tell the two channels apart.
    builder.row(InlineKeyboardButton(text=tr("podium.invite"), url=invite_url(RESULTS_SOURCE)))
    return "\n".join(lines), builder.as_markup()


def confirm_finish(view: TournamentView) -> Rendered:
    """Ending a tournament early is fine, but it should not happen by a stray tap."""
    played = sum(1 for rnd in view.rounds if rnd.complete)
    lines = [
        tr("finish.confirm_title"),
        "",
        tr("finish.confirm_body", played=played, total=view.total_rounds),
    ]
    builder = InlineKeyboardBuilder()
    builder.row(
        *nav((tr("finish.yes"), plain(Action.FINISH)), (tr("finish.no"), show(Screen.TABLE)))
    )
    return "\n".join(lines), builder.as_markup()


def chart_caption(view: TournamentView) -> Rendered:
    """What goes under the picture.

    Short on purpose. A caption is capped at 1024 characters, which an eight-player table
    fits inside and a twenty-four-player one does not — so rather than have the screen work
    for small groups and silently truncate for large ones, it always shows the top three and
    points at the full table, which is one button away.
    """
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    lines = [tr("chart.title"), "", tr("chart.subtitle"), ""]
    lines.extend(
        f"{medals.get(row.rank, row.rank)} {esc(row.name)} — {row.points_for}"
        for row in view.standings[:PODIUM]
    )

    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text=tr("chart.open"), url=mini_app_url(f"t_{view.id}")))
    if view.finished:
        builder.row(
            *nav((tr("nav.table"), show(Screen.TABLE)), (tr("nav.home"), show(Screen.HOME)))
        )
    else:
        builder.row(
            *nav((tr("nav.to_round"), show(Screen.ROUND)), (tr("nav.table"), show(Screen.TABLE)))
        )
    return "\n".join(lines), builder.as_markup()


def podium_caption(view: TournamentView, *, with_story: bool = True) -> Rendered:
    """What goes under the final card: who won, their card for Stories, two ways out of this chat.

    The card is what gets forwarded, so its buttons are written for whoever receives it: the
    full table on the site, which opens for anyone holding the link, and the bot for a group
    of their own. Both carry a tag, which is how the funnel tells this channel apart.

    The Stories button is for the chat itself, and goes once the card has been posted.
    """
    text = tr("podium.caption", name=esc(view.standings[0].name))
    builder = InlineKeyboardBuilder()
    if with_story:
        builder.row(InlineKeyboardButton(text=tr("podium.story"), callback_data=story(view.id)))
    builder.row(
        InlineKeyboardButton(
            text=tr("podium.table"), url=f"{base_url()}/t/{view.id}?src={PODIUM_SOURCE}"
        )
    )
    builder.row(InlineKeyboardButton(text=tr("podium.invite"), url=invite_url(PODIUM_SOURCE)))
    return text, builder.as_markup()
