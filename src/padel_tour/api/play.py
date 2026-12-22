"""Running a tournament from the browser.

Transport only. Every rule these routes enforce is enforced one layer down, inside the
service functions, because the bot calls those directly and must not be able to skip a check
by not going through HTTP. Nothing here decides anything; it turns a request into one call
and the answer into JSON.

Each write answers with the **whole tournament**. A score changes the standings, the chart,
and — in a Mexicano — who plays whom next; sending back the one match would only force a
second request for what the server has just finished computing.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from padel_tour.db import Account, utc_now
from padel_tour.engine import ResultAlreadyRecordedError
from padel_tour.services import (
    TournamentView,
    advance_round,
    amend_score,
    extend_tournament,
    finish_tournament,
    new_guest,
    open_session,
    quick_start,
    record_score,
    reroll_tournament,
    start_tournament,
    viewing,
)

from .deps import (
    API_PREFIX,
    CurrentAccount,
    RequiredAccount,
    Session,
    SignedInAccount,
    hand_over,
)
from .schemas import NewScore, NewTournament, QuickTournament, Tournament

router = APIRouter(prefix=API_PREFIX, tags=["play"])


async def _rendered(session: AsyncSession, view: TournamentView, actor: Account) -> Tournament:
    """A tournament plus where this caller stands in it.

    Every write goes out through here, so no route can forget the part that decides which
    buttons the next screen is allowed to draw.
    """
    return view.seen_by(await viewing(session, actor, view))


@router.post("/groups/{group_id}/tournaments", status_code=status.HTTP_201_CREATED)
async def draw_tournament(
    group_id: uuid.UUID, body: NewTournament, session: Session, actor: SignedInAccount
) -> Tournament:
    """Draw a tournament for a group. Whoever draws it organises it.

    The roster is validated by the engine, which is the only place that knows an Americano
    needs a multiple of four and can say so in a sentence an organiser can act on.
    """
    view = await start_tournament(session, group_id, body.player_ids, body.config(), actor=actor)
    return await _rendered(session, view, actor)


@router.post("/play", status_code=status.HTTP_201_CREATED)
async def play_now(
    body: QuickTournament, session: Session, response: Response, visitor: CurrentAccount
) -> Tournament:
    """Names in, tournament out. Open to a stranger.

    A stranger leaves with a session, which is what lets this browser and no other enter the
    scores. The link to the tournament carries nothing of the kind.
    """
    account = visitor if isinstance(visitor, Account) else None
    if account is None:
        account = await new_guest(session)
        hand_over(response, await open_session(session, account))
    view = await quick_start(
        session, body.names, body.config(), account=account, source=body.source, now=utc_now()
    )
    return await _rendered(session, view, account)


@router.post("/tournaments/{tournament_id}/reroll")
async def redraw(tournament_id: uuid.UUID, session: Session, actor: RequiredAccount) -> Tournament:
    """Redraw before the first result. The engine refuses once play has started."""
    view = await reroll_tournament(session, tournament_id, actor=actor)
    return await _rendered(session, view, actor)


@router.put("/tournaments/{tournament_id}/rounds/{round_no}/courts/{court}")
async def put_score(
    tournament_id: uuid.UUID,
    round_no: int,
    court: int,
    body: NewScore,
    session: Session,
    actor: RequiredAccount,
) -> Tournament:
    """Set this match's score, first time or correcting it.

    One verb for what the service layer splits in two. ``record_score`` refuses a match that
    already has a result — a guard the bot needs, where the same button can be pressed twice
    — but a phone showing the current score is not entering it twice, it is entering what it
    now says. Which of the two applies is a fact about stored state, so the server reads it
    rather than making the client declare it.

    Read **under the tournament's lock**, by trying the first-time write and falling back.
    Checking beforehand, outside the lock, is a race: two phones on one court both see an
    empty match, both choose "record", and the second is refused with "already scored" for
    doing exactly what this verb promises. The engine raises before anything is written, so
    the fallback starts from a clean session.
    """
    score = {"round_no": round_no, "court": court, "score_a": body.score_a, "score_b": body.score_b}
    try:
        view = await record_score(session, tournament_id, **score, actor=actor)
    except ResultAlreadyRecordedError:
        view = await amend_score(session, tournament_id, **score, actor=actor)
    return await _rendered(session, view, actor)


@router.post("/tournaments/{tournament_id}/next-round")
async def next_round(
    tournament_id: uuid.UUID, session: Session, actor: RequiredAccount
) -> Tournament:
    """Draw the next Mexicano round from the standing as it now is."""
    view = await advance_round(session, tournament_id, actor=actor)
    return await _rendered(session, view, actor)


@router.post("/tournaments/{tournament_id}/rounds")
async def add_round(
    tournament_id: uuid.UUID, session: Session, actor: RequiredAccount
) -> Tournament:
    """Plan one more round. Mexicano only — an Americano's length is its format."""
    view = await extend_tournament(session, tournament_id, actor=actor)
    return await _rendered(session, view, actor)


@router.post("/tournaments/{tournament_id}/finish")
async def finish(tournament_id: uuid.UUID, session: Session, actor: RequiredAccount) -> Tournament:
    """End it wherever it stands. Eleven rounds is two and a half hours; people leave."""
    view = await finish_tournament(session, tournament_id, actor=actor)
    return await _rendered(session, view, actor)


__all__ = ["router"]
