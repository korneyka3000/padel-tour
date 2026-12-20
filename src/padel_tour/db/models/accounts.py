"""Who a person is to us, how they sign in, and the sessions and links that let them."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    ForeignKey,
    Index,
    String,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from padel_tour.db.models.base import (
    EXTERNAL_ID_LENGTH,
    NAME_LENGTH,
    Base,
    UtcDateTime,
    new_id,
)


class Account(Base):
    """A person, as our system knows them.

    Deliberately almost empty. Everything about *how* they sign in lives in `identities`,
    so adding a provider never touches this table or anything that references it.
    """

    __tablename__ = "accounts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    display_name: Mapped[str | None] = mapped_column(String(NAME_LENGTH), default=None)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, server_default=func.now())

    identities: Mapped[list[Identity]] = relationship(
        lazy="raise_on_sql", back_populates="account", cascade="all, delete-orphan"
    )


class Identity(Base):
    """One way of signing in to an account: an email address, a Telegram user, later more."""

    __tablename__ = "identities"
    __table_args__ = (
        # One external login leads to one account, or the same Telegram user could sign in
        # as two different people.
        Index("uq_identity_external", "provider", "external_id", unique=True),
        # And one account has at most one login per provider.
        Index("uq_identity_provider", "account_id", "provider", unique=True),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    account_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"))
    provider: Mapped[str] = mapped_column(String(20))
    external_id: Mapped[str] = mapped_column(String(EXTERNAL_ID_LENGTH))
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, server_default=func.now())

    account: Mapped[Account] = relationship(lazy="raise_on_sql", back_populates="identities")


class LoginSession(Base):
    """An active sign-in.

    Named for the table rather than for `Session`, which every module here already means
    as a database session.

    Server-side rather than a signed token, and that is the design rather than a step
    towards one. A JWT would save the lookup below — but every endpoint here reads the
    database anyway, so there is no lookup to save, and the price would be that a stolen
    token stays valid until it expires. These rows can be deleted: one device, or all of
    them, immediately.
    """

    __tablename__ = "sessions"
    __table_args__ = (
        Index("uq_session_token", "token_hash", unique=True),
        # The purge on sign-in filters on this column across the whole table.
        Index("ix_sessions_last_used_at", "last_used_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    account_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"))
    #: Only ever the hash. A leaked database does not let anyone sign in.
    token_hash: Mapped[str] = mapped_column(String(64))
    #: The absolute deadline, fixed when the session opens. Never extended — a session that
    #: renewed itself on use would have no deadline at all.
    expires_at: Mapped[datetime] = mapped_column(UtcDateTime)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, server_default=func.now())
    #: The other deadline: go quiet for long enough and the session dies early. Without it a
    #: cookie copied off a laptop is good for the whole thirty days, whether or not its owner
    #: ever comes back. Written lazily — see ``TOUCH_AFTER`` in ``services.accounts``.
    last_used_at: Mapped[datetime] = mapped_column(UtcDateTime, server_default=func.now())


class MagicLink(Base):
    """A single-use sign-in link.

    Usually sent to an email address, which is what ``email`` is for. It can instead be
    bound to an account that is already known — the bot handing somebody a way into the web
    when it already knows who they are, with no mail server involved. Exactly one of the two
    is meaningful for any given link.
    """

    __tablename__ = "magic_links"
    __table_args__ = (Index("uq_magic_token", "token_hash", unique=True),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(EXTERNAL_ID_LENGTH))
    #: Set when the link was issued to somebody already identified, in which case redeeming
    #: it signs in as this account rather than resolving an address.
    account_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("accounts.id", ondelete="CASCADE"), default=None
    )
    token_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(UtcDateTime)
    used_at: Mapped[datetime | None] = mapped_column(UtcDateTime, default=None)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, server_default=func.now())
