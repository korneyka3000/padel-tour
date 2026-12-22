"""Who is asking: an account, somebody pressing in a group's own chat, a stranger, or us."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

from .errors import NotSignedInError

if TYPE_CHECKING:
    import uuid

    from padel_tour.db import Account


class Anonymous:
    """Nobody is signed in.

    Distinct from :data:`System` on purpose, and the distinction is the whole point. Both
    are "no account", but one is us and one is a stranger, and collapsing them into ``None``
    would mean every unauthenticated request arrived with the privileges of a migration.
    """

    __slots__ = ()

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return "ANONYMOUS"


@dataclass(frozen=True, slots=True)
class ChatMember:
    """An account acting from inside a group's own chat.

    Being able to press a button there is proof of membership: Telegram decides who is in
    the chat. The web has no such proof — an account that merely knows the group's id is a
    stranger — so only the bot may build one of these, and only for the group behind the
    chat the update came from.
    """

    account: Account
    group_id: uuid.UUID

    @property
    def id(self) -> uuid.UUID:
        return self.account.id


#: A request that carries no account at all. Fails every check.
ANONYMOUS: Final = Anonymous()

#: A caller with no account *because it is us*: the CLI, a migration, a test fixture.
#: Trusted. Anything facing the outside world passes a real account or :data:`ANONYMOUS`.
System = None

#: Somebody a service function may record as having done something, or :data:`System`.
type Caller = "Account | ChatMember | None"

#: Who is asking.
type Actor = "Account | ChatMember | Anonymous | None"


def identified(actor: Actor) -> Account:
    """The account behind a check, or a refusal.

    Callers let :data:`System` through before reaching this, so anything still ``None`` here
    is a programming error rather than a stranger — and both are better refused than trusted.
    """
    if actor is None or isinstance(actor, Anonymous):
        raise NotSignedInError("sign in to see this")
    return actor.account if isinstance(actor, ChatMember) else actor


def in_chat_of(actor: Actor, group_id: uuid.UUID) -> bool:
    """Is this somebody pressing buttons in this very group's chat?"""
    return isinstance(actor, ChatMember) and actor.group_id == group_id
