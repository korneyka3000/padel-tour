"""Is anybody using this.

For the one person who runs the product and will not meet its users. What they *say* is in
``services.feedback``; this is what they *do*.

The funnel answers whether growth works, from data the application already keeps: groups
and tournaments carry timestamps, so activation and retention fall out of them without an
events table. The only thing added is ``Group.source``, the tag on the link a group arrived
through, so that one channel can be told from another.
"""

from __future__ import annotations

import re
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
from typing import TYPE_CHECKING

from padel_tour import repositories
from padel_tour.db import SOURCE_LENGTH, utc_now

from .views import View

if TYPE_CHECKING:
    import uuid
    from collections.abc import Iterable

    from sqlalchemy.ext.asyncio import AsyncSession

#: A second tournament within this many days of the first counts as coming back.
RETURN_WINDOW = timedelta(days=21)

#: A group with a tournament in this window is active.
ACTIVE_WINDOW = timedelta(days=14)

#: Weeks shown in the weekly table.
WEEKS = 8

#: How the tag of a tournament started without signing in begins.
GUEST_SOURCE = "guest"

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


def guest_source(raw: str | None) -> str:
    """The tag of a tournament started without signing in, keeping the channel it came by."""
    channel = clean_source(raw)
    return GUEST_SOURCE if channel is None else f"{GUEST_SOURCE}_{channel}"[:SOURCE_LENGTH]


def _is_guest(group: repositories.GroupRow) -> bool:
    return (group.source or "").startswith(GUEST_SOURCE)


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
    """Whether people find this, try it, and come back.

    Groups made for a guest's tournament are counted apart. Each holds one tournament and is
    never used again, so among real groups they would read as people who did not return.
    Tournament totals and the table of tags include them.
    """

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
    #: Tournaments started without signing in, ever, and how many were played out.
    guest_started: int
    guest_finished: int
    weeks: list[Week]
    sources: list[Source]


def _monday(moment: datetime) -> date:
    day = moment.astimezone(UTC).date()
    return day - timedelta(days=day.weekday())


async def growth(session: AsyncSession, *, now: datetime | None = None) -> Growth:
    """The funnel, computed from what the database already holds."""
    now = now or utc_now()
    every_group = await repositories.group_rows(session)
    groups = [group for group in every_group if not _is_guest(group)]
    guests = {group.id for group in every_group if _is_guest(group)}
    tournaments = await repositories.tournament_rows(session)

    started: dict[uuid.UUID, list[datetime]] = defaultdict(list)
    finished_groups: set[uuid.UUID] = set()
    for row in tournaments:
        if row.group_id not in guests:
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
        activated=len(finished_groups - guests),
        cohort=cohort,
        returned=returned,
        guest_started=sum(row.group_id in guests for row in tournaments),
        guest_finished=sum(
            row.group_id in guests and row.finished_at is not None for row in tournaments
        ),
        weeks=_weekly(groups, tournaments, now),
        sources=_by_source(every_group, finished_groups),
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
    "GUEST_SOURCE",
    "Growth",
    "Source",
    "Week",
    "clean_source",
    "growth",
    "guest_source",
]
