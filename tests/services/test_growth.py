"""Feedback and the funnel.

The funnel is read off timestamps the application already writes, so these tests move those
timestamps by hand: a group "three weeks ago" is a row whose ``created_at`` says so.
"""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

import pytest
from sqlalchemy import update

from padel_tour.db import PROVIDER_TELEGRAM, Feedback, Group, Tournament, utc_now
from padel_tour.engine import Format, TournamentConfig
from padel_tour.services import (
    TooMuchFeedbackError,
    add_player,
    create_group,
    ensure_identity,
    finish_tournament,
    growth,
    leave_feedback,
    list_feedback,
    start_tournament,
)
from padel_tour.services.feedback import (
    ANONYMOUS_PER_HOUR,
    CHANNEL_BOT,
    CHANNEL_WEB,
    PER_ACCOUNT_PER_HOUR,
)
from padel_tour.services.growth import clean_source
from padel_tour.services.notify import InMemoryNotifier

if TYPE_CHECKING:
    import uuid
    from datetime import datetime

    from sqlalchemy.ext.asyncio import AsyncSession

NAMES = ("Аня", "Боря", "Вика", "Гриша")


# ---------------------------------------------------------------------------------- tags


@pytest.mark.parametrize(
    ("raw", "stored"),
    [
        ("podium", "podium"),
        ("Story", "story"),
        ("  ads-cy_1 ", "ads-cy_1"),
        ("<script>", "script"),
        ("x" * 50, "x" * 32),
        ("!!!", None),
        ("", None),
        (None, None),
    ],
)
def test_a_tag_is_cleaned_before_it_is_kept(raw: str | None, stored: str | None) -> None:
    assert clean_source(raw) == stored


async def test_a_group_remembers_its_tag(session: AsyncSession) -> None:
    group = await create_group(session, "Пятничный", source="Podium")

    row = await session.get(Group, group.id)
    assert row is not None
    assert row.source == "podium"


# ------------------------------------------------------------------------------ feedback


async def test_feedback_is_kept_and_the_admins_hear_of_it(session: AsyncSession) -> None:
    notifier = InMemoryNotifier()
    account = await ensure_identity(session, PROVIDER_TELEGRAM, "777", display_name="Аня")

    view = await leave_feedback(
        session,
        "  хочу турнир на 10 человек  ",
        channel=CHANNEL_BOT,
        account=account,
        notifier=notifier,
        origin="Telegram: Вторничный падел",
    )

    assert view.body == "хочу турнир на 10 человек"
    assert view.author == "Аня"
    assert len(notifier.sent) == 1
    assert "хочу турнир на 10 человек" in notifier.sent[0]
    assert "Аня" in notifier.sent[0]
    assert "Вторничный падел" in notifier.sent[0]


async def test_a_stranger_may_write_and_leave_a_contact(session: AsyncSession) -> None:
    notifier = InMemoryNotifier()

    await leave_feedback(
        session,
        "нет английского",
        channel=CHANNEL_WEB,
        account=None,
        notifier=notifier,
        contact="@someone",
    )

    [stored] = await list_feedback(session)
    assert stored.account_id is None
    assert stored.contact == "@someone"
    assert "аноним" in notifier.sent[0]


async def test_a_long_message_is_cut_not_refused(session: AsyncSession) -> None:
    view = await leave_feedback(
        session, "а" * 5000, channel=CHANNEL_WEB, account=None, notifier=InMemoryNotifier()
    )

    assert len(view.body) == 2000


async def test_an_empty_message_is_a_programming_error(session: AsyncSession) -> None:
    with pytest.raises(ValueError, match="empty"):
        await leave_feedback(
            session, "   ", channel=CHANNEL_WEB, account=None, notifier=InMemoryNotifier()
        )


async def test_strangers_together_are_capped_per_hour(session: AsyncSession) -> None:
    """Shared, because nothing here knows a stranger's address worth trusting."""
    notifier = InMemoryNotifier()
    for number in range(ANONYMOUS_PER_HOUR):
        await leave_feedback(
            session, f"#{number}", channel=CHANNEL_WEB, account=None, notifier=notifier
        )

    with pytest.raises(TooMuchFeedbackError):
        await leave_feedback(session, "ещё", channel=CHANNEL_WEB, account=None, notifier=notifier)
    assert len(notifier.sent) == ANONYMOUS_PER_HOUR


async def test_a_flood_of_strangers_does_not_silence_an_account(session: AsyncSession) -> None:
    notifier = InMemoryNotifier()
    for number in range(ANONYMOUS_PER_HOUR):
        await leave_feedback(
            session, f"#{number}", channel=CHANNEL_WEB, account=None, notifier=notifier
        )
    account = await ensure_identity(session, PROVIDER_TELEGRAM, "777")

    await leave_feedback(session, "я свой", channel=CHANNEL_BOT, account=account, notifier=notifier)


async def test_one_account_is_capped_per_hour_and_the_hour_passes(session: AsyncSession) -> None:
    account = await ensure_identity(session, PROVIDER_TELEGRAM, "777")
    notifier = InMemoryNotifier()
    for number in range(PER_ACCOUNT_PER_HOUR):
        await leave_feedback(
            session, f"#{number}", channel=CHANNEL_BOT, account=account, notifier=notifier
        )
    with pytest.raises(TooMuchFeedbackError):
        await leave_feedback(
            session, "ещё", channel=CHANNEL_BOT, account=account, notifier=notifier
        )

    await session.execute(update(Feedback).values(created_at=utc_now() - timedelta(hours=2)))
    await leave_feedback(session, "снова", channel=CHANNEL_BOT, account=account, notifier=notifier)


# -------------------------------------------------------------------------------- funnel


async def _group(
    session: AsyncSession, name: str, *, days_ago: int, source: str | None = None
) -> uuid.UUID:
    group = await create_group(session, name, source=source)
    await session.execute(
        update(Group).where(Group.id == group.id).values(created_at=_ago(days_ago))
    )
    return group.id


async def _tournament(
    session: AsyncSession, group_id: uuid.UUID, *, days_ago: int, finish: bool = True
) -> None:
    roster = [(await add_player(session, group_id, f"{name}{days_ago}")).id for name in NAMES]
    view = await start_tournament(
        session,
        group_id,
        roster,
        TournamentConfig(Format.AMERICANO, points_per_match=24),
        seed=1,
    )
    if finish:
        await finish_tournament(session, view.id)
    moment = _ago(days_ago)
    await session.execute(
        update(Tournament)
        .where(Tournament.id == view.id)
        .values(created_at=moment, finished_at=moment if finish else None)
    )


def _ago(days: int) -> datetime:
    return utc_now() - timedelta(days=days)


async def test_an_empty_database_has_a_funnel_of_zeroes(session: AsyncSession) -> None:
    funnel = await growth(session)

    assert funnel.groups == 0
    assert funnel.cohort == 0
    assert len(funnel.weeks) == 8
    assert all(week.tournaments == 0 for week in funnel.weeks)
    assert funnel.sources == []


async def test_the_funnel_counts_who_tried_and_who_came_back(session: AsyncSession) -> None:
    # Came back: first tournament 30 days ago, second 20 days ago.
    loyal = await _group(session, "Верные", days_ago=40, source="podium")
    await _tournament(session, loyal, days_ago=30)
    await _tournament(session, loyal, days_ago=20)
    # Tried once, long enough ago to judge, never returned.
    once = await _group(session, "Разовые", days_ago=35, source="podium")
    await _tournament(session, once, days_ago=25)
    # Too new to judge, but active and activated.
    fresh = await _group(session, "Новые", days_ago=3)
    await _tournament(session, fresh, days_ago=2)
    # Signed up, never played.
    await _group(session, "Молчуны", days_ago=1, source="ads")

    funnel = await growth(session)

    assert funnel.groups == 4
    assert funnel.new_groups_7d == 2
    assert funnel.new_groups_30d == 2
    assert funnel.activated == 3
    assert funnel.active_groups == 1
    assert funnel.tournaments_7d == 1
    assert funnel.finished_7d == 1
    assert (funnel.cohort, funnel.returned) == (2, 1)
    assert [(s.source, s.groups, s.activated) for s in funnel.sources] == [
        ("podium", 2, 2),
        ("ads", 1, 0),
        (None, 1, 1),
    ]
    assert funnel.weeks[0].starts <= utc_now().date()
    assert sum(week.tournaments for week in funnel.weeks) == 4


async def test_an_unfinished_tournament_is_not_activation(session: AsyncSession) -> None:
    group = await _group(session, "Начали", days_ago=2)
    await _tournament(session, group, days_ago=1, finish=False)

    funnel = await growth(session)

    assert funnel.activated == 0
    assert funnel.active_groups == 1
