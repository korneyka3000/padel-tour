"""During a round: the draw, the live round and the two steps of entering a score."""

from __future__ import annotations

from typing import TYPE_CHECKING

from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from padel_tour.bot.callbacks import Action, Screen, confirm, court, plain, points, show, winner
from padel_tour.bot.screens.base import Rendered, esc, nav
from padel_tour.bot.screens.standings import table_screen
from padel_tour.bot.wording import FORMAT_LABEL
from padel_tour.engine import Format

if TYPE_CHECKING:
    from padel_tour.services import RoundView, TournamentView


def draw_screen(view: TournamentView) -> Rendered:
    """The draw, before a single point is played."""
    lines = [f"<b>Жеребьёвка — {FORMAT_LABEL[view.format]}</b>", ""]
    if view.format is Format.AMERICANO:
        for rnd in view.rounds:
            lines.append(f"<b>Раунд {rnd.number}</b>")
            lines.extend(_match_lines(rnd))
            lines.append("")
    else:
        lines.append(f"Раундов: {view.total_rounds}")
        lines.append("")
        first = view.rounds[0]
        lines.extend(_match_lines(first))

    builder = InlineKeyboardBuilder()
    builder.row(*nav(("🎲 Пересдать", plain(Action.REROLL)), ("▶️ Поехали", show(Screen.ROUND))))
    return "\n".join(lines), builder.as_markup()


def _match_lines(rnd: RoundView) -> list[str]:
    lines = []
    for match in rnd.matches:
        left = " + ".join(esc(name) for name in match.team_a)
        right = " + ".join(esc(name) for name in match.team_b)
        score = f"  <b>{match.score_a}:{match.score_b}</b>" if match.played else ""
        lines.append(f"Корт {match.court}: {left} — {right}{score}")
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
        f"<b>Раунд {rnd.number} из {view.total_rounds}</b>",
        f"<i>матч до {view.points_per_match} очков</i>",
        "",
        *_match_lines(rnd),
    ]

    builder = InlineKeyboardBuilder()
    for match in rnd.matches:
        if match.played:
            continue
        builder.row(
            InlineKeyboardButton(
                text=f"✍️ Счёт — корт {match.court}", callback_data=court(match.court)
            )
        )
    builder.row(*nav(("📊 Таблица", show(Screen.TABLE)), ("📈 График", show(Screen.CHART))))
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
        f"<b>Сыграно {view.total_rounds} из {view.total_rounds}</b>",
        "",
        f"Впереди <b>{esc(leader.name)}</b> — {leader.points_for}.",
        "Играем ещё раунд или заканчиваем?",
    ]

    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="➕ Ещё раунд", callback_data=plain(Action.EXTEND)))
    builder.row(*nav(("📊 Таблица", show(Screen.TABLE)), ("🏁 Завершить", confirm(Action.FINISH))))
    return "\n".join(lines), builder.as_markup()


def winner_screen(view: TournamentView, rnd: RoundView, court_no: int) -> Rendered:
    """Step one of entering a score: who won."""
    match = next(m for m in rnd.matches if m.court == court_no)
    left = " + ".join(esc(name) for name in match.team_a)
    right = " + ".join(esc(name) for name in match.team_b)

    lines = [
        f"<b>Корт {court_no}, раунд {rnd.number}</b>",
        "",
        f"{left}",
        f"{right}",
        "",
        "Кто выиграл?",
    ]

    builder = InlineKeyboardBuilder()
    for side, team in (("a", match.team_a), ("b", match.team_b)):
        builder.row(InlineKeyboardButton(text=f"🏆 {' + '.join(team)}", callback_data=winner(side)))
    # An odd target cannot be split evenly, so a draw is arithmetically impossible.
    if view.points_per_match % 2 == 0:
        builder.row(InlineKeyboardButton(text="🤝 Ничья", callback_data=winner("draw")))
    builder.row(*nav(("← Назад", plain(Action.CANCEL))))
    return "\n".join(lines), builder.as_markup()


def points_screen(view: TournamentView, court_no: int) -> Rendered:
    """Step two: how many points the winner took.

    Only scores that actually win are offered — below half the target the 'winner' lost.
    """
    target = view.points_per_match
    lowest = target // 2 + 1

    lines = [
        f"<b>Корт {court_no}</b>",
        "",
        f"Сколько очков у победителей? Матч до {target}.",
    ]

    builder = InlineKeyboardBuilder()
    for value in range(lowest, target + 1):
        builder.button(text=str(value), callback_data=points(value))
    builder.adjust(4)
    builder.row(*nav(("← Назад", plain(Action.CANCEL))))
    return "\n".join(lines), builder.as_markup()
