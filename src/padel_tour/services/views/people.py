"""Groups and players, and who plays well with whom."""

from __future__ import annotations

# Runtime imports on purpose: Pydantic resolves annotations when the class is built, and a
# name it cannot see turns into "PlayerView is not fully defined" at the first call rather
# than at import. `runtime-evaluated-base-classes` in pyproject.toml tells ruff so.
import uuid

from pydantic import Field, computed_field

from padel_tour.services.views.base import View


class GroupView(View):
    """A group, as everything above the database sees it.

    ``owner_account_id`` is internal — it is an account id, and no client has any use for it
    — so it is carried but never serialised. The alternative was a second near-identical
    class whose only job was to leave one field out, which is a duplicate with a standing
    invitation to drift.

    ``exclude`` is a serialisation setting, so the guarantee is only as good as nobody
    dumping this another way. That is what the test in ``tests/services/test_views.py``
    is for.
    """

    id: uuid.UUID
    name: str
    #: Who runs the roster and hands out invitations. Unset for groups made from the CLI.
    owner_account_id: uuid.UUID | None = Field(default=None, exclude=True)
    #: Not on the row — counted alongside it.
    player_count: int = 0


class PlayerView(View):
    """A player, which is a row and nothing more.

    Read off the ORM object rather than assembled field by field. Two hand-written mappers
    used to build this — one in ``groups``, one in ``invites`` — for four fields that mirror
    the table exactly; the only thing they could ever do was disagree.

    ``model_validate`` still **copies**. It is not the same as handing an adapter the ORM
    row: touching an attribute nobody loaded, on an instance whose session has closed, is a
    ``MissingGreenlet`` far from where it was caused — and the bot and the CLI call these
    functions directly, with no HTTP layer to keep a session open around them.
    """

    id: uuid.UUID
    group_id: uuid.UUID
    name: str
    is_active: bool

    #: Which account holds this player, if anybody does. Internal: an account id is not a
    #: client's business, and knowing one is not something roster membership should buy.
    account_id: uuid.UUID | None = Field(default=None, exclude=True)

    @computed_field
    @property
    def is_claimed(self) -> bool:
        """Whether a real person has attached themselves to this name.

        The fact, without the id. A roster needs it: an unclaimed player is a name somebody
        typed, and offering to invite a player who is already claimed is offering a button
        whose only outcome is a refusal from the server.
        """
        return self.account_id is not None


class Together(View):
    """How one player has fared alongside, or across the net from, another.

    The same shape answers both questions, because they are the same count from two sides:
    matches shared, and how many of them this player won. Which side of the net it was is the
    list it appears in, not a field.

    A win rate on its own is a trap at this scale — one match won together is 100% — so the
    count travels with it and the interface says both.
    """

    player_id: uuid.UUID
    name: str
    played: int
    won: int

    @computed_field
    @property
    def win_rate(self) -> float:
        return round(self.won / self.played, 3) if self.played else 0.0
