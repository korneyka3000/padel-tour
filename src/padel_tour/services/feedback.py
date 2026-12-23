"""What people tell us.

The channel back from people we never meet. Anyone can write — from the bot, or from the
site without an account — and every message lands in the database and in the admins'
Telegram (``services.notify``).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from padel_tour import repositories
from padel_tour.db import FEEDBACK_LENGTH, Feedback, utc_now

from .errors import TooMuchFeedbackError
from .signed_in import is_guest
from .views import View

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.db import Account

    from .notify import Notifier

#: Where feedback was written.
CHANNEL_BOT = "bot"
CHANNEL_WEB = "web"

#: How much one account may write in an hour. Generous for a person, a wall for a loop.
PER_ACCOUNT_PER_HOUR = 10

#: How much **all strangers together** may write in an hour.
#:
#: Shared rather than per address because a serverless function has no memory between
#: requests and nothing here knows an address worth trusting. The cost is that a flood blocks
#: other strangers for the rest of the hour; the gain is that a flood cannot fill the table
#: or turn the admins' Telegram into a siren. Signed-in people are not affected.
ANONYMOUS_PER_HOUR = 20


class FeedbackView(View):
    id: uuid.UUID
    channel: str
    body: str
    contact: str | None = None
    origin: str | None = None
    created_at: datetime
    #: Who wrote it, when it was somebody with an account and a name.
    author: str | None = None
    account_id: uuid.UUID | None = None


async def leave_feedback(
    session: AsyncSession,
    body: str,
    *,
    channel: str,
    account: Account | None,
    notifier: Notifier,
    contact: str | None = None,
    origin: str | None = None,
) -> FeedbackView:
    """Keep what somebody told us, and tell the admins.

    The text is trimmed and cut to length rather than refused when long: a person who wrote
    three thousand characters had something to say, and the first two thousand of it beat an
    error message. Empty text is the caller's to catch — there is nothing to keep.
    """
    text = body.strip()[:FEEDBACK_LENGTH]
    if not text:
        raise ValueError("feedback must not be empty")

    # A guest account costs nothing to make, so it must not buy a limit of its own.
    if account is not None and await is_guest(session, account):
        account = None
    since = utc_now() - timedelta(hours=1)
    author_id = account.id if account is not None else None
    limit = PER_ACCOUNT_PER_HOUR if author_id is not None else ANONYMOUS_PER_HOUR
    if await repositories.count_feedback_since(session, since, account_id=author_id) >= limit:
        raise TooMuchFeedbackError("too much feedback this hour — try again later")

    row = await repositories.save(
        session,
        Feedback(
            account_id=author_id,
            channel=channel,
            body=text,
            contact=(contact or "").strip()[:320] or None,
            origin=(origin or "").strip()[:300] or None,
            created_at=utc_now(),
        ),
    )
    author = account.display_name if account is not None else None
    view = FeedbackView.model_validate(row).model_copy(update={"author": author})
    await notifier.notify(_announcement(view))
    return view


def _announcement(feedback: FeedbackView) -> str:
    who = feedback.author or ("аккаунт без имени" if feedback.account_id else "аноним")
    lines = [f"Отзыв ({feedback.channel}) от: {who}"]
    if feedback.contact:
        lines.append(f"Контакт: {feedback.contact}")
    if feedback.origin:
        lines.append(f"Откуда: {feedback.origin}")
    lines.extend(["", feedback.body])
    return "\n".join(lines)


async def list_feedback(
    session: AsyncSession, *, limit: int = 50, offset: int = 0
) -> list[FeedbackView]:
    """Newest first."""
    return [
        FeedbackView.model_validate(row).model_copy(update={"author": author})
        for row, author in await repositories.recent_feedback(session, limit=limit, offset=offset)
    ]


__all__ = [
    "ANONYMOUS_PER_HOUR",
    "CHANNEL_BOT",
    "CHANNEL_WEB",
    "PER_ACCOUNT_PER_HOUR",
    "FeedbackView",
    "leave_feedback",
    "list_feedback",
]
