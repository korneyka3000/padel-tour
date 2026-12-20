"""What people tell us through the form or the bot."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    ForeignKey,
    Index,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from padel_tour.db.models.base import (
    EXTERNAL_ID_LENGTH,
    Base,
    UtcDateTime,
    new_id,
)


class Feedback(Base):
    """Something a user told us: a request, a complaint, a bug.

    The one channel back from people we never meet, so it accepts strangers too — an
    account is attached when there is one, and ``contact`` is whatever they chose to leave.
    """

    __tablename__ = "feedback"
    __table_args__ = (Index("ix_feedback_created_at", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    account_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("accounts.id", ondelete="SET NULL"), default=None
    )
    #: ``bot`` or ``web``: where it was written.
    channel: Mapped[str] = mapped_column(String(10))
    body: Mapped[str] = mapped_column(Text)
    #: Optional — an address or a handle somebody left so we can answer.
    contact: Mapped[str | None] = mapped_column(String(EXTERNAL_ID_LENGTH), default=None)
    #: The page or chat it was written from, for context. Never used to identify anyone.
    origin: Mapped[str | None] = mapped_column(String(300), default=None)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, server_default=func.now())
