"""What every model shares: the declarative base, id and clock defaults, column limits."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.types import TypeDecorator

#: Longest name we accept for a group or player. Generous for real names, short enough that
#: a Telegram keyboard row stays readable.
NAME_LENGTH = 100

#: Longest external identifier we store. An email address is the long case.
EXTERNAL_ID_LENGTH = 320

#: Longest acquisition tag we keep: ``src_<tag>`` from a bot link, ``?src=`` on the site.
SOURCE_LENGTH = 32
LANGUAGE_LENGTH = 8

#: Longest piece of feedback we accept. A paragraph or three; more than that is a document.
FEEDBACK_LENGTH = 2000

#: How someone signs in, or how a group is reached from outside. Our `Account` is the
#: identity; these are only ways of arriving at it, which is what keeps a second
#: integration from reshaping the domain.
PROVIDER_EMAIL = "email"
PROVIDER_TELEGRAM = "telegram"


def new_id() -> uuid.UUID:
    """A fresh time-ordered primary key.

    UUIDv7 sorts by creation time, so inserts land at the end of the index instead of
    scattering across it the way UUIDv4 does.
    """
    return uuid.uuid7()


def utc_now() -> datetime:
    return datetime.now(UTC)


class UtcDateTime(TypeDecorator[datetime]):
    """A timestamp that is timezone-aware UTC on every dialect.

    Postgres ``timestamptz`` returns aware datetimes; SQLite has no timezone type at all and
    returns naive ones. Without normalising, the same code compares equal locally and not in
    CI. Values go in as UTC and come out as UTC, and application code never has to ask which
    database it is talking to.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: object) -> datetime | None:  # noqa: ARG002 - SQLAlchemy's signature
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("refusing to store a naive datetime; pass an aware one")
        return value.astimezone(UTC)

    def process_result_value(self, value: datetime | None, dialect: object) -> datetime | None:  # noqa: ARG002 - SQLAlchemy's signature
        if value is None:
            return None
        # A naive value can only have come from a dialect that discards the offset, and
        # everything we write is UTC.
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


#: Every relationship is declared ``lazy="raise_on_sql"``, and that is a rule rather than a
#: tuning choice: a query states what it needs or it fails, loudly, where it was written.
#:
#: The alternative is not "sometimes a bit slower". It is an N+1 that nobody sees until the
#: group has twenty players, plus — because these sessions are async — a ``MissingGreenlet``
#: raised far from whatever forgot to load, on an object whose session has already closed.
#: ``raise_on_sql`` rather than ``raise``: an attribute that is already loaded, or reachable
#: without touching the database, still just works.


class Base(DeclarativeBase):
    """Declarative base for every table."""


class TournamentStatus:
    """Lifecycle of a tournament. Plain strings — the set is tiny and stable."""

    ACTIVE = "active"
    FINISHED = "finished"
