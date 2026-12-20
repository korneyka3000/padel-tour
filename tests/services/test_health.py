"""The database half of the health check, against a database that is not there."""

from __future__ import annotations

from urllib.parse import urlsplit, urlunsplit

from padel_tour.db import create_engine, create_session_factory
from padel_tour.services.health import database_state


def unreachable(url: str) -> str:
    """The same database URL, pointed at a port nothing listens on."""
    parts = urlsplit(url)
    host = parts.hostname or "localhost"
    credentials = parts.netloc.rpartition("@")[0]
    netloc = f"{credentials}@{host}:1" if credentials else f"{host}:1"
    return urlunsplit(parts._replace(netloc=netloc))


async def test_a_database_that_cannot_be_reached_says_so(database_url: str) -> None:
    engine = create_engine(unreachable(database_url))
    try:
        async with create_session_factory(engine)() as session:
            assert await database_state(session) == "unreachable"
    finally:
        await engine.dispose()
