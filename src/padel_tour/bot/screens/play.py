"""During a round: the draw, the live round and the two steps of entering a score."""

from __future__ import annotations

from typing import TYPE_CHECKING

from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from padel_tour.bot.callbacks import Action, Screen, confirm, court, plain, points, show, winner
from padel_tour.bot.screens.base import Rendered, esc, nav, visible_length
from padel_tour.bot.screens.standings import table_screen
from padel_tour.bot.wording import format_label, noun, tr
from padel_tour.engine import Format

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from padel_tour.services import RoundView, TournamentView

#: The two sides of a court, the same in the draw, the live round and the score buttons.
SIDE_A = "🔵"
SIDE_B = "🟠"

#: Room for the rounds of a draw. Telegram's limit is 4096; the rest is left for the title,
#: the "and N more" line and the note flashed above the message.
DRAW_BUDGET = 3800


def draw_screen(view: TournamentView) -> Rendered:
    """The draw, before a single point is played."""
    lines = [tr("draw.title", format=format_label(view.format)), ""]
    if view.format is Format.AMERICANO:
        lines.extend(_schedule(view.rounds))
    else:
        lines.append(tr("draw.rounds", total=view.total_rounds))
        lines.append("")
        lines.append(_quote(_matches(view.rounds[0])))

    builder = InlineKeyboardBuilder()
    builder.row(
        *nav((tr("draw.reroll"), plain(Action.REROLL)), (tr("draw.go"), show(Screen.ROUND)))
    )
    return "\n".join(lines), builder.as_markup()


def _schedule(rounds: Sequence[RoundView]) -> list[str]:
    """Every round of an Americano, folded after the first once there is more than one court.

    Four players have three short rounds, and hiding those would only cost a tap. Twelve have
    eleven rounds of three courts, which is several screens of scrolling before the buttons.
    """
    first, *later = rounds
    if len(first.matches) == 1:
        return [f"{_round_title(rnd)}\n{_quote(_matches(rnd))}\n" for rnd in rounds]

    opening = f"{_round_title(first)}\n{_quote(_matches(first))}\n"
    folded = _rounds_that_fit(later, DRAW_BUDGET - visible_length(opening))
    lines = [opening]
    if folded:
        lines.append(tr("draw.later", first=later[0].number, last=later[len(folded) - 1].number))
        lines.append(_quote("\n\n".join(folded), folded=True))
    if rest := len(later) - len(folded):
        lines.append(tr("draw.rest", rest=rest, rounds=noun("round", rest)))
    return lines


def _rounds_that_fit(rounds: Sequence[RoundView], budget: int) -> list[str]:
    """Rounds from the first on, for as long as Telegram accepts the message.

    A refused message would leave the organiser with no draw and no buttons, and twenty
    players are enough to get there. Each round is shown in full when it comes up anyway.
    """
    blocks: list[str] = []
    for rnd in rounds:
        block = f"{_round_title(rnd)}\n{_matches(rnd)}"
        budget -= visible_length(block) + 2
        if budget < 0:
            break
        blocks.append(block)
    return blocks


def _round_title(rnd: RoundView) -> str:
    return tr("draw.round", number=rnd.number)


def _quote(html: str, *, folded: bool = False) -> str:
    """The one piece of Telegram markup with a tint and a coloured bar; folded, it opens on a tap.

    Put whole rounds in one, never a quote per match: Telegram drops the formatting past a
    hundred entities.
    """
    return f"<blockquote{' expandable' if folded else ''}>{html}</blockquote>"


def _matches(rnd: RoundView) -> str:
    """A round's matches: a pair per line, each side with its own colour.

    Telegram has no coloured text, so circles tell the sides apart. The only court there is
    needs no number.
    """
    blocks = []
    for match in rnd.matches:
        lines = [tr("match.court", court=match.court)] if len(rnd.matches) > 1 else []
        for mark, team, score in (
            (SIDE_A, match.team_a, match.score_a),
            (SIDE_B, match.team_b, match.score_b),
        ):
            suffix = f" · <b>{score}</b>" if match.played else ""
            lines.append(f"{_pair(mark, team)}{suffix}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def _pair(mark: str, team: Iterable[str]) -> str:
    return f"{mark} {' + '.join(esc(name) for name in team)}"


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
        _quote(_matches(rnd)),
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

    lines = [
        tr("score.court_round", court=court_no, number=rnd.number),
        "",
        _pair(SIDE_A, match.team_a),
        _pair(SIDE_B, match.team_b),
        "",
        tr("score.who_won"),
    ]

    builder = InlineKeyboardBuilder()
    for side, mark, team in (("a", SIDE_A, match.team_a), ("b", SIDE_B, match.team_b)):
        label = f"{mark} {' + '.join(team)}"
        builder.row(InlineKeyboardButton(text=label, callback_data=winner(side)))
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
