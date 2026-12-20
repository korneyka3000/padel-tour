"""Signing in as an administrator, for the admin endpoint tests."""

from __future__ import annotations

from typing import TYPE_CHECKING

from conftest import OWNER_EMAIL, sign_in

if TYPE_CHECKING:
    import pytest
    from httpx import AsyncClient

    from padel_tour.services.mail import InMemoryMailer


async def become_admin(
    client: AsyncClient, mailer: InMemoryMailer, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ADMIN_EMAILS", OWNER_EMAIL)
    await sign_in(client, mailer)
