"""Can we reach the database, and does its schema match this code.

The reasons and the once-per-process latch are explained on the ``/api/health`` route, which
is the only caller.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from padel_tour import repositories
from padel_tour.db import Base

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

#: Set once the schema has been seen to match, and never unset.
_schema_verified = False


async def database_state(session: AsyncSession) -> str:
    """``"ok"``, ``"unreachable"``, or ``"schema behind code: <table.column>, ..."``."""
    try:
        await repositories.ping(session)
    except Exception:  # any failure here means the same thing to a caller
        return "unreachable"

    missing = await _schema_gap(session)
    if missing is None:
        return "unreachable"
    if missing:
        # Named, because "degraded" sends somebody to the logs and this sends them to the
        # migration that has not run.
        return f"schema behind code: {', '.join(missing)}"
    return "ok"


async def _schema_gap(session: AsyncSession) -> list[str] | None:
    """Columns the code maps and the database has not got. ``None`` if we could not look."""
    global _schema_verified  # noqa: PLW0603 - one flag, one writer, and it only ever latches
    if _schema_verified:
        return []

    try:
        present = await repositories.present_columns(session)
    except Exception:
        return None

    missing = sorted(
        f"{table.name}.{column.name}"
        for table in Base.metadata.sorted_tables
        for column in table.columns
        if (table.name, column.name) not in present
    )
    if not missing:
        _schema_verified = True
    return missing
