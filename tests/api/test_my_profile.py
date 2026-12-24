"""The page that answers "who does the site think I am"."""

from __future__ import annotations

from typing import TYPE_CHECKING

from conftest import OWNER_EMAIL, seed_tournament, sign_in
from padel_tour.db import PROVIDER_EMAIL, PROVIDER_TELEGRAM
from padel_tour.services import (
    account_for_identity,
    claim_player,
    ensure_identity,
    issue_sign_in_link,
)

if TYPE_CHECKING:
    from httpx import AsyncClient
    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.services.mail import InMemoryMailer


async def test_a_stranger_has_no_profile(client: AsyncClient) -> None:
    assert (await client.get("/api/me/profile")).status_code == 401


async def test_a_guest_has_not_said_who_they_are(client: AsyncClient) -> None:
    """A guest holds a session, so this is not the same refusal as the one above."""
    started = await client.post(
        "/api/play",
        json={
            "names": ["Аня", "Боря", "Вика", "Гена"],
            "format": "americano",
            "points_per_match": 24,
            "pairing_pattern": "crossover",
            "rounds": None,
            "source": None,
        },
    )
    assert started.is_success, started.text

    assert (await client.get("/api/me/profile")).status_code == 401


async def test_signing_in_by_email_shows_the_address(
    client: AsyncClient, mailer: InMemoryMailer
) -> None:
    await sign_in(client, mailer)

    assert (await client.get("/api/me/profile")).json() == {
        "display_name": None,
        "email": OWNER_EMAIL,
        "telegram_id": None,
        "plays_as": [],
    }


async def test_a_link_from_the_bot_shows_the_telegram_account(
    client: AsyncClient, session: AsyncSession
) -> None:
    account = await ensure_identity(session, PROVIDER_TELEGRAM, "4242", display_name="Корней")
    token = await issue_sign_in_link(session, account)
    await session.commit()
    assert (await client.post("/api/auth/enter", json={"token": token})).is_success

    body = (await client.get("/api/me/profile")).json()

    assert (body["display_name"], body["telegram_id"], body["email"]) == ("Корней", "4242", None)


async def test_it_names_your_players_and_nobody_elses(
    client: AsyncClient, session: AsyncSession, mailer: InMemoryMailer
) -> None:
    await sign_in(client, mailer)
    me = await account_for_identity(session, PROVIDER_EMAIL, OWNER_EMAIL)
    assert me is not None
    other = await ensure_identity(session, PROVIDER_TELEGRAM, "7")
    view = await seed_tournament(session, owner=me)
    mine, theirs = view.standings[0], view.standings[1]
    await claim_player(session, mine.player_id, me)
    await claim_player(session, theirs.player_id, other)
    await session.commit()

    response = await client.get("/api/me/profile")

    assert response.json()["plays_as"] == [
        {"id": str(mine.player_id), "name": mine.name, "group_name": "Вторничный падел"}
    ]
    assert str(me.id) not in response.text
