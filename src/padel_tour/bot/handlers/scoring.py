"""Entering a result in two presses, and ending the tournament."""

from __future__ import annotations

from typing import TYPE_CHECKING

from padel_tour.bot import screens
from padel_tour.bot.wording import tr
from padel_tour.services import advance_round, finish_tournament, record_score

from .shared import Outcome, pending_score, require_active, round_outcome

if TYPE_CHECKING:
    import uuid

    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.services.actors import ChatMember


async def court(
    session: AsyncSession, group_id: uuid.UUID, chat_id: int, court_no: int, actor: ChatMember
) -> Outcome:
    """Step one: which court are we scoring.

    The court is remembered here rather than inferred later. Working it out at the next step
    would mean guessing, and with two courts in play the guess sends the score to the wrong
    match.
    """
    view = await require_active(session, group_id)
    rnd = view.next_unfinished_round
    if rnd is None:
        return screens.round_screen(view), view.id, ""
    if not any(match.court == court_no for match in rnd.matches):
        # Twelve players make three courts, eight make two, and the old message is still in
        # the chat with a button for the third. Nothing is wrong here worth an alert.
        return screens.round_screen(view), view.id, ""
    pending_score[chat_id, actor.id] = (court_no, "")
    return screens.winner_screen(view, rnd, court_no), view.id, ""


async def winner(
    session: AsyncSession, group_id: uuid.UUID, chat_id: int, side: str, actor: ChatMember
) -> Outcome:
    view = await require_active(session, group_id)
    rnd = view.next_unfinished_round
    if rnd is None:
        return screens.round_screen(view), view.id, ""

    pending = pending_score.get((chat_id, actor.id))
    if pending is None:
        # The court button is what selects a match; without it we would be guessing.
        return screens.round_screen(view), view.id, ""
    court_no = pending[0]

    if side == "draw":
        half = view.points_per_match // 2
        return await _apply_score(session, group_id, chat_id, court_no, half, half, actor)

    pending_score[chat_id, actor.id] = (court_no, side)
    return screens.points_screen(view, court_no), view.id, ""


async def points(
    session: AsyncSession, group_id: uuid.UUID, chat_id: int, value: int, actor: ChatMember
) -> Outcome:
    pending = pending_score.get((chat_id, actor.id))
    if pending is None:
        return await round_outcome(session, group_id)

    court_no, side = pending
    view = await require_active(session, group_id)

    # The keyboard only offers scores that win, so a number outside that range arrived from
    # somewhere else — an older message, a shorter match, a replayed press. Deriving the
    # loser's score from it anyway would file the declared winner as the loser and look like
    # a perfectly ordinary result. Checked here rather than in the engine: the engine sees
    # two numbers that add up correctly and has no way to know which side was called out.
    lowest = view.points_per_match // 2 + 1
    if not lowest <= value <= view.points_per_match:
        note = tr("note.score_range", lowest=lowest, points=view.points_per_match)
        return screens.points_screen(view, court_no), view.id, note

    loser = view.points_per_match - value
    score_a, score_b = (value, loser) if side == "a" else (loser, value)
    return await _apply_score(session, group_id, chat_id, court_no, score_a, score_b, actor)


async def _apply_score(
    session: AsyncSession,
    group_id: uuid.UUID,
    chat_id: int,
    court_no: int,
    score_a: int,
    score_b: int,
    actor: ChatMember,
) -> Outcome:
    """Record a score, then move the screen on to whatever comes next."""
    view = await require_active(session, group_id)
    rnd = view.next_unfinished_round
    if rnd is None:
        return screens.round_screen(view), view.id, ""

    view = await record_score(
        session,
        view.id,
        round_no=rnd.number,
        court=court_no,
        score_a=score_a,
        score_b=score_b,
        actor=actor,
    )
    pending_score.pop((chat_id, actor.id), None)

    if view.finished:
        return screens.table_screen(view), view.id, tr("note.finished")

    # A Mexicano cannot show the next round until it has been drawn from the new standing.
    if view.next_unfinished_round is None and len(view.rounds) < view.total_rounds:
        view = await advance_round(session, view.id, actor=actor)
        return screens.round_screen(view), view.id, tr("note.next_round")

    return screens.round_screen(view), view.id, tr("note.recorded")


async def finish(session: AsyncSession, group_id: uuid.UUID, actor: ChatMember) -> Outcome:
    view = await require_active(session, group_id)
    view = await finish_tournament(session, view.id, actor=actor)
    return screens.table_screen(view), view.id, tr("note.finished")
