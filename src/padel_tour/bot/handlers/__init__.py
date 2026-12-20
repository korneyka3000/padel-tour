"""Handlers: turn a press into a change of state, then redraw the screen.

Every callback ends the same way — work out the new state, ask :mod:`screens` for text and
buttons, and rewrite the one message this tournament owns.

Errors from the engine and the service layer are already written for a person, so they go
straight into the little alert Telegram shows above the message. Nothing is logged as a
crash that a user could cause by pressing a button twice.

The handlers live in one module per responsibility; importing this package registers all of
them on :data:`router`.
"""

from . import commands, language, presses
from .commands import (
    on_add,
    on_feedback,
    on_help,
    on_login,
    on_rename,
    on_start,
    on_tournament,
)
from .language import on_language
from .presses import dispatch, on_press
from .shared import account_for, drafts, group_for, paint, pending_score, router

__all__ = [
    "account_for",
    "commands",
    "dispatch",
    "drafts",
    "group_for",
    "language",
    "on_add",
    "on_feedback",
    "on_help",
    "on_language",
    "on_login",
    "on_press",
    "on_rename",
    "on_start",
    "on_tournament",
    "paint",
    "pending_score",
    "presses",
    "router",
]
