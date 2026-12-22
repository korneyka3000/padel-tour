"""Assembling a tournament: the roster, who is who, the options, and the draw."""

from __future__ import annotations

from typing import TYPE_CHECKING

from padel_tour.bot import screens
from padel_tour.bot.callbacks import OPEN_TO_ALL, Callback, parse_number, parse_player_id
from padel_tour.bot.wording import tr
from padel_tour.engine import Format, PairingPattern
from padel_tour.services import (
    claim_player,
    list_players,
    player_for_account,
    release_player,
    reroll_tournament,
    start_tournament,
)
from padel_tour.services.groups import deactivate_player, roster_access, set_roster_open

from .shared import NOTHING, Outcome, drafts, home, require_active, setup_view

if TYPE_CHECKING:
    import uuid

    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.services.actors import ChatMember


async def toggle(session: AsyncSession, raw: str, chat_id: int, group_id: uuid.UUID) -> Outcome:
    """Tick a player in or out. The screen must redraw, or the tick never appears."""
    draft = drafts.get(chat_id)
    player_id = parse_player_id(raw)
    if draft is None or player_id is None:
        return NOTHING

    draft.toggle(player_id)
    roster = await list_players(session, group_id)
    return screens.roster_screen(roster, draft.selected, draft.allowed_counts()), None, ""


async def setup_screen(session: AsyncSession, chat_id: int, group_id: uuid.UUID) -> Outcome:
    """Tournament options. Without a draft there is nothing to configure, so go back a step."""
    draft = drafts.get(chat_id)
    if draft is None:
        return await who_plays(session, chat_id, group_id)
    return setup_view(draft), None, ""


async def who_plays(session: AsyncSession, chat_id: int, group_id: uuid.UUID) -> Outcome:
    """The selection screen, with everybody already in.

    Starting from nobody made the organiser tick eight names to describe the ordinary
    evening — the whole group turning up. Starting from everybody makes the taps describe
    the exception instead, which is who could not make it.
    """
    roster = await list_players(session, group_id)
    draft = drafts.get(chat_id)
    if draft is None:
        draft = drafts.start(chat_id, group_id)
        draft.selected = {player.id for player in roster}
    return screens.roster_screen(roster, draft.selected, draft.allowed_counts()), None, ""


async def squad(session: AsyncSession, group_id: uuid.UUID, actor: ChatMember) -> Outcome:
    """The roster, and which of these names the person tapping already holds."""
    return await _squad(session, group_id, actor), None, ""


async def _squad(session: AsyncSession, group_id: uuid.UUID, actor: ChatMember) -> screens.Rendered:
    roster = await list_players(session, group_id)
    mine = await player_for_account(session, group_id, actor.account)
    access = await roster_access(session, group_id, actor=actor)
    return screens.squad_screen(roster, None if mine is None else mine.id, access)


async def open_roster(
    session: AsyncSession, raw: str, group_id: uuid.UUID, actor: ChatMember
) -> Outcome:
    """Let the whole chat edit the roster, or only its keeper again."""
    is_open = raw == OPEN_TO_ALL
    await set_roster_open(session, group_id, is_open=is_open, actor=actor)
    note = tr("note.roster_opened") if is_open else tr("note.roster_closed")
    return await _squad(session, group_id, actor), None, note


async def claim(session: AsyncSession, raw: str, group_id: uuid.UUID, actor: ChatMember) -> Outcome:
    """ "That one is me."

    The whole reason a personal history can exist: matches are recorded against a player,
    and until an account holds one there is nothing for "my statistics" to point at.
    """
    player_id = parse_player_id(raw)
    if player_id is None:
        return NOTHING
    player = await claim_player(session, player_id, actor.account, group_id=group_id)
    return await _squad(session, group_id, actor), None, tr("note.claimed", name=player.name)


async def release(
    session: AsyncSession, raw: str, group_id: uuid.UUID, actor: ChatMember
) -> Outcome:
    """The way back out of a mistap, which is what lets claiming be one tap."""
    player_id = parse_player_id(raw)
    if player_id is None:
        return NOTHING
    player = await release_player(session, player_id, actor.account)
    return await _squad(session, group_id, actor), None, tr("note.released", name=player.name)


async def drop(session: AsyncSession, raw: str, group_id: uuid.UUID, actor: ChatMember) -> Outcome:
    """Take somebody off the roster.

    Hidden, not deleted: the row carries every match they played, and dropping it would
    rewrite the group's history to say those games never happened. ``/add`` with the same
    name brings them back, which is why one tap is enough.
    """
    player_id = parse_player_id(raw)
    if player_id is None:
        return NOTHING
    player = await deactivate_player(session, player_id, actor=actor)
    return await _squad(session, group_id, actor), None, tr("note.dropped", name=player.name)


def setting(press: Callback, chat_id: int) -> Outcome:
    """Change one tournament option."""
    draft = drafts.get(chat_id)
    if draft is None:
        return NOTHING

    match press.arg:
        case "fmt":
            draft.format = Format(press.extra)
            # Americano schedules only certain player counts, so a switch can invalidate a
            # selection that was fine a moment ago. The roster screen says so plainly.
        case "pts" if (target := parse_number(press.extra)) is not None:
            draft.points_per_match = target
        case "pat":
            draft.pairing_pattern = PairingPattern(press.extra)
        case "rnd":
            current = draft.rounds or draft.default_rounds
            delta = {"+1": 1, "-1": -1}.get(press.extra, 0)
            draft.rounds = max(1, current + delta)

    if not draft.ready:
        return None, None, tr("note.roster_changed")
    return setup_view(draft), None, ""


async def begin(
    session: AsyncSession, chat_id: int, group_id: uuid.UUID, actor: ChatMember
) -> Outcome:
    """Draw the tournament and show it."""
    draft = drafts.get(chat_id)
    if draft is None:
        return await home(session, group_id), None, tr("note.start_over")
    if not draft.ready:
        return NOTHING

    roster = await list_players(session, group_id)
    order = [player.id for player in roster if player.id in draft.selected]
    view = await start_tournament(
        session,
        group_id,
        order,
        draft.config(),
        actor=actor,
    )
    drafts.clear(chat_id)
    return screens.draw_screen(view), view.id, tr("note.drawn")


async def reroll(session: AsyncSession, group_id: uuid.UUID, actor: ChatMember) -> Outcome:
    view = await require_active(session, group_id)
    view = await reroll_tournament(session, view.id, actor=actor)
    return screens.draw_screen(view), view.id, tr("note.rerolled")
