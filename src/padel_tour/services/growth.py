"""Is anybody using this, and what are they asking for.

Two halves, both for the one person who runs the product and will not meet its users:

**Feedback** is the channel back. Anyone can write — from the bot, or from the site without
an account — and every message lands in the database and in the admins' Telegram. It replaces
asking people in person, which is not going to happen.

**The funnel** answers whether growth works, from data the application already keeps: groups
and tournaments carry timestamps, so activation and retention fall out of them without an
events table. The only thing added is ``Group.source``, the tag on the link a group arrived
through, so that one channel can be told from another.
"""

from __future__ import annotations

import re
import uuid  # noqa: TC003 - Pydantic resolves annotations when the class is built
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
from typing import TYPE_CHECKING

from padel_tour import repositories
from padel_tour.db import FEEDBACK_LENGTH, SOURCE_LENGTH, Feedback, utc_now

from .errors import TooMuchFeedbackError
from .views import View

if TYPE_CHECKING:
    from collections.abc import Iterable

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

#: A second tournament within this many days of the first counts as coming back.
RETURN_WINDOW = timedelta(days=21)

#: A group with a tournament in this window is active.
ACTIVE_WINDOW = timedelta(days=14)

#: Weeks shown in the weekly table.
WEEKS = 8

_SOURCE_CHARS = re.compile(r"[^a-z0-9_-]")


def clean_source(raw: str | None) -> str | None:
    """A link's tag, made safe to store and to group by.

    Lowercased, stripped of anything but letters, digits, ``_`` and ``-``, and cut to length.
    Tags are typed by hand into links, so ``Story`` and ``story`` must be one channel, and a
    tag is never trusted to be anything in particular — it comes from a URL anybody can edit.
    """
    if not raw:
        return None
    cleaned = _SOURCE_CHARS.sub("", raw.strip().lower())[:SOURCE_LENGTH]
    return cleaned or None


# ------------------------------------------------------------------------------- feedback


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


# --------------------------------------------------------------------------------- funnel


class Week(View):
    #: Monday of the week, UTC.
    starts: date
    new_groups: int = 0
    tournaments: int = 0
    finished: int = 0


class Source(View):
    #: The tag, or ``None`` for groups that arrived without one.
    source: str | None
    groups: int = 0
    #: Of those, how many finished at least one tournament.
    activated: int = 0


class Growth(View):
    """Whether people find this, try it, and come back."""

    groups: int
    new_groups_7d: int
    new_groups_30d: int
    #: Groups with a tournament started in the last fourteen days.
    active_groups: int
    tournaments_7d: int
    finished_7d: int
    #: Groups that finished at least one tournament.
    activated: int
    #: Groups whose first tournament is old enough to judge — 21 days or more.
    cohort: int
    #: Of the cohort, how many started a second tournament within 21 days of the first.
    returned: int
    weeks: list[Week]
    sources: list[Source]


def _monday(moment: datetime) -> date:
    day = moment.astimezone(UTC).date()
    return day - timedelta(days=day.weekday())


async def growth(session: AsyncSession, *, now: datetime | None = None) -> Growth:
    """The funnel, computed from what the database already holds."""
    now = now or utc_now()
    groups = await repositories.group_rows(session)
    tournaments = await repositories.tournament_rows(session)

    started: dict[uuid.UUID, list[datetime]] = defaultdict(list)
    finished_groups: set[uuid.UUID] = set()
    for row in tournaments:
        started[row.group_id].append(row.created_at)
        if row.finished_at is not None:
            finished_groups.add(row.group_id)

    cohort, returned = _returning(started.values(), now)
    week_ago, month_ago = now - timedelta(days=7), now - timedelta(days=30)
    return Growth(
        groups=len(groups),
        new_groups_7d=sum(group.created_at >= week_ago for group in groups),
        new_groups_30d=sum(group.created_at >= month_ago for group in groups),
        active_groups=sum(
            any(moment >= now - ACTIVE_WINDOW for moment in times) for times in started.values()
        ),
        tournaments_7d=sum(row.created_at >= week_ago for row in tournaments),
        finished_7d=sum(
            row.finished_at is not None and row.finished_at >= week_ago for row in tournaments
        ),
        activated=len(finished_groups),
        cohort=cohort,
        returned=returned,
        weeks=_weekly(groups, tournaments, now),
        sources=_by_source(groups, finished_groups),
    )


def _returning(histories: Iterable[list[datetime]], now: datetime) -> tuple[int, int]:
    """Of groups whose first tournament is old enough to judge, how many came back in time."""
    cohort = returned = 0
    for history in histories:
        times = sorted(history)
        if now - times[0] < RETURN_WINDOW:
            continue
        cohort += 1
        if len(times) > 1 and times[1] - times[0] <= RETURN_WINDOW:
            returned += 1
    return cohort, returned


def _weekly(
    groups: list[repositories.GroupRow],
    tournaments: list[repositories.TournamentRow],
    now: datetime,
) -> list[Week]:
    """The last few weeks, newest first, with empty weeks shown rather than skipped."""
    this_week = _monday(now)
    weeks = {
        this_week - timedelta(weeks=back): Week(starts=this_week - timedelta(weeks=back))
        for back in range(WEEKS)
    }
    for group in groups:
        if (week := weeks.get(_monday(group.created_at))) is not None:
            week.new_groups += 1
    for row in tournaments:
        if (week := weeks.get(_monday(row.created_at))) is not None:
            week.tournaments += 1
        if row.finished_at is not None and (week := weeks.get(_monday(row.finished_at))):
            week.finished += 1
    return sorted(weeks.values(), key=lambda week: week.starts, reverse=True)


def _by_source(groups: list[repositories.GroupRow], finished: set[uuid.UUID]) -> list[Source]:
    """Groups per link tag, biggest channel first, untagged last among equals."""
    by_source: dict[str | None, Source] = {}
    for group in groups:
        entry = by_source.setdefault(group.source, Source(source=group.source))
        entry.groups += 1
        if group.id in finished:
            entry.activated += 1
    return sorted(
        by_source.values(),
        key=lambda entry: (-entry.groups, entry.source is None, entry.source or ""),
    )


__all__ = [
    "CHANNEL_BOT",
    "CHANNEL_WEB",
    "FeedbackView",
    "Growth",
    "Source",
    "Week",
    "clean_source",
    "growth",
    "leave_feedback",
    "list_feedback",
]
