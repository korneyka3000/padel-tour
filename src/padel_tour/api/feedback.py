"""The feedback form: the one endpoint here a stranger may write to.

Open to anyone on purpose — the people we most need to hear from are the ones who tried the
site once and did not sign up. ``services.growth`` caps how much strangers may write in an
hour, so the openness costs at most a bounded number of rows and messages.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, Field, field_validator

from padel_tour.db import FEEDBACK_LENGTH
from padel_tour.services import CHANNEL_WEB, Anonymous, leave_feedback
from padel_tour.services.notify import Notifier, notifier_from_env

from .deps import API_PREFIX, CurrentAccount, Session

router = APIRouter(prefix=API_PREFIX, tags=["feedback"])


def notifier_for(request: Request) -> Notifier:
    """The notifier this app should use. Tests put their own on ``app.state``."""
    configured: Notifier | None = getattr(request.app.state, "notifier", None)
    return configured or notifier_from_env()


class NewFeedback(BaseModel):
    #: Longer than the stored limit so that a long message is trimmed, not refused.
    body: str = Field(min_length=1, max_length=FEEDBACK_LENGTH * 2)
    contact: str | None = Field(default=None, max_length=320)
    #: The page it was written on.
    origin: str | None = Field(default=None, max_length=300)

    @field_validator("body")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        # min_length counts whitespace; a message of spaces is still an empty message.
        if not value.strip():
            raise ValueError("feedback must not be blank")
        return value


class Received(BaseModel):
    received: bool = True


@router.post("/feedback", status_code=status.HTTP_201_CREATED)
async def send_feedback(
    body: NewFeedback,
    session: Session,
    actor: CurrentAccount,
    notifier: Annotated[Notifier, Depends(notifier_for)],
) -> Received:
    """Tell us something. Signed in or not.

    Answers only that it arrived. Echoing the stored row would hand a stranger an id and a
    timestamp for nothing, and the form has no use for either.
    """
    await leave_feedback(
        session,
        body.body,
        channel=CHANNEL_WEB,
        account=None if isinstance(actor, Anonymous) else actor,
        notifier=notifier,
        contact=body.contact,
        origin=body.origin,
    )
    return Received()


__all__ = ["router"]
