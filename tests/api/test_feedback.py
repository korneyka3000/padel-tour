"""The feedback form, and the admin screens that read what it collects."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from conftest import OWNER_EMAIL, sign_in
from padel_tour.services.feedback import ANONYMOUS_PER_HOUR
from padel_tour.services.notify import InMemoryNotifier

if TYPE_CHECKING:
    from fastapi import FastAPI
    from httpx import AsyncClient

    from padel_tour.services.mail import InMemoryMailer


async def become_admin(
    client: AsyncClient, mailer: InMemoryMailer, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ADMIN_EMAILS", OWNER_EMAIL)
    await sign_in(client, mailer)


@pytest.fixture
def notifier(app: FastAPI) -> InMemoryNotifier:
    remembered = InMemoryNotifier()
    app.state.notifier = remembered
    return remembered


async def test_a_stranger_can_write(client: AsyncClient, notifier: InMemoryNotifier) -> None:
    response = await client.post(
        "/api/feedback",
        json={"body": "Добавьте английский", "contact": "a@b.cy", "origin": "/t/123"},
    )

    assert response.status_code == 201, response.text
    assert response.json() == {"received": True}
    assert "Добавьте английский" in notifier.sent[0]
    assert "a@b.cy" in notifier.sent[0]


@pytest.mark.parametrize("body", ["", "   ", "\n\t"])
async def test_a_blank_message_is_refused(
    client: AsyncClient, notifier: InMemoryNotifier, body: str
) -> None:
    response = await client.post("/api/feedback", json={"body": body})

    assert response.status_code == 422
    assert notifier.sent == []


async def test_a_flood_of_strangers_gets_429_with_a_code(
    client: AsyncClient, notifier: InMemoryNotifier
) -> None:
    """Every accepted message still reaches the admins; the refused one does not."""
    for number in range(ANONYMOUS_PER_HOUR):
        response = await client.post("/api/feedback", json={"body": f"#{number}"})
        assert response.status_code == 201

    response = await client.post("/api/feedback", json={"body": "ещё"})

    assert response.status_code == 429
    assert response.json()["code"] == "too_much_feedback"
    assert len(notifier.sent) == ANONYMOUS_PER_HOUR


async def test_an_admin_reads_feedback_and_the_funnel(
    client: AsyncClient,
    mailer: InMemoryMailer,
    notifier: InMemoryNotifier,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await become_admin(client, mailer, monkeypatch)
    created = await client.post("/api/groups", json={"name": "Из сторис", "source": "Story"})
    assert created.status_code == 201, created.text
    await client.post("/api/feedback", json={"body": "Нужен King of the Court"})

    inbox = await client.get("/api/admin/feedback")
    funnel = await client.get("/api/admin/growth")

    assert inbox.status_code == 200
    [message] = inbox.json()
    assert message["body"] == "Нужен King of the Court"
    assert message["channel"] == "web"
    assert message["account_id"] is not None
    assert funnel.status_code == 200
    assert funnel.json()["groups"] == 1
    assert funnel.json()["sources"] == [{"source": "story", "groups": 1, "activated": 0}]
    assert notifier.sent


async def test_signed_in_feedback_carries_the_account(
    client: AsyncClient, mailer: InMemoryMailer, notifier: InMemoryNotifier
) -> None:
    await sign_in(client, mailer)

    response = await client.post("/api/feedback", json={"body": "Всё отлично"})

    assert response.status_code == 201
    assert "аноним" not in notifier.sent[0]
