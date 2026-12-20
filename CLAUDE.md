# CLAUDE.md

Rules for anyone (human or agent) writing code here. The goal is code the owner can review
quickly and trust. Why these rules exist: `docs/superpowers/specs/2026-12-20-coding-rules-design.md`.
How the code is laid out: `docs/ARCHITECTURE.md`. Past decisions: `docs/DECISIONS.md`
(read the relevant entry before reopening a question it settles).

## Commands

```bash
uv sync                                   # install
uv run pytest                             # tests (starts its own Postgres via testcontainers)
uv run ruff check . && uv run ruff format --check .
uv run ty check                           # warnings fail too
uv run lint-imports                       # layer contracts in pyproject.toml
uv run prek install --hook-type pre-commit --hook-type pre-push   # once per clone
cd web && npm ci && npm run check && npm run lint && npm test && npm run build
```

The pre-push hook runs exactly what CI runs. Do not push past a failing hook.

## Language

Code, comments, docstrings, error messages, commit messages: English. Specs and documents in
`docs/` and any text shown to users: Russian.

## Where code goes

Dependencies point inward only. Tests enforce this; do not work around them.

| What it is | Layer | Never imports |
|---|---|---|
| Rules of padel: draws, rounds, standings | `engine/` | anything outside the stdlib |
| A query: build, run, return rows | `repositories/` | `services`, interfaces |
| Models, engine/session setup, row ↔ engine-state mapping | `db/` | `services`, interfaces |
| A use case: who may do what, invariants, transactions' meaning | `services/` | `api`, `bot`, `cli` |
| HTTP: one route = parse request, call one service, return a schema | `api/` | `bot`, `cli` |
| Telegram: handler → screen → paint | `bot/` | `api`, `cli` |
| Command line | `cli` | `api`, `bot` |

- Permission checks live in `services`, never in routes or handlers: the bot calls services
  directly and must not be able to skip a check.
- No `select`, `session.execute` and friends outside `repositories/` and `db/`.
- Randomness and time come in as arguments (seed, `now`). The engine never reads a clock.
- Repositories return `None` / empty lists; the service decides whether that is an error.

## Size and shape

- A module does one thing and stays under **300 lines** in `src/`, 500 in `tests/`
  (`tests/test_module_size.py`). When a module approaches the limit, split it by
  responsibility into a package and re-export the public names from its `__init__.py`.
  Do not split by line count alone.
- A function fits on a screen. Ruff's complexity limits are the ceiling, not the target.
- **Second-consumer rule:** add an abstraction (Protocol, base class, factory, registry,
  config switch) only when a second real caller needs it. Until then write the direct code.
  Extensibility comes from clear boundaries and small modules, not from speculative layers.
- Keyword-only arguments for anything after the first two that could be confused.
- Prefer plain functions and frozen dataclasses / Pydantic models over classes with state.

## Types

- Every function is fully annotated, including tests. `ty check` must be clean of errors
  and warnings.
- `Any`, `cast`, `# ty: ignore` and `# noqa` are a last resort. Each one names the exact
  rule and says why, on the same line: `# noqa: S603 - our own interpreter, our own script`.
  A bare `# noqa` or `# type: ignore` is rejected. `tests/test_suppressions.py` counts every
  kind against a budget that can only go down.
- Fix the type rather than silence it. If a library's stubs are wrong, wrap the call in one
  small typed function and put the single ignore there.
- Never add a suppression to make CI green without saying so in the PR's
  "Where to look" section.

## Web

- `web/.oxlintrc.json` is strict and type-aware. Its `overrides` list files that predate a
  rule; that list only shrinks. Fix the code, do not add a file to it.
- Never pass a promise-returning function where React expects `void`: write
  `onSubmit={(event) => void submit(event)}` and handle errors inside `submit`.

## Tests

- Tests come with the code in the same commit, not after.
- A bug fix starts with a test that fails without the fix.
- Tests run against real Postgres (Р-041). No mocking the database or the ORM.
- New and changed lines must be covered (target 90% diff coverage).
- Test behaviour through the public function of the layer, not private helpers.
- Never skip, xfail or delete a test to get green.

## Dependencies

A new runtime or dev dependency needs a `docs/DECISIONS.md` entry: what it buys, what the
alternative was. Pin a lower bound in `pyproject.toml`; `uv.lock` is committed.

## Pull requests

- Branch off `main`; `main` is protected and changes only through a PR with green CI.
- One concern per PR. A refactor and a behaviour change are separate PRs.
- Aim for under ~400 changed lines excluding tests, migrations and lock files. Bigger work
  ships as a stack of PRs, each green on its own.
- Fill in every section of the PR template. "Where to look" is the most important one:
  name the 2–3 places where a mistake is most likely and why.
- Commits are logical steps with messages that say what changed for the user or the code,
  not "fix" / "wip".

## Before you say "done"

1. `uv run ruff check . && uv run ruff format --check . && uv run ty check && uv run lint-imports && uv run pytest`
2. `web/` touched: `npm run check && npm run lint && npm test && npm run build`
3. Migration added: it upgrades and downgrades on a fresh Postgres.
4. Docs that describe what you changed are updated in the same PR (`ARCHITECTURE.md`,
   `DECISIONS.md`, specs).
