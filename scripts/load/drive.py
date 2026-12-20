"""Play many evenings at once against a running API, and report what it cost.

Two modes, because they answer different questions:

``evening``
    What real use looks like, compressed. Every group plays its Americano round by round:
    all sixteen phones open the tournament, then on each court one or **both** pairs enter
    the score at nearly the same moment — the race the row lock exists for — and everyone
    reloads. Answers "does a Tuesday with N groups work, and does every score land".

``flood``
    No think time: ``--users`` clients reading the same tournament back to back. Answers
    "where does one instance saturate", which is the number to compare against expected
    peak, not a load anyone will produce.

    uv run python scripts/load/drive.py --base http://127.0.0.1:8000 --seed /tmp/load.json \\
        --mode evening --rounds 3

Points only at what you give it in ``--base``. Run it against a local server or a preview
deployment on a Neon test branch, never at production — it writes scores.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
import statistics
import time
from collections import defaultdict
from pathlib import Path

import httpx

COOKIE = "pt_session"
COURTS = 4


class Stats:
    def __init__(self) -> None:
        self.latency: dict[str, list[float]] = defaultdict(list)
        self.status: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
        self.errors: list[str] = []

    async def call(
        self, client: httpx.AsyncClient, name: str, method: str, url: str, json: object = None
    ) -> httpx.Response | None:
        started = time.perf_counter()
        try:
            response = await client.request(method, url, json=json)
        except httpx.HTTPError as exc:
            self.status[name][0] += 1
            self.errors.append(f"{name}: {type(exc).__name__} {exc}")
            return None
        self.latency[name].append((time.perf_counter() - started) * 1000)
        self.status[name][response.status_code] += 1
        if response.status_code >= 500:
            self.errors.append(f"{name}: {response.status_code} {response.text[:200]}")
        return response

    def report(self, wall: float) -> str:
        total = sum(len(v) for v in self.latency.values())
        lines = [f"{total} requests in {wall:.1f}s = {total / wall:.1f} rps"]
        lines.append(f"{'endpoint':<14}{'n':>6}{'p50':>8}{'p95':>8}{'p99':>8}{'max':>8}  status")
        for name, values in sorted(self.latency.items()):
            q = statistics.quantiles(values, n=100) if len(values) > 1 else values * 99
            codes = dict(self.status[name])
            lines.append(
                f"{name:<14}{len(values):>6}{q[49]:>8.0f}{q[94]:>8.0f}{q[98]:>8.0f}"
                f"{max(values):>8.0f}  {codes}"
            )
        lines.extend(self.errors[:10])
        return "\n".join(lines)


def client_for(base: str, cookie: str) -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=base, cookies={COOKIE: cookie}, timeout=30)


async def evening(base: str, group: dict, rounds: int, stats: Stats, think: float) -> list[str]:
    """One group's night. Returns anything that came out wrong."""
    tid = group["tournament"]
    clients = [client_for(base, c) for c in group["cookies"]]
    by_player = dict(zip(group["players"], clients, strict=True))
    problems: list[str] = []

    async def look(client: httpx.AsyncClient) -> dict | None:
        await asyncio.sleep(random.uniform(0, think))
        response = await stats.call(client, "GET tournament", "GET", f"/api/tournaments/{tid}")
        return response.json() if response is not None and response.status_code == 200 else None

    try:
        await asyncio.gather(*(stats.call(c, "GET me", "GET", "/api/auth/me") for c in clients))
        for number in range(1, rounds + 1):
            views = [v for v in await asyncio.gather(*(look(c) for c in clients)) if v]
            if not views:
                problems.append(f"{tid}: nobody could open round {number}")
                return problems
            matches = views[0]["rounds"][number - 1]["matches"]
            expected: dict[int, tuple[int, int]] = {}
            writes = []
            for match in matches:
                a = random.randint(0, 24)
                expected[match["court"]] = (a, 24 - a)
                # Somebody on this court, as the API insists; half the time one from each
                # pair, both at once — two phones racing to enter the same result.
                on_court = [by_player[match["team_a_ids"][0]], by_player[match["team_b_ids"][0]]]
                writers = on_court if random.random() < 0.5 else on_court[:1]
                url = f"/api/tournaments/{tid}/rounds/{number}/courts/{match['court']}"
                body = {"score_a": a, "score_b": 24 - a}
                writes.extend(stats.call(w, "PUT score", "PUT", url, json=body) for w in writers)
            await asyncio.gather(*writes)
            views = [v for v in await asyncio.gather(*(look(c) for c in clients)) if v]
            stored = {
                m["court"]: (m["score_a"], m["score_b"])
                for m in views[-1]["rounds"][number - 1]["matches"]
            }
            if stored != expected:
                problems.append(f"{tid} round {number}: stored {stored} expected {expected}")
    finally:
        await asyncio.gather(*(c.aclose() for c in clients))
    return problems


async def flood(base: str, groups: list[dict], users: int, seconds: float, stats: Stats) -> None:
    deadline = time.perf_counter() + seconds

    async def one(i: int) -> None:
        group = groups[i % len(groups)]
        async with client_for(base, group["cookies"][i % len(group["cookies"])]) as client:
            while time.perf_counter() < deadline:
                await stats.call(
                    client, "GET tournament", "GET", f"/api/tournaments/{group['tournament']}"
                )

    await asyncio.gather(*(one(i) for i in range(users)))


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", required=True)
    parser.add_argument("--seed", type=Path, required=True)
    parser.add_argument("--mode", choices=["evening", "flood"], default="evening")
    parser.add_argument("--groups", type=int, default=0, help="0 = every seeded group")
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--think", type=float, default=2.0, help="seconds phones spread over")
    parser.add_argument("--users", type=int, default=50)
    parser.add_argument("--seconds", type=float, default=30)
    args = parser.parse_args()

    groups = json.loads(args.seed.read_text())
    if args.groups:
        groups = groups[: args.groups]
    stats = Stats()
    started = time.perf_counter()
    if args.mode == "evening":
        results = await asyncio.gather(
            *(evening(args.base, g, args.rounds, stats, args.think) for g in groups)
        )
        problems = [p for r in results for p in r]
    else:
        await flood(args.base, groups, args.users, args.seconds, stats)
        problems = []
    print(stats.report(time.perf_counter() - started))
    print(f"data problems: {len(problems)}")
    for p in problems[:10]:
        print("  ", p)


if __name__ == "__main__":
    asyncio.run(main())
