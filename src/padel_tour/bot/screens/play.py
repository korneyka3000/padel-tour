"""During a round: the draw, the live round and the two steps of entering a score."""

from __future__ import annotations

from typing import TYPE_CHECKING

from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from padel_tour.bot.callbacks import Action, Screen, confirm, court, plain, points, show, winner
from padel_tour.bot.screens.base import Rendered, esc, nav
from padel_tour.bot.screens.standings import table_screen
from padel_tour.bot.wording import format_label, tr
from padel_tour.engine import Format

if TYPE_CHECKING:
    from padel_tour.services import RoundView, TournamentView


def draw_screen(view: TournamentView) -> Rendered:
    """The draw, before a single point is played."""
    lines = [tr("draw.title", format=format_label(view.format)), ""]
    if view.format is Format.AMERICANO:
        for rnd in view.rounds:
            lines.append(tr("draw.round", number=rnd.number))
            lines.extend(_match_lines(rnd))
            lines.append("")
    else:
        lines.append(tr("draw.rounds", total=view.total_rounds))
        lines.append("")
        first = view.rounds[0]
        lines.extend(_match_lines(first))

    builder = InlineKeyboardBuilder()
    builder.row(
        *nav((tr("draw.reroll"), plain(Action.REROLL)), (tr("draw.go"), show(Screen.ROUND)))
    )
    return "\n".join(lines), builder.as_markup()


def _match_lines(rnd: RoundView) -> list[str]:
    lines = []
    for match in rnd.matches:
        left = " + ".join(esc(name) for name in match.team_a)
        right = " + ".join(esc(name) for name in match.team_b)
        score = f"  <b>{match.score_a}:{match.score_b}</b>" if match.played else ""
        lines.append(tr("match.line", court=match.court, left=left, right=right, score=score))
    return lines


def round_screen(view: TournamentView) -> Rendered:
    """The live screen: what is being played and where to put the scores.

    A Mexicano that has played its last planned round lands here with nothing left to draw
    and no automatic ending — the count was the organiser's plan, not the format's rule —
    so this is where "one more?" gets asked.
    """
    rnd = view.next_unfinished_round or view.current_round
    if rnd is None:
        return table_screen(view)

    if _plan_used_up(view):
        return _plan_done_screen(view)

    lines = [
        tr("round.title", number=rnd.number, total=view.total_rounds),
        tr("round.target", points=view.points_per_match),
        "",
        *_match_lines(rnd),
    ]

    builder = InlineKeyboardBuilder()
    for match in rnd.matches:
        if match.played:
            continue
        builder.row(
            InlineKeyboardButton(
                text=tr("round.score", court=match.court), callback_data=court(match.court)
            )
        )
    builder.row(*nav((tr("nav.table"), show(Screen.TABLE)), (tr("nav.chart"), show(Screen.CHART))))
    return "\n".join(lines), builder.as_markup()


def _plan_used_up(view: TournamentView) -> bool:
    """Every planned round drawn and played, and the tournament still open."""
    return (
        view.format is Format.MEXICANO
        and not view.finished
        and len(view.rounds) >= view.total_rounds
        and all(rnd.complete for rnd in view.rounds)
    )


def _plan_done_screen(view: TournamentView) -> Rendered:
    """The fork at the end of a Mexicano: one more, or that is the evening."""
    leader = view.standings[0]
    lines = [
        tr("round.plan_done", total=view.total_rounds),
        "",
        tr("round.leader", name=esc(leader.name), points=leader.points_for),
        tr("round.more_or_done"),
    ]

    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text=tr("round.extend"), callback_data=plain(Action.EXTEND)))
    builder.row(
        *nav((tr("nav.table"), show(Screen.TABLE)), (tr("nav.finish"), confirm(Action.FINISH)))
    )
    return "\n".join(lines), builder.as_markup()


def winner_screen(view: TournamentView, rnd: RoundView, court_no: int) -> Rendered:
    """Step one of entering a score: who won."""
    match = next(m for m in rnd.matches if m.court == court_no)
    left = " + ".join(esc(name) for name in match.team_a)
    right = " + ".join(esc(name) for name in match.team_b)

    lines = [
        tr("score.court_round", court=court_no, number=rnd.number),
        "",
        f"{left}",
        f"{right}",
        "",
        tr("score.who_won"),
    ]

    builder = InlineKeyboardBuilder()
    for side, team in (("a", match.team_a), ("b", match.team_b)):
        builder.row(InlineKeyboardButton(text=f"🏆 {' + '.join(team)}", callback_data=winner(side)))
    # An odd target cannot be split evenly, so a draw is arithmetically impossible.
    if view.points_per_match % 2 == 0:
        builder.row(InlineKeyboardButton(text=tr("score.draw"), callback_data=winner("draw")))
    builder.row(*nav((tr("nav.back"), plain(Action.CANCEL))))
    return "\n".join(lines), builder.as_markup()


def points_screen(view: TournamentView, court_no: int) -> Rendered:
    """Step two: how many points the winner took.

    Only scores that actually win are offered — below half the target the 'winner' lost.
    """
    target = view.points_per_match
    lowest = target // 2 + 1

    lines = [
        tr("score.court", court=court_no),
        "",
        tr("score.how_many", points=target),
    ]

    builder = InlineKeyboardBuilder()
    for value in range(lowest, target + 1):
        builder.button(text=str(value), callback_data=points(value))
    builder.adjust(4)
    builder.row(*nav((tr("nav.back"), plain(Action.CANCEL))))
    return "\n".join(lines), builder.as_markup()
