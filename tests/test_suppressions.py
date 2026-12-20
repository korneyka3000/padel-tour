"""Every escape hatch from the checkers is counted, and says why it is there.

`# noqa`, `# ty: ignore`, `Any` and `cast` each switch a check off at one spot. One of them
is sometimes the honest answer, when a library's contract really is untyped. Twenty of them
are a type checker that no longer checks. Two rules keep it at the first:

* each suppression gives its reason on the same line, after `` - ``, so a reviewer does not
  have to guess whether it was a shortcut;
* the number of each kind cannot grow. Removing one is welcome and lowers the budget in the
  same PR; adding one needs a reason good enough to raise it, in the open.
"""

from __future__ import annotations

import io
import re
import tokenize
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKED = ("src", "tests", "scripts", "migrations", "api")

#: The ceiling for each kind. Lower it when you remove one; raise it only with a reason in
#: the PR's "Where to look".
BUDGET = {"noqa": 26, "ty: ignore": 0, "Any": 10, "cast": 20}

SUPPRESSION = re.compile(r"#\s*(noqa|ty:\s*ignore|type:\s*ignore)\b(?P<rest>.*)")
REASON = re.compile(r"\s+-\s+\S")


def python_files() -> list[Path]:
    return [path for folder in CHECKED for path in sorted((ROOT / folder).rglob("*.py"))]


def scan(path: Path) -> tuple[Counter[str], list[str]]:
    """Count the escape hatches in one file and list the suppressions that give no reason."""
    counts: Counter[str] = Counter()
    unexplained: list[str] = []
    source = path.read_text(encoding="utf-8")
    tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    for index, token in enumerate(tokens):
        if token.type == tokenize.COMMENT:
            match = SUPPRESSION.search(token.string)
            if match is None:
                continue
            kind = "noqa" if match.group(1) == "noqa" else "ty: ignore"
            counts[kind] += 1
            if not REASON.search(match.group("rest")):
                where = f"{path.relative_to(ROOT)}:{token.start[0]}"
                unexplained.append(f"{where}: {token.string.strip()}")
        elif token.type == tokenize.NAME and token.string in {"Any", "cast"}:
            following = tokens[index + 1] if index + 1 < len(tokens) else None
            is_import = token.line.lstrip().startswith(("from ", "import "))
            if token.string == "Any" and not is_import:
                counts["Any"] += 1
            if token.string == "cast" and following is not None and following.string == "(":
                counts["cast"] += 1
    return counts, unexplained


def survey() -> tuple[Counter[str], list[str]]:
    total: Counter[str] = Counter()
    unexplained: list[str] = []
    for path in python_files():
        counts, missing = scan(path)
        total.update(counts)
        unexplained.extend(missing)
    return total, unexplained


def test_every_suppression_says_why() -> None:
    _, unexplained = survey()
    assert not unexplained, (
        "add the reason after the rule code, as `# noqa: S603 - why`:\n" + "\n".join(unexplained)
    )


def test_no_kind_grows_past_its_budget() -> None:
    counts, _ = survey()
    over = {
        kind: f"{counts[kind]} > {limit}" for kind, limit in BUDGET.items() if counts[kind] > limit
    }
    assert not over, f"new escape hatches: {over}. Fix the type, or raise BUDGET with a reason"


def test_the_budget_is_tight() -> None:
    """A budget above the count is room for the next one to slip in unnoticed."""
    counts, _ = survey()
    slack = {
        kind: f"{counts[kind]} < {limit}" for kind, limit in BUDGET.items() if counts[kind] < limit
    }
    assert not slack, f"fewer than budgeted, lower BUDGET to match: {slack}"
