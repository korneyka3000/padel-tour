"""A tournament link opens the tournament and nothing behind it.

The page is public and names its group, and a group made from a chat has no owner row. Those
two facts together used to let any signed-in stranger with a link read the group and rewrite
its roster.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from conftest import seed_tournament, sign_in
from padel_tour.db import PROVIDER_EMAIL, Tournament
from padel_tour.services import account_for_identity

if TYPE_CHECKING:
    from httpx import AsyncClient
    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.services import TournamentView
    from padel_tour.services.mail import InMemoryMailer


@pytest.fixture
async def seen(
    client: AsyncClient, session: AsyncSession, mailer: InMemoryMailer
) -> TournamentView:
    """A chat group's tournament, looked at by somebody who only has the link."""
    view = await seed_tournament(session)
    await sign_in(client, mailer, "stranger@example.com")
    return view


async def organise(session: AsyncSession, view: TournamentView, address: str) -> None:
    """Record that this person started the tournament, as a press in the chat would."""
    account = await account_for_identity(session, PROVIDER_EMAIL, address)
    row = await session.get(Tournament, view.id)
    assert account is not None
    assert row is not None
    row.organiser_account_id = account.id
    await session.commit()


async def test_the_tournament_stays_readable_by_link(
    client: AsyncClient, seen: TournamentView
) -> None:
    response = await client.get(f"/api/tournaments/{seen.id}")

    assert response.status_code == 200
    assert response.json()["viewer"]["is_member"] is False


@pytest.mark.parametrize("path", ["", "/tournaments", "/active"])
async def test_a_stranger_cannot_read_the_group(
    client: AsyncClient, seen: TournamentView, path: str
) -> None:
    assert (await client.get(f"/api/groups/{seen.group_id}{path}")).status_code == 403


async def test_a_stranger_cannot_change_the_roster(
    client: AsyncClient, seen: TournamentView
) -> None:
    player = seen.standings[0].player_id

    added = await client.post(f"/api/groups/{seen.group_id}/players", json={"name": "Чужой"})
    renamed = await client.patch(f"/api/players/{player}", json={"name": "Чужой"})
    removed = await client.delete(f"/api/players/{player}")
    invited = await client.post(f"/api/players/{player}/invite")

    assert [r.status_code for r in (added, renamed, removed, invited)] == [403] * 4


async def test_a_stranger_cannot_run_a_tournament_without_an_organiser(
    client: AsyncClient, seen: TournamentView
) -> None:
    scored = await client.put(
        f"/api/tournaments/{seen.id}/rounds/1/courts/1", json={"score_a": 14, "score_b": 10}
    )
    finished = await client.post(f"/api/tournaments/{seen.id}/finish")

    assert [scored.status_code, finished.status_code] == [403, 403]


async def test_whoever_started_it_in_the_chat_keeps_the_roster_on_the_web(
    client: AsyncClient, session: AsyncSession, seen: TournamentView
) -> None:
    await organise(session, seen, "stranger@example.com")

    group = await client.get(f"/api/groups/{seen.group_id}")
    added = await client.post(f"/api/groups/{seen.group_id}/players", json={"name": "Костя"})
    mine = await client.get("/api/groups")

    assert group.json()["is_owner"] is True
    assert added.status_code == 201
    assert [entry["id"] for entry in mine.json()] == [str(seen.group_id)]


async def test_a_player_who_did_not_start_it_sees_the_group_without_controls(
    client: AsyncClient, session: AsyncSession, seen: TournamentView, mailer: InMemoryMailer
) -> None:
    await organise(session, seen, "stranger@example.com")
    invited = await client.post(f"/api/players/{seen.standings[0].player_id}/invite")
    await sign_in(client, mailer, "anya@example.com")
    await client.post("/api/invites/redeem", json={"token": invited.json()["token"]})

    group = await client.get(f"/api/groups/{seen.group_id}")
    added = await client.post(f"/api/groups/{seen.group_id}/players", json={"name": "Костя"})

    assert group.json()["is_owner"] is False
    assert added.status_code == 403
