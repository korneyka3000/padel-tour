"""Moving between screens without changing anything."""

from __future__ import annotations

from typing import TYPE_CHECKING

from padel_tour.bot import screens
from padel_tour.bot.callbacks import Screen
from padel_tour.services import list_tournaments

from .setup import setup_screen, squad, who_plays
from .shared import (
    HISTORY_LIMIT,
    NOTHING,
    Outcome,
    active_or_last,
    drafts,
    home,
    require_active,
    round_outcome,
)

if TYPE_CHECKING:
    import uuid

    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.services.actors import ChatMember


async def show(
    session: AsyncSession, raw: str, chat_id: int, group_id: uuid.UUID, actor: ChatMember
) -> Outcome:
    """Navigate. Unknown screen names come from stale messages and simply do nothing."""
    try:
        screen = Screen(raw)
    except ValueError:
        return NOTHING

    lobby = await _show_lobby(session, screen, chat_id, group_id, actor)
    if lobby is not None:
        return lobby
    return await _show_tournament(session, screen, group_id)


async def _show_lobby(
    session: AsyncSession,
    screen: Screen,
    chat_id: int,
    group_id: uuid.UUID,
    actor: ChatMember,
) -> Outcome | None:
    """Screens that exist whether or not a tournament is running."""
    match screen:
        case Screen.HOME:
            drafts.clear(chat_id)
            return await home(session, group_id), None, ""
        case Screen.SQUAD:
            return await squad(session, group_id, actor)
        case Screen.ROSTER:
            return await who_plays(session, chat_id, group_id)
        case Screen.SETUP:
            return await setup_screen(session, chat_id, group_id)
        case Screen.HISTORY:
            entries = await list_tournaments(session, group_id, limit=HISTORY_LIMIT)
            return screens.history_screen(entries), None, ""
    return None


async def _show_tournament(session: AsyncSession, screen: Screen, group_id: uuid.UUID) -> Outcome:
    """Screens that need a tournament to look at."""
    match screen:
        case Screen.DRAW:
            view = await require_active(session, group_id)
            return screens.draw_screen(view), view.id, ""
        case Screen.ROUND:
            return await round_outcome(session, group_id)
        case Screen.TABLE:
            view = await active_or_last(session, group_id)
            return screens.table_screen(view), view.id, ""
        case Screen.CHART:
            # Handled before dispatch, in on_press — it is a photo, and this function can
            # only return text. Falling through to the round screen would be a lie, so the
            # case is spelled out rather than left to the default.
            return NOTHING
    return NOTHING
