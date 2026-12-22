"""A group, its players and links, and the tournaments it plays."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Uuid,
    false,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from padel_tour.db.models.base import (
    EXTERNAL_ID_LENGTH,
    LANGUAGE_LENGTH,
    NAME_LENGTH,
    SOURCE_LENGTH,
    Base,
    TournamentStatus,
    UtcDateTime,
    new_id,
)

# Imported at runtime on purpose: SQLAlchemy resolves `Mapped[...]` annotations when it maps
# the class, so moving these into a TYPE_CHECKING block makes every model fail to map.
from padel_tour.engine import Format, PairingPattern


class GroupLink(Base):
    """Where a group is reachable from outside — a Telegram chat, later something else."""

    __tablename__ = "group_links"
    __table_args__ = (
        Index("uq_group_link_external", "provider", "external_id", unique=True),
        Index("uq_group_link_provider", "group_id", "provider", unique=True),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    group_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("groups.id", ondelete="CASCADE"))
    provider: Mapped[str] = mapped_column(String(20))
    external_id: Mapped[str] = mapped_column(String(EXTERNAL_ID_LENGTH))

    group: Mapped[Group] = relationship(lazy="raise_on_sql", back_populates="links")


class Group(Base):
    """A padel community: a chat, a club, a regular Tuesday crowd."""

    __tablename__ = "groups"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(NAME_LENGTH), unique=True)
    #: Who runs the roster and hands out invitations.
    owner_account_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("accounts.id", ondelete="SET NULL"), default=None
    )
    #: Where the group came from, if the link that brought it carried a tag: a podium card,
    #: a tournament page, an ad. Set once, at creation, and never rewritten — it answers
    #: "which channel works", and a later visit through another link would erase the answer.
    source: Mapped[str | None] = mapped_column(String(SOURCE_LENGTH), default=None)
    #: The language the bot speaks in this group's chat, ``ru`` or ``en``. ``None`` reads as
    #: Russian: every group from before there was a choice is a Russian-speaking one.
    language: Mapped[str | None] = mapped_column(String(LANGUAGE_LENGTH), default=None)
    #: Whether anybody in the group's chat may edit the roster, or only whoever keeps it.
    roster_open: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, server_default=func.now())

    players: Mapped[list[Player]] = relationship(
        lazy="raise_on_sql", back_populates="group", cascade="all, delete-orphan"
    )
    links: Mapped[list[GroupLink]] = relationship(
        lazy="raise_on_sql", back_populates="group", cascade="all, delete-orphan"
    )
    tournaments: Mapped[list[Tournament]] = relationship(
        lazy="raise_on_sql", back_populates="group", cascade="all, delete-orphan"
    )


class Player(Base):
    """Someone who plays. Deliberately not an account — see the roadmap.

    Players are never deleted, only deactivated: a person who leaves the group still has to
    appear in the tournaments they played, or the history stops adding up.
    """

    __tablename__ = "players"
    __table_args__ = (
        Index("uq_players_group_name", "group_id", "name", unique=True),
        # One person is one player per group. Unclaimed players are the normal case, and
        # a partial index lets any number of them coexist.
        Index(
            "uq_players_group_account",
            "group_id",
            "account_id",
            unique=True,
            postgresql_where=text("account_id IS NOT NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    group_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("groups.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(NAME_LENGTH))
    #: A player exists without one; signing up is never a condition of playing. Deleting
    #: an account leaves the player and their history in place.
    account_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("accounts.id", ondelete="SET NULL"), default=None
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, server_default=func.now())

    group: Mapped[Group] = relationship(lazy="raise_on_sql", back_populates="players")


class Tournament(Base):
    """One event. Settings are frozen at creation; the engine replays from them."""

    __tablename__ = "tournaments"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    group_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("groups.id", ondelete="CASCADE"))
    format: Mapped[Format] = mapped_column(String(20))
    points_per_match: Mapped[int] = mapped_column(Integer)
    pairing_pattern: Mapped[PairingPattern] = mapped_column(String(20))
    total_rounds: Mapped[int] = mapped_column(Integer)
    #: Drives every random choice the engine makes, so a tournament is reproducible.
    #: BigInteger, not Integer: seeds are unsigned 32-bit and Postgres INTEGER is signed,
    #: so anything above 2**31 is rejected there while SQLite accepts it happily.
    seed: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(String(20), default=TournamentStatus.ACTIVE)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(UtcDateTime, default=None)

    #: The single Telegram message the bot keeps redrawing for this tournament. Storing it
    #: is what lets a restarted bot pick up the same screen instead of posting a new one.
    screen_chat_id: Mapped[int | None] = mapped_column(BigInteger, default=None)
    screen_message_id: Mapped[int | None] = mapped_column(BigInteger, default=None)
    #: The chart, which has to be its own message.
    #:
    #: Telegram cannot turn a text message into a photo one, so the picture cannot live in
    #: the screen above. It gets a second message that is replaced while it is on show and
    #: deleted the moment the chat navigates away — two messages at most, never a running
    #: commentary. Stored rather than remembered in memory: the bot is serverless in
    #: production and would otherwise leave an orphan photo behind on every cold start.
    chart_message_id: Mapped[int | None] = mapped_column(BigInteger, default=None)
    #: Who runs this tournament. Per tournament, not per group: last week it was one
    #: person, this week another.
    organiser_account_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("accounts.id", ondelete="SET NULL"), default=None
    )

    group: Mapped[Group] = relationship(lazy="raise_on_sql", back_populates="tournaments")
    entries: Mapped[list[TournamentPlayer]] = relationship(
        lazy="raise_on_sql",
        back_populates="tournament",
        cascade="all, delete-orphan",
        order_by="TournamentPlayer.draw_position",
    )
    rounds: Mapped[list[Round]] = relationship(
        lazy="raise_on_sql",
        back_populates="tournament",
        cascade="all, delete-orphan",
        order_by="Round.number",
    )


class TournamentPlayer(Base):
    """A player's entry in a tournament, plus where the draw put them.

    ``draw_position`` is the engine's final tie-break. It is stored rather than recomputed
    from the seed so that changing how we shuffle can never reorder a finished tournament.
    """

    __tablename__ = "tournament_players"
    __table_args__ = (Index("uq_entry_position", "tournament_id", "draw_position", unique=True),)

    tournament_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tournaments.id", ondelete="CASCADE"), primary_key=True
    )
    player_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("players.id", ondelete="RESTRICT"), primary_key=True
    )
    draw_position: Mapped[int] = mapped_column(Integer)

    tournament: Mapped[Tournament] = relationship(lazy="raise_on_sql", back_populates="entries")
    player: Mapped[Player] = relationship(lazy="raise_on_sql")


class Round(Base):
    """All matches played at the same time, one per court."""

    __tablename__ = "rounds"
    __table_args__ = (Index("uq_round_number", "tournament_id", "number", unique=True),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    tournament_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tournaments.id", ondelete="CASCADE")
    )
    number: Mapped[int] = mapped_column(Integer)

    tournament: Mapped[Tournament] = relationship(lazy="raise_on_sql", back_populates="rounds")
    matches: Mapped[list[Match]] = relationship(
        lazy="raise_on_sql",
        back_populates="round",
        cascade="all, delete-orphan",
        order_by="Match.court",
    )


class Match(Base):
    """One court in one round.

    Teams are stored as four player ids rather than a join table: a padel match is always
    exactly two on two, so a variable-length relation would model a flexibility that does
    not exist and make every read a join.
    """

    __tablename__ = "matches"
    __table_args__ = (
        Index("uq_match_court", "round_id", "court", unique=True),
        CheckConstraint(
            "(score_a IS NULL) = (score_b IS NULL)",
            name="ck_match_score_complete",
        ),
        CheckConstraint(
            "score_a IS NULL OR (score_a >= 0 AND score_b >= 0)",
            name="ck_match_score_non_negative",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    round_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("rounds.id", ondelete="CASCADE"))
    court: Mapped[int] = mapped_column(Integer)

    team_a1: Mapped[uuid.UUID] = mapped_column(Uuid)
    team_a2: Mapped[uuid.UUID] = mapped_column(Uuid)
    team_b1: Mapped[uuid.UUID] = mapped_column(Uuid)
    team_b2: Mapped[uuid.UUID] = mapped_column(Uuid)

    #: Both NULL until the match is played; the check constraint keeps them in step.
    score_a: Mapped[int | None] = mapped_column(Integer, default=None)
    score_b: Mapped[int | None] = mapped_column(Integer, default=None)

    round: Mapped[Round] = relationship(lazy="raise_on_sql", back_populates="matches")

    @property
    def played(self) -> bool:
        return self.score_a is not None
