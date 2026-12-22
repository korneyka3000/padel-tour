"""The whole visit of somebody who never signs in, over HTTP."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from httpx import ASGITransport, AsyncClient, Response

from conftest import sign_in
from padel_tour.services import guests as guests_module
from padel_tour.services.feedback import ANONYMOUS_PER_HOUR
from padel_tour.services.notify import InMemoryNotifier

if TYPE_CHECKING:
    from fastapi import FastAPI

    from padel_tour.services.mail import InMemoryMailer

NAMES = ["Аня", "Боря", "Вика", "Гена"]


async def play(client: AsyncClient, **extra: object) -> Response:
    response = await client.post("/api/play", json={"names": NAMES, "format": "americano", **extra})
    assert response.status_code == 201, response.text
    return response


def another_browser(app: FastAPI) -> AsyncClient:
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


async def test_a_stranger_plays_a_tournament_to_the_end(client: AsyncClient) -> None:
    tournament = (await play(client)).json()
    assert tournament["viewer"]["is_organiser"]

    for number in range(1, tournament["total_rounds"] + 1):
        response = await client.put(
            f"/api/tournaments/{tournament['id']}/rounds/{number}/courts/1",
            json={"score_a": 14, "score_b": 10},
        )
        assert response.status_code == 200, response.text
    finished = await client.post(f"/api/tournaments/{tournament['id']}/finish")

    assert finished.status_code == 200, finished.text
    assert finished.json()["finished"]
    assert finished.json()["standings"][0]["played"] == 3


async def test_a_mexicano_draws_its_next_round(client: AsyncClient) -> None:
    tournament = (await play(client, format="mexicano", rounds=2)).json()
    path = f"/api/tournaments/{tournament['id']}"
    await client.put(f"{path}/rounds/1/courts/1", json={"score_a": 14, "score_b": 10})

    response = await client.post(f"{path}/next-round")

    assert response.status_code == 200, response.text
    assert len(response.json()["rounds"]) == 2


async def test_the_link_shows_the_table_and_grants_nothing(
    app: FastAPI, client: AsyncClient
) -> None:
    tournament = (await play(client)).json()
    path = f"/api/tournaments/{tournament['id']}"
    score = {"score_a": 14, "score_b": 10}

    async with another_browser(app) as stranger:
        seen = await stranger.get(path)
        refused = await stranger.put(f"{path}/rounds/1/courts/1", json=score)
        # Holding a guest session of one's own must not help either.
        await play(stranger)
        still_refused = [
            await stranger.put(f"{path}/rounds/1/courts/1", json=score),
            await stranger.post(f"{path}/reroll"),
            await stranger.post(f"{path}/finish"),
            await stranger.get(f"/api/groups/{tournament['group_id']}"),
        ]

    assert seen.status_code == 200
    assert not seen.json()["viewer"]["is_member"]
    assert refused.status_code == 401
    assert [answer.status_code for answer in still_refused] == [403] * 4


async def test_a_second_tournament_does_not_wait_for_the_first(client: AsyncClient) -> None:
    first = (await play(client)).json()
    second = (await play(client)).json()

    assert first["id"] != second["id"]
    assert (await client.get(f"/api/tournaments/{first['id']}")).json()["viewer"]["is_organiser"]


async def test_a_guest_is_not_signed_in(client: AsyncClient) -> None:
    tournament = (await play(client)).json()
    group = f"/api/groups/{tournament['group_id']}"
    player = tournament["standings"][0]["player_id"]

    answers = [
        await client.get("/api/auth/me"),
        await client.get("/api/me/tournaments"),
        await client.post("/api/groups", json={"name": "Ещё одна"}),
        await client.post(f"{group}/players", json={"name": "Даша"}),
        await client.post(
            f"{group}/tournaments", json={"player_ids": [player], "format": "americano"}
        ),
        await client.post(f"/api/players/{player}/invite"),
        await client.post("/api/invites/redeem", json={"token": "whatever"}),
    ]

    assert [answer.status_code for answer in answers] == [401] * len(answers)


async def test_signing_in_keeps_the_tournament(client: AsyncClient, mailer: InMemoryMailer) -> None:
    tournament = (await play(client)).json()

    await sign_in(client, mailer)

    seen = await client.get(f"/api/tournaments/{tournament['id']}")
    assert seen.json()["viewer"]["is_organiser"]
    me = (await client.get("/api/auth/me")).json()
    assert [group["id"] for group in me["groups"]] == [tournament["group_id"]]


@pytest.mark.parametrize(
    "body",
    [
        {"names": ["Аня", "Боря", "Вика", "   "]},
        {"names": []},
        {"names": [f"Игрок {number}" for number in range(52)]},
        {"names": NAMES, "points_per_match": 10**12},
    ],
)
async def test_nonsense_is_refused_and_leaves_no_session(
    client: AsyncClient, body: dict[str, object]
) -> None:
    response = await client.post("/api/play", json={"format": "americano", **body})

    assert response.status_code == 422
    assert not client.cookies


async def test_a_refused_draw_leaves_no_session(client: AsyncClient) -> None:
    response = await client.post("/api/play", json={"names": NAMES[:3], "format": "americano"})

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_player_count"
    assert not client.cookies


async def test_too_many_starts_say_so(client: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(guests_module, "GUESTS_PER_HOUR", 0)

    response = await client.post("/api/play", json={"names": NAMES, "format": "americano"})

    assert response.status_code == 429
    assert response.json()["code"] == "too_many_starts"


async def test_a_guest_writes_feedback_as_a_stranger(app: FastAPI, client: AsyncClient) -> None:
    """Otherwise each new guest would bring a fresh allowance of messages to the admins."""
    app.state.notifier = InMemoryNotifier()
    for number in range(ANONYMOUS_PER_HOUR):
        await client.post("/api/feedback", json={"body": f"#{number}"})
    await play(client)

    response = await client.post("/api/feedback", json={"body": "ещё"})

    assert response.status_code == 429
