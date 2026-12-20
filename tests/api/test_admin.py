"""The administrator's endpoints, and the two things about them that must never slip.

**Shut by default.** The first test walks the OpenAPI document and demands a refusal from
every ``/api/admin`` path there is, rather than from a list somebody maintains. A route added
next month without its dependency fails here, named, instead of being open and quiet — which
is the only failure mode of an admin API that nobody notices.

**Nothing secret leaves.** The table browser will show any table in the schema, including
``sessions`` and ``magic_links``. Those hold hashes rather than tokens, so one would grant
nothing, but a screen that prints secret-shaped values teaches a habit, and the redaction is
by column name across every table so a new table with the same column is covered on arrival.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from admin_kit import become_admin
from sqlalchemy import select

from conftest import OWNER_EMAIL, seed_tournament, sign_in
from padel_tour.api.app import create_app
from padel_tour.db import PROVIDER_EMAIL, LoginSession
from padel_tour.services import (
    create_group,
    ensure_identity,
)

if TYPE_CHECKING:
    from httpx import AsyncClient
    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.services.mail import InMemoryMailer

#: Every admin route, as (method, path-with-holes), read from the app rather than listed.
ADMIN_ROUTES = sorted(
    (method.upper(), path)
    for path, operations in create_app().openapi()["paths"].items()
    if path.startswith("/api/admin")
    for method in operations
)

#: A value for every path parameter. Any well-formed one will do — these tests are about
#: being refused, and a refusal must come before the row is looked for.
FILLER = "00000000-0000-4000-8000-000000000000"


def concrete(path: str) -> str:
    """A path with every hole filled, so the refusal is the only thing being measured."""
    for hole in ("{group_id}", "{player_id}", "{tournament_id}"):
        path = path.replace(hole, FILLER)
    return path.replace("{name}", "accounts")


# ------------------------------------------------------------------------- shut by default


def test_there_are_admin_routes_to_check() -> None:
    """A discovery bug here would make every test below pass by finding nothing."""
    assert len(ADMIN_ROUTES) > 8


@pytest.mark.parametrize(("method", "path"), ADMIN_ROUTES, ids=str)
async def test_a_stranger_is_refused(client: AsyncClient, method: str, path: str) -> None:
    response = await client.request(method, concrete(path))

    assert response.status_code == 401, f"{method} {path} answered a signed-out caller"


@pytest.mark.parametrize(("method", "path"), ADMIN_ROUTES, ids=str)
async def test_an_ordinary_account_is_refused(
    client: AsyncClient,
    mailer: InMemoryMailer,
    monkeypatch: pytest.MonkeyPatch,
    method: str,
    path: str,
) -> None:
    """Signed in is not the same as allowed, and 403 says which of the two is missing."""
    monkeypatch.delenv("ADMIN_EMAILS", raising=False)
    monkeypatch.delenv("ADMIN_TELEGRAM_IDS", raising=False)
    await sign_in(client, mailer)

    response = await client.request(method, concrete(path))

    assert response.status_code == 403, f"{method} {path} answered an ordinary account"


# -------------------------------------------------------------------------------- reading


async def test_the_overview_counts_what_is_there(
    client: AsyncClient,
    session: AsyncSession,
    mailer: InMemoryMailer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await seed_tournament(session)
    await session.commit()
    await become_admin(client, mailer, monkeypatch)

    body = (await client.get("/api/admin/totals")).json()

    assert body["groups"] == 1
    assert body["players"] == 8
    assert body["tournaments"] == 1
    assert body["accounts"] >= 1


async def test_accounts_carry_the_ways_in(
    client: AsyncClient, mailer: InMemoryMailer, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Most accounts have no display name, so the identity is the only way to tell who."""
    await become_admin(client, mailer, monkeypatch)

    body = (await client.get("/api/admin/accounts")).json()

    ways = [
        (entry["provider"], entry["external_id"]) for row in body for entry in row["identities"]
    ]
    assert (PROVIDER_EMAIL, OWNER_EMAIL) in ways


async def test_an_admin_sees_a_group_they_are_not_in(
    client: AsyncClient,
    session: AsyncSession,
    mailer: InMemoryMailer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    other = await ensure_identity(session, PROVIDER_EMAIL, "elsewhere@example.com")
    await create_group(session, "Чужая группа", owner_account_id=other.id)
    await session.commit()
    await become_admin(client, mailer, monkeypatch)

    names = [row["name"] for row in (await client.get("/api/admin/groups")).json()]

    assert "Чужая группа" in names


# ------------------------------------------------------------------------- the table browser


async def test_the_browser_lists_every_table(
    client: AsyncClient, mailer: InMemoryMailer, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Read off the metadata, so a table added by a migration appears without being listed."""
    await become_admin(client, mailer, monkeypatch)

    names = {row["name"] for row in (await client.get("/api/admin/tables")).json()}

    assert {"accounts", "groups", "players", "tournaments", "sessions"} <= names


async def test_a_page_shows_what_is_stored(
    client: AsyncClient,
    session: AsyncSession,
    mailer: InMemoryMailer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await seed_tournament(session)
    await session.commit()
    await become_admin(client, mailer, monkeypatch)

    body = (await client.get("/api/admin/tables/players")).json()

    assert body["total"] == 8
    assert "name" in body["columns"]
    assert len(body["rows"]) == 8


async def test_a_token_hash_never_leaves(
    client: AsyncClient,
    session: AsyncSession,
    mailer: InMemoryMailer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Signing in created a session row, so there is a real hash to withhold.

    Checked against the stored value rather than the word: the column name appears in
    ``redacted`` on purpose, so that its absence from the rows is stated rather than
    mysterious, and asserting on the word would only have caught that.
    """
    await become_admin(client, mailer, monkeypatch)
    stored = await session.scalar(select(LoginSession.token_hash))
    assert stored, "no session row, so this test proved nothing"

    response = await client.get("/api/admin/tables/sessions")
    body = response.json()

    assert stored not in response.text
    assert "token_hash" not in body["columns"]
    assert all("token_hash" not in row for row in body["rows"])
    assert body["redacted"] == ["token_hash"]


@pytest.mark.parametrize("table", ["sessions", "magic_links", "invites"])
async def test_every_table_holding_a_hash_withholds_it(
    client: AsyncClient,
    mailer: InMemoryMailer,
    monkeypatch: pytest.MonkeyPatch,
    table: str,
) -> None:
    """By column name across the schema, so a new table with one is covered on arrival."""
    await become_admin(client, mailer, monkeypatch)

    body = (await client.get(f"/api/admin/tables/{table}")).json()

    assert "token_hash" not in body["columns"]


async def test_an_unknown_table_is_404_not_a_crash(
    client: AsyncClient, mailer: InMemoryMailer, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The name comes from a URL, so it is a stranger's string until proven otherwise."""
    await become_admin(client, mailer, monkeypatch)

    assert (await client.get("/api/admin/tables/pg_user")).status_code == 404
