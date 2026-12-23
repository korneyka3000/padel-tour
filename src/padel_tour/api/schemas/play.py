"""Running a tournament: what the browser sends."""

from __future__ import annotations

import uuid
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from padel_tour.engine import Format, PairingPattern, TournamentConfig

from .groups import MAX_NAME
from .tournaments import MAX_ROUNDS

#: More than a big club evening. Only here so that one request cannot make thousands of rows.
MAX_GUEST_PLAYERS = 48

#: Far above any match anybody plays, far below what the column holds.
MAX_POINTS = 100


class Rules(BaseModel):
    """What a tournament is played by, whoever is playing."""

    format: Format
    points_per_match: int = Field(default=24, ge=2, le=MAX_POINTS)
    pairing_pattern: PairingPattern = PairingPattern.CROSSOVER
    rounds: int | None = Field(default=None, ge=1, le=MAX_ROUNDS)

    def config(self) -> TournamentConfig:
        """The engine's idea of the same thing.

        ``rounds`` is dropped for an Americano, which plays a fixed ``n - 1`` and refuses a
        round count outright. The screen keeps one form for both formats, so the field is
        filled in either way; ignoring it here matches how ``pairing_pattern`` already
        behaves for Americano and keeps the refusals for things the organiser can act on.
        """
        return TournamentConfig(
            format=self.format,
            points_per_match=self.points_per_match,
            pairing_pattern=self.pairing_pattern,
            rounds=None if self.format is Format.AMERICANO else self.rounds,
        )


class NewTournament(Rules):
    player_ids: list[uuid.UUID] = Field(min_length=1)


#: Trimmed before it is measured, so a line of spaces is an empty name rather than a player.
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_NAME)]


class QuickTournament(Rules):
    """A tournament from nothing but names."""

    names: list[Name] = Field(min_length=1, max_length=MAX_GUEST_PLAYERS)
    #: The tag of the link that brought this person here. Cleaned on the server.
    source: str | None = Field(default=None, max_length=200)


class NewScore(BaseModel):
    score_a: int = Field(ge=0)
    score_b: int = Field(ge=0)
