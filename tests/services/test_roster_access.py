"""The setting that opens a chat's roster, and the way out of an abandoned tournament."""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

import pytest

from conftest import account, claim, make_club
from padel_tour.db import utc_now
from padel_tour.engine import Format, TournamentConfig
from padel_tour.services import (
    ChatMember,
    add_player,
    finish_tournament,
    reroll_tournament,
    start_tournament,
)
from padel_tour.services.errors import FinishTooSoonError, NotTheOrganiserError, NotTheOwnerError
from padel_tour.services.groups import roster_access, set_roster_open
from padel_tour.services.permissions import ABANDONED_AFTER

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from conftest import Club
    from padel_tour.services import TournamentView

AMERICANO = TournamentConfig(Format.AMERICANO, points_per_match=24)


async def in_chat(session: AsyncSession, club: Club, name: str) -> ChatMember:
    return ChatMember(await account(session, f"{name}@example.test"), club.group_id)


async def started(session: AsyncSession, club: Club, by: ChatMember) -> TournamentView:
    return await start_tournament(
        session, club.group_id, list(club.players), AMERICANO, actor=by, seed=7
    )


async def test_opening_the_roster_lets_the_whole_chat_edit_it(session: AsyncSession) -> None:
    club = await make_club(session, owned=False)
    anya, borya = await in_chat(session, club, "anya"), await in_chat(session, club, "borya")
    await started(session, club, anya)

    await set_roster_open(session, club.group_id, is_open=True, actor=anya)
    await add_player(session, club.group_id, "Костя", actor=borya)

    await set_roster_open(session, club.group_id, is_open=False, actor=anya)
    with pytest.raises(NotTheOwnerError):
        await add_player(session, club.group_id, "Лена", actor=borya)


async def test_an_open_roster_is_open_to_the_chat_not_to_the_web(session: AsyncSession) -> None:
    """The setting says "everyone in the chat", and only the chat can vouch for that."""
    club = await make_club(session, owned=False)
    anya, borya = await in_chat(session, club, "anya"), await in_chat(session, club, "borya")
    await started(session, club, anya)
    await claim(session, club.player("Боря"), borya.account)
    await set_roster_open(session, club.group_id, is_open=True, actor=anya)

    with pytest.raises(NotTheOwnerError):
        await add_player(session, club.group_id, "Костя", actor=borya.account)


async def test_an_open_roster_does_not_hand_over_the_setting(session: AsyncSession) -> None:
    club = await make_club(session, owned=False)
    anya, borya = await in_chat(session, club, "anya"), await in_chat(session, club, "borya")
    await started(session, club, anya)
    await set_roster_open(session, club.group_id, is_open=True, actor=anya)

    with pytest.raises(NotTheOwnerError):
        await set_roster_open(session, club.group_id, is_open=False, actor=borya)


async def test_what_each_person_is_told_about_the_roster(session: AsyncSession) -> None:
    club = await make_club(session, owned=False)
    anya, borya = await in_chat(session, club, "anya"), await in_chat(session, club, "borya")
    # Nobody has started anything: there is no keeper to choose between, so nothing to say.
    assert await roster_access(session, club.group_id, actor=anya) is None

    await started(session, club, anya)
    hers = await roster_access(session, club.group_id, actor=anya)
    his = await roster_access(session, club.group_id, actor=borya)

    assert hers is not None
    assert (hers.is_open, hers.may_change) == (False, True)
    assert his is not None
    assert (his.is_open, his.may_change) == (False, False)


async def test_an_abandoned_tournament_can_be_ended_by_anybody_in_the_chat(
    session: AsyncSession,
) -> None:
    """Otherwise an organiser who left the chat leaves it unable to start another."""
    club = await make_club(session, owned=False)
    anya, borya = await in_chat(session, club, "anya"), await in_chat(session, club, "borya")
    view = await started(session, club, anya)
    in_time = view.created_at + ABANDONED_AFTER

    with pytest.raises(FinishTooSoonError):
        await finish_tournament(session, view.id, actor=borya, now=in_time - timedelta(seconds=1))

    assert (await finish_tournament(session, view.id, actor=borya, now=in_time)).finished


async def test_the_wait_ends_nothing_for_somebody_outside_the_chat(session: AsyncSession) -> None:
    club = await make_club(session, owned=False)
    anya, borya = await in_chat(session, club, "anya"), await in_chat(session, club, "borya")
    view = await started(session, club, anya)

    with pytest.raises(NotTheOrganiserError):
        await finish_tournament(
            session, view.id, actor=borya.account, now=utc_now() + 2 * ABANDONED_AFTER
        )


async def test_the_organiser_never_waits_and_nobody_else_may_redraw(
    session: AsyncSession,
) -> None:
    club = await make_club(session, owned=False)
    anya, borya = await in_chat(session, club, "anya"), await in_chat(session, club, "borya")
    view = await started(session, club, anya)

    with pytest.raises(NotTheOrganiserError):
        await reroll_tournament(session, view.id, actor=borya)
    assert (await finish_tournament(session, view.id, actor=anya)).finished
