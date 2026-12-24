"""What we know about the person who is signed in, for showing to that person."""

from __future__ import annotations

# Runtime import on purpose: Pydantic resolves the annotations below when it builds the class.
import uuid
from typing import TYPE_CHECKING

from padel_tour import repositories
from padel_tour.db import PROVIDER_EMAIL, PROVIDER_TELEGRAM

from .views import View

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.db import Account


class PlaysAs(View):
    """One name on one group's roster that belongs to this account."""

    id: uuid.UUID
    name: str
    group_name: str


class Profile(View):
    """The answer to "who does the site think I am".

    The ways in are here because a name does not settle it: somebody who signed in by email
    and through the bot has two accounts, often under the same name, and only the way in
    tells them apart.
    """

    display_name: str | None
    email: str | None
    #: Telegram's own numeric id. We never store the @username, which can change hands.
    telegram_id: str | None
    plays_as: tuple[PlaysAs, ...]


async def profile_of(session: AsyncSession, account: Account) -> Profile:
    """The account's name, how it is reached, and the players it holds."""
    found = await repositories.identities_of(session, [account.id])
    ways_in = dict(found.get(account.id, ()))
    held = await repositories.players_with_groups(session, account.id)
    return Profile(
        display_name=account.display_name,
        email=ways_in.get(PROVIDER_EMAIL),
        telegram_id=ways_in.get(PROVIDER_TELEGRAM),
        plays_as=tuple(
            PlaysAs(id=player.id, name=player.name, group_name=group_name)
            for player, group_name in held
        ),
    )
