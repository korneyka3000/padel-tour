"""No module grows past the size a reviewer can hold in their head.

A long module is a module with more than one job, and more than one job is what makes a diff
hard to review: the change you are reading sits next to code it has nothing to do with. The
limit is a prompt to split by responsibility, not by line count (CLAUDE.md, "Size and shape").

There are no exemptions. The modules that were over the limit when it was introduced were
split by 2026-12-20, and the list that excused them went with them.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

LIMITS = {ROOT / "src": 300, ROOT / "tests": 500}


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
    over = {name: f"{lines} > {limit}" for name, (lines, limit) in sizes().items() if lines > limit}
    assert not over, f"split these by responsibility: {over}"
