"""Every account, and binding players to them on someone else's behalf."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from padel_tour import repositories
from padel_tour.services.errors import (
    ForbiddenError,
    PlayerNotFoundError,
)
from padel_tour.services.invites import claim_player, release_player
from padel_tour.services.permissions import is_admin
from padel_tour.services.views import View

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


logger = logging.getLogger(__name__)


class Identified(View):
    """One way somebody signs in: which provider, and who they are there."""

    provider: str
    external_id: str


class Held(View):
    """A player this account holds: enough to name them, and enough to let them go."""

    id: uuid.UUID
    name: str
    group_name: str


class AccountView(View):
    """An account as an administrator needs to see it.

    Carries the ways in, because "who is this" is unanswerable without them: an account has
    a display name only if some integration happened to supply one, and most have none.
    """

    id: uuid.UUID
    display_name: str | None
    created_at: datetime
    identities: tuple[Identified, ...] = ()
    #: The players this account holds. Ids as well as names, because the screen that lists
    #: these is also the one that detaches them, and a name is not something to act on.
    players: tuple[Held, ...] = ()
    #: Last time a live session was used. Absent once they sign out everywhere — the honest
    #: answer, since signing out is what deletes the evidence.
    last_seen: datetime | None = None

    #: Whether the configuration lists this account, by either door.
    is_admin: bool = False


async def list_accounts(
    session: AsyncSession, *, limit: int = 50, offset: int = 0
) -> list[AccountView]:
    """Every account, newest first, with the ways in and when they were last here.

    Three queries whatever the page size — accounts, then identities and last-seen in bulk.
    Reading either through a relationship per row is the N+1 the repository layer exists to
    prevent, and an admin list is exactly where it would first be felt.
    """
    rows = await repositories.all_accounts(session, limit=limit, offset=offset)
    ids = [row.id for row in rows]
    identities = await repositories.identities_of(session, ids)
    seen = await repositories.last_seen_of(session, ids)
    held = await repositories.players_of_accounts(session, ids)

    found: list[AccountView] = []
    for row in rows:
        found_view = AccountView(
            id=row.id,
            display_name=row.display_name,
            created_at=row.created_at,
            identities=tuple(
                Identified(provider=provider, external_id=external)
                for provider, external in identities.get(row.id, ())
            ),
            players=tuple(
                Held(id=player_id, name=name, group_name=group_name)
                for player_id, name, group_name in held.get(row.id, ())
            ),
            last_seen=seen.get(row.id),
            is_admin=await is_admin(session, row),
        )
        found.append(found_view)
    return found


async def attach_player(session: AsyncSession, player_id: uuid.UUID, account_id: uuid.UUID) -> None:
    """Bind a player to somebody else's account.

    The ordinary claim already takes whichever account it is told to; what an admin needs is
    a route to it that is not "be that person". The guards stay — a player already spoken for
    cannot be taken, and nobody plays as two people in one group — because those are what
    stop a slip from attaching one person's history to another.
    """
    account = await repositories.account_by_id(session, account_id)
    if account is None:
        raise ForbiddenError("no such account")
    await claim_player(session, player_id, account)
    logger.warning("admin attached player %s to account %s", player_id, account_id)


async def detach_player(session: AsyncSession, player_id: uuid.UUID) -> None:
    """Let go of a player on behalf of whoever holds them."""
    player = await repositories.player_by_id(session, player_id)
    if player is None:
        raise PlayerNotFoundError("that player no longer exists")
    if player.account_id is None:
        return
    holder = await repositories.account_by_id(session, player.account_id)
    if holder is None:  # pragma: no cover - the foreign key cascades
        raise PlayerNotFoundError("that player no longer exists")
    await release_player(session, player_id, holder)
    logger.warning("admin detached player %s from account %s", player_id, holder.id)


async def rename_account(
    session: AsyncSession, account_id: uuid.UUID, display_name: str | None
) -> None:
    """Say what an account is called, or stop saying.

    Most accounts get a name for free: the integrations that know one pass it, and a blank
    is filled the next time its owner turns up. Email accounts never get one — an address is
    not a name — and that is what this is for.

    Blank clears it. A wrong name is worse than none, and refusing to remove one would make
    a typo permanent.
    """
    account = await repositories.account_by_id(session, account_id)
    if account is None:
        raise ForbiddenError("no such account")
    account.display_name = (display_name or "").strip() or None
    await session.flush()
    logger.warning("admin renamed account %s to %r", account_id, account.display_name)
