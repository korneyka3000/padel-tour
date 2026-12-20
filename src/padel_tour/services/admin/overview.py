"""Questions across every group: how big it all is, and every tournament there is."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from padel_tour import repositories
from padel_tour.db import PROVIDER_EMAIL, PROVIDER_TELEGRAM
from padel_tour.services.tournaments.shaping import to_summary
from padel_tour.services.views import TournamentSummary, View

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


logger = logging.getLogger(__name__)


class Totals(View):
    """The size of the whole thing, for the one screen that asks."""

    accounts: int
    groups: int
    players: int
    tournaments: int


async def totals(session: AsyncSession) -> Totals:
    return Totals(
        accounts=await repositories.count_accounts(session),
        groups=await repositories.count_groups(session),
        players=await repositories.count_players(session),
        tournaments=await repositories.count_all_tournaments(session),
    )


#: The providers an identity can carry, for a screen that has to name them.
PROVIDERS = (PROVIDER_TELEGRAM, PROVIDER_EMAIL)


async def all_tournaments(
    session: AsyncSession, *, limit: int = 50, offset: int = 0
) -> list[TournamentSummary]:
    """Every tournament there is, newest first, with the group named on each line.

    The same summary the group archive and "my tournaments" use, so an admin reading the
    list sees exactly what the people in it see, plus which group it belongs to.
    """
    rows = await repositories.all_tournaments(session, limit=limit, offset=offset)
    names = await repositories.group_names(session, {row.group_id for row in rows})
    return [to_summary(row, group_name=names.get(row.group_id)) for row in rows]
