"""Telling somebody who has signed in from a browser that merely holds a session."""

from __future__ import annotations

from typing import TYPE_CHECKING

from padel_tour import repositories

from .actors import System, identified
from .errors import NotSignedInError

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.db import Account

    from .actors import Actor


async def is_guest(session: AsyncSession, account: Account) -> bool:
    """Is this a browser that started a tournament without signing in?

    A guest is an account with no way of signing in to it: only the cookie reaches it, so
    nothing stored on the row has to say so.
    """
    return not await repositories.identity_providers_of(session, account.id)


async def require_signed_in(session: AsyncSession, actor: Actor) -> None:
    """Somebody who has said who they are, which a guest has not.

    A guest runs the tournaments they started and nothing else. Everything that adds rows
    without a limit, or ties a person to a name, asks for this first.
    """
    if actor is System:
        return
    if await is_guest(session, identified(actor)):
        raise NotSignedInError("sign in to do this")
