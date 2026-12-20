"""No module grows past the size a reviewer can hold in their head.

A long module is a module with more than one job, and more than one job is what makes a diff
hard to review: the change you are reading sits next to code it has nothing to do with. The
limit is a prompt to split by responsibility, not by line count (CLAUDE.md, "Size and shape").

Modules that were already over the limit when it was introduced are listed below. The list
only shrinks: a listed module that fits again fails the test until it is taken off, so the
exemption cannot outlive the reason for it.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

LIMITS = {ROOT / "src": 300, ROOT / "tests": 500}

#: Over the limit on 2026-12-20, each to be split in its own PR
#: (docs/superpowers/specs/2026-12-20-coding-rules-design.md).
GRANDFATHERED = frozenset(
    {
        "src/padel_tour/bot/handlers.py",
        "src/padel_tour/cli.py",
        "src/padel_tour/bot/screens.py",
        "src/padel_tour/services/tournaments.py",
        "src/padel_tour/db/models.py",
        "src/padel_tour/services/admin.py",
        "src/padel_tour/services/views.py",
        "tests/bot/test_handlers.py",
        "tests/api/test_admin.py",
    }
)


def line_count(path: Path) -> int:
    with path.open(encoding="utf-8") as handle:
        return sum(1 for _ in handle)


def sizes() -> dict[str, tuple[int, int]]:
    """Every module's length and its limit, keyed by path from the repository root."""
    return {
        path.relative_to(ROOT).as_posix(): (line_count(path), limit)
        for root, limit in LIMITS.items()
        for path in sorted(root.rglob("*.py"))
    }


def test_no_module_is_over_the_limit() -> None:
    over = {
        name: f"{lines} > {limit}"
        for name, (lines, limit) in sizes().items()
        if lines > limit and name not in GRANDFATHERED
    }
    assert not over, f"split these by responsibility: {over}"


def test_the_exemptions_are_still_needed() -> None:
    measured = sizes()
    stale = sorted(
        name
        for name in GRANDFATHERED
        if name not in measured or measured[name][0] <= measured[name][1]
    )
    assert not stale, f"within the limit or gone, take them off GRANDFATHERED: {stale}"
