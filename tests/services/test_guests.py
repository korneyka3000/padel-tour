"""Tournaments started without signing in: what they make, and what stops a flood of them."""

from __future__ import annotations

import asyncio
from datetime import timedelta
from typing import TYPE_CHECKING

import pytest
from sqlalchemy import update

from padel_tour.db import PROVIDER_EMAIL, Account, Group, utc_now
from padel_tour.engine import (
    DuplicatePlayerError,
    Format,
    InvalidPlayerCountError,
    TournamentConfig,
)
from padel_tour.services import (
    ANONYMOUS,
    NotSignedInError,
    TooManyStartsError,
    add_player,
    adopt_guest,
    ensure_identity,
    finish_tournament,
    growth,
    new_guest,
    quick_start,
)
from padel_tour.services import guests as guests_module
from padel_tour.services.admin import totals
from padel_tour.services.growth import guest_source
from padel_tour.services.guests import GUESTS_PER_HOUR, PER_ACCOUNT_PER_HOUR
from padel_tour.services.permissions import can_organise

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

    from padel_tour.services import TournamentView

NAMES = ("Аня", "Боря", "Вика", "Гена")
CONFIG = TournamentConfig(Format.AMERICANO, points_per_match=24)


async def start(
    session: AsyncSession, account: Account | None = None, *, source: str | None = None
) -> TournamentView:
    account = account or await new_guest(session)
    return await quick_start(
        session, NAMES, CONFIG, account=account, source=source, now=utc_now(), seed=7
    )


async def group_of(session: AsyncSession, view: TournamentView) -> Group:
    group = await session.get(Group, view.group_id)
    assert group is not None
    return group


async def test_names_become_a_drawn_tournament(session: AsyncSession) -> None:
    guest = await new_guest(session)

    view = await start(session, guest, source="Story")

    assert {row.name for row in view.standings} == set(NAMES)
    assert len(view.rounds) == 3
    assert await can_organise(session, guest, view.id)
    assert (await group_of(session, view)).source == "guest_story"


async def test_a_signed_in_person_keeps_their_own_tag(session: AsyncSession) -> None:
    account = await ensure_identity(session, PROVIDER_EMAIL, "anna@example.com")

    view = await start(session, account, source="story")

    assert (await group_of(session, view)).source == "story"


async def test_one_name_twice_is_refused_whatever_its_case(session: AsyncSession) -> None:
    with pytest.raises(DuplicatePlayerError):
        await quick_start(
            session,
            ("Аня", "Боря", " аня", "Гена"),
            CONFIG,
            account=await new_guest(session),
            now=utc_now(),
        )


async def test_three_people_are_not_a_court(session: AsyncSession) -> None:
    with pytest.raises(InvalidPlayerCountError):
        await quick_start(
            session, NAMES[:3], CONFIG, account=await new_guest(session), now=utc_now()
        )


# -------------------------------------------------------------------------------- limits


async def test_one_account_cannot_start_forever(session: AsyncSession) -> None:
    guest = await new_guest(session)
    for _ in range(PER_ACCOUNT_PER_HOUR):
        await start(session, guest)

    with pytest.raises(TooManyStartsError):
        await start(session, guest)

    # An hour later the same browser may play again.
    await session.execute(update(Group).values(created_at=utc_now() - timedelta(hours=2)))
    await start(session, guest)


async def test_strangers_share_a_limit_and_signed_in_people_do_not(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(guests_module, "GUESTS_PER_HOUR", 2)
    await start(session)
    await start(session, source="site")

    with pytest.raises(TooManyStartsError):
        await start(session)

    await start(session, await ensure_identity(session, PROVIDER_EMAIL, "anna@example.com"))


async def test_a_burst_does_not_slip_past_the_limit(
    factory: async_sessionmaker[AsyncSession], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Counting and inserting side by side, everybody would see room for one more."""
    monkeypatch.setattr(guests_module, "GUESTS_PER_HOUR", 2)

    async def attempt() -> bool:
        async with factory() as session:
            try:
                await start(session)
            except TooManyStartsError:
                return False
            await session.commit()
            return True

    outcomes = await asyncio.gather(*(attempt() for _ in range(6)))

    assert sum(outcomes) == 2


def test_the_shared_limit_leaves_room_for_more_than_one_person() -> None:
    assert GUESTS_PER_HOUR > PER_ACCOUNT_PER_HOUR


# ------------------------------------------------------------------- what a guest may not


async def test_a_guest_does_not_edit_a_roster(session: AsyncSession) -> None:
    guest = await new_guest(session)
    view = await start(session, guest)

    with pytest.raises(NotSignedInError):
        await add_player(session, view.group_id, "Даша", actor=guest)


# ----------------------------------------------------------------------------- signing in


async def test_signing_in_takes_the_tournament_along(session: AsyncSession) -> None:
    guest = await new_guest(session)
    view = await start(session, guest)
    account = await ensure_identity(session, PROVIDER_EMAIL, "anna@example.com")

    await adopt_guest(session, guest, account)

    assert await can_organise(session, account, view.id)
    session.expire_all()
    assert await session.get(Account, guest.id) is None


async def test_only_a_guest_is_adopted(session: AsyncSession) -> None:
    """One real person signing in over another must not swallow their account."""
    one = await ensure_identity(session, PROVIDER_EMAIL, "one@example.com")
    other = await ensure_identity(session, PROVIDER_EMAIL, "other@example.com")

    await adopt_guest(session, ANONYMOUS, other)
    await adopt_guest(session, one, other)
    await adopt_guest(session, other, other)

    assert await session.get(Account, one.id) is not None


# ------------------------------------------------------------------------------- counting


@pytest.mark.parametrize(
    ("raw", "stored"),
    [(None, "guest"), ("SEO", "guest_seo"), ("x" * 40, "guest_" + "x" * 26)],
)
def test_a_guest_tag_keeps_the_channel(raw: str | None, stored: str) -> None:
    assert guest_source(raw) == stored


async def test_guests_are_counted_apart_from_groups(session: AsyncSession) -> None:
    guest = await new_guest(session)
    played = await start(session, guest)
    await finish_tournament(session, played.id, actor=guest)
    await start(session)
    await session.execute(update(Group).values(created_at=utc_now() - timedelta(days=1)))

    numbers = await growth(session, now=utc_now() + timedelta(days=30))

    assert (numbers.guest_started, numbers.guest_finished) == (2, 1)
    assert (numbers.groups, numbers.activated, numbers.cohort) == (0, 0, 0)
    [source] = numbers.sources
    assert (source.source, source.groups, source.activated) == ("guest", 2, 1)


async def test_the_people_count_ignores_guests(session: AsyncSession) -> None:
    await new_guest(session)
    await ensure_identity(session, PROVIDER_EMAIL, "anna@example.com")

    assert (await totals(session)).accounts == 1
