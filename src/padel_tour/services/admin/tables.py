"""The raw table browser: every table, and one page of any of them, exactly as stored.

General on purpose: this is the part of the admin panel that still works when whatever broke
is a column no model here has heard of yet.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel, Field

from padel_tour import repositories
from padel_tour.services.errors import TableNotFoundError

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sqlalchemy import Column
    from sqlalchemy.ext.asyncio import AsyncSession

#: Columns the table browser never returns, matched by name across every table.
#:
#: These are hashes, not tokens, so showing one grants nothing. They are withheld anyway:
#: there is no question an administrator answers by reading one, and a screen that displays
#: secret-shaped values teaches the habit of pasting them somewhere.
REDACTED = frozenset({"token_hash"})


class TableName(BaseModel):
    name: str
    rows: int


class Page(BaseModel):
    """One page of one table, as columns and rows rather than objects.

    Deliberately untyped: the point of this screen is to show whatever is there, including a
    column added last week that no model on this side knows about yet.
    """

    name: str
    columns: list[str]
    rows: list[dict[str, str | None]]
    total: int
    redacted: list[str] = Field(
        default_factory=list,
        description="Columns withheld from every row, so their absence is not a mystery",
    )


async def list_tables(session: AsyncSession) -> list[TableName]:
    """Every table in the schema, with how many rows it holds."""
    return [
        TableName(name=name, rows=rows) for name, rows in await repositories.table_sizes(session)
    ]


async def read_table_page(session: AsyncSession, name: str, *, limit: int, offset: int) -> Page:
    """One page of one table, with withheld columns named rather than shown."""
    table = repositories.table_named(name)
    if table is None:
        raise TableNotFoundError(f"no table called {name}", name=name)

    shown = [column for column in table.columns if column.name not in REDACTED]
    rows = await repositories.read_page(session, table, shown, limit=limit, offset=offset)

    return Page(
        name=name,
        columns=[column.name for column in shown],
        rows=[_as_text(shown, row) for row in rows],
        total=await repositories.count_rows(session, table),
        redacted=sorted(column.name for column in table.columns if column.name in REDACTED),
    )


def _as_text(columns: Sequence[Column[object]], row: Sequence[object]) -> dict[str, str | None]:
    """One row, every value stringified.

    A browser over twelve tables meets UUIDs, enums, timestamps and JSON, and typing that
    honestly on the wire would mean describing every table twice. The screen only ever
    displays these, so text is the true shape of what it needs.
    """
    return {
        column.name: None if value is None else str(value)
        for column, value in zip(columns, row, strict=True)
    }
