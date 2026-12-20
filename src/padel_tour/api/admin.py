"""The administrator's endpoints.

Every route here takes :data:`~padel_tour.api.deps.RequiredAdmin`, and that is the whole of
the access control — there is no route in this module that reads the actor for any other
reason, so forgetting the dependency is the only way to open a hole. A test walks the OpenAPI
document and refuses any ``/api/admin`` path that answers an ordinary account.

**Reading is general, writing is not.** ``/tables`` will show any table in the schema,
because an admin panel that only contains what somebody anticipated is the panel that will
not contain whatever broke. Writing goes through the service layer one operation at a time,
because a general editor over these tables could store a match score the engine considers
impossible — after which every standings calculation reads a state that cannot happen, and
nobody finds out for a week.
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from padel_tour.services import growth, list_feedback, list_groups
from padel_tour.services.admin import (
    AccountView,
    Doomed,
    Merge,
    Totals,
    all_tournaments,
    attach_player,
    delete_group,
    delete_tournament,
    detach_player,
    group_impact,
    list_accounts,
    merge_accounts,
    merge_preview,
    rename_account,
    set_owner,
    totals,
)
from padel_tour.services.admin.tables import Page, TableName, list_tables, read_table_page
from padel_tour.services.feedback import FeedbackView
from padel_tour.services.growth import Growth

from .deps import API_PREFIX, RequiredAdmin, Session
from .schemas import Group, TournamentCard

router = APIRouter(prefix=f"{API_PREFIX}/admin", tags=["admin"])

#: Page sizes. Larger than the public ones — this is a list somebody scans, not a feed.
DEFAULT_PAGE = 50
MAX_PAGE = 200


class OwnerChange(BaseModel):
    account_id: uuid.UUID | None = Field(
        default=None, description="None hands the group to nobody, which opens it to members"
    )


class Attachment(BaseModel):
    account_id: uuid.UUID


class Renaming(BaseModel):
    display_name: str | None = Field(default=None, max_length=80)


class MergeInto(BaseModel):
    into: uuid.UUID = Field(description="The account that survives and keeps everything")


# ------------------------------------------------------------------------------- overview


@router.get("/totals")
async def read_totals(session: Session, _: RequiredAdmin) -> Totals:
    """How big this thing is. The only screen that asks."""
    return await totals(session)


@router.get("/growth")
async def read_growth(session: Session, _: RequiredAdmin) -> Growth:
    """Whether people find this, try it, and come back — and through which link."""
    return await growth(session)


@router.get("/feedback")
async def read_feedback(
    session: Session,
    _: RequiredAdmin,
    limit: Annotated[int, Query(ge=1, le=MAX_PAGE)] = DEFAULT_PAGE,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[FeedbackView]:
    """What people wrote to us, newest first."""
    return await list_feedback(session, limit=limit, offset=offset)


# --------------------------------------------------------------------------------- people


@router.get("/accounts")
async def read_accounts(
    session: Session,
    _: RequiredAdmin,
    limit: Annotated[int, Query(ge=1, le=MAX_PAGE)] = DEFAULT_PAGE,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[AccountView]:
    """Everyone with an account, how they sign in, and when they were last here."""
    return await list_accounts(session, limit=limit, offset=offset)


@router.post("/players/{player_id}/attach", status_code=204)
async def attach(
    player_id: uuid.UUID, body: Attachment, session: Session, _: RequiredAdmin
) -> None:
    """Bind a roster name to somebody's account, without being that person."""
    await attach_player(session, player_id, body.account_id)


@router.post("/players/{player_id}/detach", status_code=204)
async def detach(player_id: uuid.UUID, session: Session, _: RequiredAdmin) -> None:
    """Let go of a player on behalf of whoever holds them. Asking twice is not an error."""
    await detach_player(session, player_id)


@router.patch("/accounts/{account_id}", status_code=204)
async def rename(account_id: uuid.UUID, body: Renaming, session: Session, _: RequiredAdmin) -> None:
    """Say what an account is called. Blank clears it — a wrong name is worse than none."""
    await rename_account(session, account_id, body.display_name)


@router.get("/accounts/{account_id}/merge-preview")
async def read_merge(
    account_id: uuid.UUID,
    into: uuid.UUID,
    session: Session,
    _: RequiredAdmin,
) -> Merge:
    """What joining this account to another would move, and what stops it."""
    return await merge_preview(session, account_id, into)


@router.post("/accounts/{account_id}/merge")
async def do_merge(
    account_id: uuid.UUID, body: MergeInto, session: Session, _: RequiredAdmin
) -> Merge:
    """Join this account to another. This one is deleted; the other keeps everything.

    The two doors mint different accounts — a magic link resolves by address, a bot link by
    account — so one person arrives twice and their history splits down the middle. This is
    how it gets put back together.
    """
    return await merge_accounts(session, account_id, body.into)


# --------------------------------------------------------------------------------- groups


@router.get("/groups")
async def read_groups(session: Session, _: RequiredAdmin) -> list[Group]:
    """Every group there is, not only the ones you belong to."""
    return await list_groups(session)


@router.get("/groups/{group_id}/impact")
async def read_impact(group_id: uuid.UUID, session: Session, _: RequiredAdmin) -> Doomed:
    """What deleting this group would destroy. Asked before the delete, never after."""
    return await group_impact(session, group_id)


@router.delete("/groups/{group_id}")
async def remove_group(group_id: uuid.UUID, session: Session, _: RequiredAdmin) -> Doomed:
    """Delete a group with its roster and every tournament it played.

    Answers what it took rather than 204, so the screen can say it out loud afterwards.
    """
    return await delete_group(session, group_id)


@router.put("/groups/{group_id}/owner", status_code=204)
async def change_owner(
    group_id: uuid.UUID, body: OwnerChange, session: Session, _: RequiredAdmin
) -> None:
    """Hand a group to somebody, or to nobody — which is how one stuck behind a departed
    owner gets unstuck."""
    await set_owner(session, group_id, body.account_id)


# ---------------------------------------------------------------------------- tournaments


@router.get("/tournaments")
async def read_tournaments(
    session: Session,
    _: RequiredAdmin,
    limit: Annotated[int, Query(ge=1, le=MAX_PAGE)] = DEFAULT_PAGE,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[TournamentCard]:
    """Every tournament across every group, newest first."""
    return await all_tournaments(session, limit=limit, offset=offset)


@router.delete("/tournaments/{tournament_id}", status_code=204)
async def remove_tournament(tournament_id: uuid.UUID, session: Session, _: RequiredAdmin) -> None:
    """Delete one tournament with its rounds and results. The group is left alone."""
    await delete_tournament(session, tournament_id)


# --------------------------------------------------------------------------------- tables


@router.get("/tables")
async def read_tables(session: Session, _: RequiredAdmin) -> list[TableName]:
    """Every table in the schema, with how many rows it holds."""
    return await list_tables(session)


@router.get("/tables/{name}")
async def read_table(
    name: str,
    session: Session,
    _: RequiredAdmin,
    limit: Annotated[int, Query(ge=1, le=MAX_PAGE)] = DEFAULT_PAGE,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page:
    """One page of one table, exactly as it is stored.

    Read-only, and general on purpose: this is the part of the panel that still contains
    whatever broke, including a column no model here has heard of.
    """
    return await read_table_page(session, name, limit=limit, offset=offset)


__all__ = ["router"]
