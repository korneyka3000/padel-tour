"""Fill a database with groups mid-tournament, for the load test to play against.

**Never point this at production.** It refuses a Neon host unless the branch is named in
``--allow-host``, because a load test writes scores and a stray ``DATABASE_URL`` in a shell
is exactly how that would end up in a real group's history.

    DATABASE_URL=postgresql://padel:padel@localhost:55432/padel \\
        uv run python scripts/load/seed.py --groups 10 --out /tmp/load.json

Each group gets 16 players, each player an account with a live session, and one Americano
in progress. The output lists, per group, the tournament id and one session cookie per
player — enough for the driver to act as everyone at once.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import uuid
from pathlib import Path

from padel_tour.db import create_engine, create_session_factory, database_url
from padel_tour.db.session import create_all
from padel_tour.engine import Format, TournamentConfig
from padel_tour.services import (
    add_player,
    claim_player,
    create_group,
    ensure_identity,
    open_session,
    start_tournament,
)

PLAYERS_PER_GROUP = 16


async def seed(groups: int) -> list[dict[str, object]]:
    engine = create_engine(database_url())
    await create_all(engine)
    factory = create_session_factory(engine)
    out: list[dict[str, object]] = []
    run = uuid.uuid4().hex[:6]
    try:
        for g in range(groups):
            async with factory() as session:
                owner = await ensure_identity(session, "load", f"{run}-{g}-0", display_name="P0")
                group = await create_group(session, f"load-{run}-{g}", owner_account_id=owner.id)
                cookies: list[str] = []
                player_ids: list[uuid.UUID] = []
                for p in range(PLAYERS_PER_GROUP):
                    account = (
                        owner
                        if p == 0
                        else await ensure_identity(
                            session, "load", f"{run}-{g}-{p}", display_name=f"P{p}"
                        )
                    )
                    player = await add_player(session, group.id, f"Player {p:02d}")
                    await claim_player(session, player.id, account)
                    player_ids.append(player.id)
                    cookies.append(await open_session(session, account))
                view = await start_tournament(
                    session,
                    group.id,
                    player_ids,
                    TournamentConfig(Format.AMERICANO, points_per_match=24),
                    actor=owner,
                )
                await session.commit()
                out.append(
                    {
                        "group": str(group.id),
                        "tournament": str(view.id),
                        "cookies": cookies,
                        "players": [str(pid) for pid in player_ids],
                    }
                )
    finally:
        await engine.dispose()
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--groups", type=int, default=10)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--allow-host", default="", help="a non-production host to permit")
    args = parser.parse_args()

    url = database_url()
    host = url.split("@", 1)[-1].split("/", 1)[0]
    local = host.startswith(("localhost", "127.0.0.1"))
    if not local and host != args.allow_host:
        raise SystemExit(
            f"refusing to seed {host}: pass --allow-host {host} if it is a test branch"
        )

    args.out.write_text(json.dumps(asyncio.run(seed(args.groups))))
    print(f"seeded {args.groups} groups into {host} -> {args.out}")


if __name__ == "__main__":
    main()
