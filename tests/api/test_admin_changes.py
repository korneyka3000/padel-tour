"""The administrator's endpoints that change things: deletes, players, owners, merges, names.

Every one of these also sits behind the refusal checks in ``test_admin.py``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from admin_kit import become_admin

from conftest import OWNER_EMAIL, seed_tournament
from padel_tour.db import PROVIDER_EMAIL, PROVIDER_TELEGRAM
from padel_tour.services import (
    account_for_identity,
    account_for_session,
    claim_player,
    create_group,
    ensure_identity,
    open_session,
)

if TYPE_CHECKING:
    import pytest
    from httpx import AsyncClient
    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.db import Account
    from padel_tour.services.mail import InMemoryMailer


# -------------------------------------------------------------------------------- writing


async def test_deleting_a_group_says_what_it_took(
    client: AsyncClient,
    session: AsyncSession,
    mailer: InMemoryMailer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The cascade is the whole danger, so the count is part of the answer."""
    view = await seed_tournament(session, rounds_to_play=1)
    await session.commit()
    await become_admin(client, mailer, monkeypatch)

    preview = (await client.get(f"/api/admin/groups/{view.group_id}/impact")).json()
    response = await client.delete(f"/api/admin/groups/{view.group_id}")

    assert preview == {"name": "Вторничный падел", "players": 8, "tournaments": 1}
    assert response.json() == preview
    assert (await client.get(f"/api/tournaments/{view.id}")).status_code == 404


async def test_deleting_a_tournament_leaves_its_group(
    client: AsyncClient,
    session: AsyncSession,
    mailer: InMemoryMailer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    view = await seed_tournament(session, rounds_to_play=1)
    await session.commit()
    await become_admin(client, mailer, monkeypatch)

    assert (await client.delete(f"/api/admin/tournaments/{view.id}")).status_code == 204
    assert (await client.get(f"/api/tournaments/{view.id}")).status_code == 404
    assert {row["id"] for row in (await client.get("/api/admin/groups")).json()} == {
        str(view.group_id)
    }


async def test_a_player_can_be_attached_and_let_go(
    client: AsyncClient,
    session: AsyncSession,
    mailer: InMemoryMailer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The point of the people screen: bind a roster name to a person who is not you."""
    view = await seed_tournament(session)
    await session.commit()
    await become_admin(client, mailer, monkeypatch)
    me = await account_for_identity(session, PROVIDER_EMAIL, OWNER_EMAIL)
    assert me is not None
    player_id = view.standings[0].player_id

    attached = await client.post(
        f"/api/admin/players/{player_id}/attach", json={"account_id": str(me.id)}
    )
    claimed = (await client.get(f"/api/groups/{view.group_id}")).json()["players"]

    assert attached.status_code == 204
    assert any(row["id"] == str(player_id) and row["is_claimed"] for row in claimed)

    assert (await client.post(f"/api/admin/players/{player_id}/detach")).status_code == 204
    released = (await client.get(f"/api/groups/{view.group_id}")).json()["players"]
    assert not any(row["id"] == str(player_id) and row["is_claimed"] for row in released)


async def test_a_person_is_listed_with_the_group_each_name_is_from(
    client: AsyncClient,
    session: AsyncSession,
    mailer: InMemoryMailer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """One person is written down differently in each group, and a bare name says nothing."""
    person = await ensure_identity(session, PROVIDER_EMAIL, "plays@example.com")
    view = await seed_tournament(session, owner=person)
    held = view.standings[0]
    await claim_player(session, held.player_id, person)
    await session.commit()
    await become_admin(client, mailer, monkeypatch)

    people = (await client.get("/api/admin/accounts")).json()

    listed = next(row for row in people if row["id"] == str(person.id))["players"]
    assert listed == [
        {"id": str(held.player_id), "name": held.name, "group_name": "Вторничный падел"}
    ]


async def test_detaching_a_player_nobody_holds_is_not_an_error(
    client: AsyncClient,
    session: AsyncSession,
    mailer: InMemoryMailer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The caller asked for the player to be unheld, and they are."""
    view = await seed_tournament(session)
    await session.commit()
    await become_admin(client, mailer, monkeypatch)

    response = await client.post(f"/api/admin/players/{view.standings[0].player_id}/detach")

    assert response.status_code == 204


async def test_a_group_can_be_handed_to_nobody(
    client: AsyncClient,
    session: AsyncSession,
    mailer: InMemoryMailer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Not a clearing: no owner is the shape a chat makes, and it opens the group to members.

    This is how one stuck behind a departed owner gets unstuck.
    """
    other = await ensure_identity(session, PROVIDER_EMAIL, "gone@example.com")
    group = await create_group(session, "Осиротевшая", owner_account_id=other.id)
    await session.commit()
    await become_admin(client, mailer, monkeypatch)

    response = await client.put(f"/api/admin/groups/{group.id}/owner", json={"account_id": None})

    assert response.status_code == 204
    assert (await client.get(f"/api/groups/{group.id}")).json()["is_owner"] is True


# ---------------------------------------------------------------------------------- merging
#
# One person, two accounts. The doors mint different ones — a magic link resolves by address,
# a bot link by account — so somebody who used both appears twice with their history split
# down the middle. Merging is how it gets put back, and the interesting part is what it
# refuses to do.


async def two_of_me(session: AsyncSession) -> tuple[Account, Account]:
    by_mail = await ensure_identity(session, PROVIDER_EMAIL, "same.person@example.com")
    by_chat = await ensure_identity(session, PROVIDER_TELEGRAM, "424242")
    return by_mail, by_chat


async def test_merging_moves_everything_and_removes_the_spare(
    client: AsyncClient,
    session: AsyncSession,
    mailer: InMemoryMailer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    by_mail, by_chat = await two_of_me(session)
    view = await seed_tournament(session, owner=by_chat)
    # Whoever the tie-break puts first in an unplayed tournament — the name is not the point,
    # only that the same one comes out the other side.
    mine = view.standings[0]
    await claim_player(session, mine.player_id, by_chat)
    await session.commit()
    await become_admin(client, mailer, monkeypatch)

    response = await client.post(
        f"/api/admin/accounts/{by_chat.id}/merge", json={"into": str(by_mail.id)}
    )
    body = response.json()

    assert response.status_code == 200
    assert body["possible"] is True
    # Everything it was: the group it owned, the tournament it organised, the player it
    # held, and the way it signed in.
    assert body["moving"] == {
        "groups": 1,
        "tournaments": 1,
        "players": 1,
        "identities": 1,
    }
    assert [one["provider"] for one in body["gaining"]] == [PROVIDER_TELEGRAM]

    left = (await client.get("/api/admin/accounts")).json()
    assert str(by_chat.id) not in [row["id"] for row in left]
    survivor = next(row for row in left if row["id"] == str(by_mail.id))
    assert {one["provider"] for one in survivor["identities"]} == {
        PROVIDER_EMAIL,
        PROVIDER_TELEGRAM,
    }
    assert [one["name"] for one in survivor["players"]] == [mine.name]


async def test_the_preview_says_the_same_thing_beforehand(
    client: AsyncClient,
    session: AsyncSession,
    mailer: InMemoryMailer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The confirmation and the receipt cannot be allowed to disagree."""
    by_mail, by_chat = await two_of_me(session)
    view = await seed_tournament(session, owner=by_chat)
    await claim_player(session, view.standings[0].player_id, by_chat)
    await session.commit()
    await become_admin(client, mailer, monkeypatch)

    preview = await client.get(
        f"/api/admin/accounts/{by_chat.id}/merge-preview", params={"into": str(by_mail.id)}
    )
    done = await client.post(
        f"/api/admin/accounts/{by_chat.id}/merge", json={"into": str(by_mail.id)}
    )

    assert preview.json() == done.json()


async def test_two_email_accounts_refuse_to_merge(
    client: AsyncClient,
    session: AsyncSession,
    mailer: InMemoryMailer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """One account holds at most one login per provider, so this needs a decision.

    Which address to keep is not something a rule can answer, and guessing would silently
    throw one away.
    """
    one = await ensure_identity(session, PROVIDER_EMAIL, "first@example.com")
    two = await ensure_identity(session, PROVIDER_EMAIL, "second@example.com")
    await session.commit()
    await become_admin(client, mailer, monkeypatch)

    preview = await client.get(
        f"/api/admin/accounts/{one.id}/merge-preview", params={"into": str(two.id)}
    )
    attempt = await client.post(f"/api/admin/accounts/{one.id}/merge", json={"into": str(two.id)})

    assert preview.json()["possible"] is False
    assert preview.json()["conflicts"] == ["both sign in by email"]
    assert attempt.status_code == 409
    assert len((await client.get("/api/admin/accounts")).json()) >= 2


async def test_holding_two_players_in_one_group_refuses_to_merge(
    client: AsyncClient,
    session: AsyncSession,
    mailer: InMemoryMailer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Merging would assert that two people on one roster are the same person.

    Answered by detaching the wrong one, which is a decision, not a rule.
    """
    by_mail, by_chat = await two_of_me(session)
    view = await seed_tournament(session, owner=by_chat)
    await claim_player(session, view.standings[0].player_id, by_chat)
    await claim_player(session, view.standings[1].player_id, by_mail)
    await session.commit()
    await become_admin(client, mailer, monkeypatch)

    preview = await client.get(
        f"/api/admin/accounts/{by_chat.id}/merge-preview", params={"into": str(by_mail.id)}
    )

    assert preview.json()["possible"] is False
    assert preview.json()["conflicts"] == ["both hold a player in Вторничный падел"]


async def test_an_account_cannot_be_merged_into_itself(
    client: AsyncClient,
    session: AsyncSession,
    mailer: InMemoryMailer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """It would delete the survivor. Refused before anything is counted."""
    by_mail, _ = await two_of_me(session)
    await session.commit()
    await become_admin(client, mailer, monkeypatch)

    attempt = await client.post(
        f"/api/admin/accounts/{by_mail.id}/merge", json={"into": str(by_mail.id)}
    )

    assert attempt.status_code == 403


async def test_the_merged_account_is_signed_out_rather_than_carried_over(
    client: AsyncClient,
    session: AsyncSession,
    mailer: InMemoryMailer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A live session names a way in, and moving one is handing over a door.

    The person signs in again — through either identity, both of which now reach the same
    account, which is the entire point of having merged them.
    """
    by_mail, by_chat = await two_of_me(session)
    token = await open_session(session, by_chat)
    await session.commit()
    await become_admin(client, mailer, monkeypatch)

    await client.post(f"/api/admin/accounts/{by_chat.id}/merge", json={"into": str(by_mail.id)})

    assert await account_for_session(session, token) is None


# ------------------------------------------------------------------------------- the name
#
# What an account is called. It was in the schema, shown in the panel, and impossible to
# set: only the Mini App ever passed one, and nothing filled it in afterwards, so a list of
# accounts was a list of Telegram ids.


async def test_an_account_can_be_given_a_name(
    client: AsyncClient,
    session: AsyncSession,
    mailer: InMemoryMailer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The only way an email account ever gets one — an address is not a name."""
    nameless = await ensure_identity(session, PROVIDER_EMAIL, "who@example.com")
    await session.commit()
    await become_admin(client, mailer, monkeypatch)

    response = await client.patch(
        f"/api/admin/accounts/{nameless.id}", json={"display_name": "Корней"}
    )

    assert response.status_code == 204
    named = next(
        row
        for row in (await client.get("/api/admin/accounts")).json()
        if row["id"] == str(nameless.id)
    )
    assert named["display_name"] == "Корней"


async def test_a_name_can_be_taken_away(
    client: AsyncClient,
    session: AsyncSession,
    mailer: InMemoryMailer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A wrong name is worse than none, so refusing to remove one would make a typo stick."""
    named = await ensure_identity(session, PROVIDER_EMAIL, "oops@example.com", display_name="Хто")
    await session.commit()
    await become_admin(client, mailer, monkeypatch)

    await client.patch(f"/api/admin/accounts/{named.id}", json={"display_name": "   "})

    row = next(
        one
        for one in (await client.get("/api/admin/accounts")).json()
        if one["id"] == str(named.id)
    )
    assert row["display_name"] is None
