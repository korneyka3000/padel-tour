"""Where a tournament's Telegram messages are: the screen it owns and the chart it shows.

The coordinates live on the tournament row, so a restarted bot keeps redrawing the same
message instead of starting a new conversation. The bot asks here rather than reading the
row itself, so the rule that interfaces reach the database only through services holds for
this plumbing too.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from padel_tour import repositories

if TYPE_CHECKING:
    import uuid

    from sqlalchemy.ext.asyncio import AsyncSession


@dataclass(frozen=True)
class ChartSlot:
    """A tournament and the chart photo it has up, if any."""

    tournament_id: uuid.UUID
    message_id: int | None


async def remember_screen(
    session: AsyncSession, tournament_id: uuid.UUID, chat_id: int, message_id: int
) -> None:
    """Record which message belongs to this tournament."""
    row = await repositories.tournament_row(session, tournament_id)
    if row is not None:
        row.screen_chat_id = chat_id
        row.screen_message_id = message_id


async def screen_location(
    session: AsyncSession, tournament_id: uuid.UUID
) -> tuple[int, int] | None:
    """Where this tournament's live message is, if we have posted one."""
    row = await repositories.tournament_row(session, tournament_id)
    if row is None or row.screen_chat_id is None or row.screen_message_id is None:
        return None
    return row.screen_chat_id, row.screen_message_id


async def chart_slot(session: AsyncSession, tournament_id: uuid.UUID) -> ChartSlot | None:
    """This tournament's chart message. ``None`` if the tournament is gone."""
    row = await repositories.tournament_row(session, tournament_id)
    return None if row is None else ChartSlot(row.id, row.chart_message_id)


async def chart_on_show(session: AsyncSession, group_id: uuid.UUID) -> ChartSlot | None:
    """Whichever of the group's tournaments has a chart up, if any."""
    row = await repositories.tournament_showing_chart(session, group_id)
    return None if row is None else ChartSlot(row.id, row.chart_message_id)


async def set_chart_message(
    session: AsyncSession, tournament_id: uuid.UUID, message_id: int | None
) -> None:
    """Record the chart photo now up for this tournament, or that there is none."""
    row = await repositories.tournament_row(session, tournament_id)
    if row is not None:
        row.chart_message_id = message_id
