"""Tournaments started by somebody who has not signed in.

A guest is an ordinary account with no identity attached: nothing leads back to it but the
session cookie of the browser that made it. That is the whole mechanism. The guest owns a
group made for the occasion and organises the tournament in it, so every rule about who may
score or finish applies unchanged, and a link to the tournament grants nothing.

What a guest may not do is written down in ``signed_in.require_signed_in``.
"""

from __future__ import annotations

import secrets
from datetime import timedelta
from typing import TYPE_CHECKING

from padel_tour import repositories
from padel_tour.db import Account, Player
from padel_tour.engine import DuplicatePlayerError

from .actors import Anonymous
from .errors import TooManyStartsError
from .groups import create_group
from .growth import GUEST_SOURCE, guest_source
from .signed_in import is_guest
from .tournaments import start_tournament

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime

    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.engine import TournamentConfig

    from .views import TournamentView

#: How many tournaments one account may start from names alone in an hour. A person who keeps
#: redoing a misspelt roster fits; a loop does not.
PER_ACCOUNT_PER_HOUR = 10

#: How many **all strangers together** may start in an hour.
#:
#: Shared for the reason ``feedback.ANONYMOUS_PER_HOUR`` is: nothing here knows an address
#: worth trusting. A flood therefore turns other strangers away until the hour is over, and
#: the refusal points them to the bot. Signed-in people are not affected.
GUESTS_PER_HOUR = 60


async def new_guest(session: AsyncSession) -> Account:
    """An account for a browser we know nothing about."""
    return await repositories.save(session, Account())


async def quick_start(
    session: AsyncSession,
    names: Sequence[str],
    config: TournamentConfig,
    *,
    account: Account,
    now: datetime,
    source: str | None = None,
    seed: int | None = None,
) -> TournamentView:
    """Draw a tournament from a list of names.

    Each gets a group of its own rather than reusing the last one: a group runs one
    tournament at a time, and an abandoned game must not stand in the way of the next.
    """
    roster = [name.strip() for name in names]
    _refuse_repeats(roster)

    guest = await is_guest(session, account)
    await _refuse_floods(session, account, guest=guest, since=now - timedelta(hours=1))

    group = await create_group(
        session,
        # Group names are unique across the whole site, hence the tail.
        f"Padel {now:%d.%m.%Y} · {secrets.token_hex(4)}",
        owner_account_id=account.id,
        source=guest_source(source) if guest else source,
    )
    players = [
        await repositories.save(session, Player(group_id=group.id, name=name)) for name in roster
    ]
    return await start_tournament(
        session, group.id, [player.id for player in players], config, actor=account, seed=seed
    )


async def adopt_guest(
    session: AsyncSession, visitor: Account | Anonymous, account: Account
) -> None:
    """Hand what a guest started to the account the same browser has just signed in to."""
    if isinstance(visitor, Anonymous) or visitor.id == account.id:
        return
    if not await is_guest(session, visitor):
        return
    await repositories.move_account_rows(session, visitor.id, account.id)
    await repositories.drop_account(session, visitor)


def _refuse_repeats(roster: Sequence[str]) -> None:
    """Two people called the same cannot be told apart on a court.

    Case is ignored, because "аня" and "Аня" in one list is a slip rather than two people.
    """
    seen: set[str] = set()
    for name in roster:
        if name.casefold() in seen:
            raise DuplicatePlayerError(f"repeated in the roster: {name}", name=name)
        seen.add(name.casefold())


async def _refuse_floods(
    session: AsyncSession, account: Account, *, guest: bool, since: datetime
) -> None:
    if guest:
        await repositories.lock_guest_starts(session)
        total = await repositories.count_groups_since(session, since, source_prefix=GUEST_SOURCE)
        if total >= GUESTS_PER_HOUR:
            raise TooManyStartsError("too many tournaments started without signing in this hour")
    if (
        await repositories.count_groups_since(session, since, owner_id=account.id)
        >= PER_ACCOUNT_PER_HOUR
    ):
        raise TooManyStartsError("too many tournaments started this hour — try again later")


__all__ = [
    "GUESTS_PER_HOUR",
    "PER_ACCOUNT_PER_HOUR",
    "adopt_guest",
    "new_guest",
    "quick_start",
]
