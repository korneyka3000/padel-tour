"""What the bot says, looked up by key in the language of the chat being answered.

Errors carry an English sentence and a machine code (see :mod:`padel_tour.faults`). The
English is for the log; :func:`say` turns the code into words for the people pressing the
buttons.

**The language is ambient, not an argument.** It is set once per update and read by every
screen, which is how aiogram's own i18n works. Passing it explicitly would thread one more
parameter through some thirty handlers and screens that otherwise have no reason to know
about language. :mod:`contextvars` keeps it per task, and aiogram runs each update in its
own task, so two chats answered at once never see each other's language.

Unknown error codes fall through to the English sentence rather than to something vague: it
says *what* happened, and a screenshot of it is a bug report somebody can act on.
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from enum import StrEnum
from typing import TYPE_CHECKING

from . import ru

if TYPE_CHECKING:
    from collections.abc import Generator

    from padel_tour.engine import Format, PairingPattern
    from padel_tour.faults import CodedError


class Lang(StrEnum):
    RU = "ru"


_current: ContextVar[Lang] = ContextVar("bot_language", default=Lang.RU)

#: Error phrases in the default language, for the test that keeps the bot and the web in step.
PHRASES = ru.ERRORS


def current() -> Lang:
    return _current.get()


@contextmanager
def speaking(lang: Lang) -> Generator[None]:
    """Answer in ``lang`` for the duration of the block."""
    token = _current.set(lang)
    try:
        yield
    finally:
        _current.reset(token)


def tr(key: str, /, **params: object) -> str:
    """The text for ``key`` in the current language, with ``params`` filled in."""
    text = ru.TEXTS[key]
    return text.format(**params) if params else text


def noun(key: str, count: int) -> str:
    """The form of a counted noun that agrees with ``count``: player, players."""
    return ru.NOUNS[key][ru.plural_form(count)]


def format_label(fmt: Format) -> str:
    return tr(f"format.{fmt.value}")


def pattern_label(pattern: PairingPattern) -> str:
    return tr(f"pattern.{pattern.value}")


def say(exc: CodedError) -> str:
    """This error in words — or in English if nobody has written them yet."""
    phrase = ru.ERRORS.get(exc.code)
    if phrase is None:
        return str(exc)
    try:
        return phrase.format(**exc.params)
    except KeyError, IndexError:  # pragma: no cover - a wording bug, not a runtime one
        return phrase


__all__ = [
    "PHRASES",
    "Lang",
    "current",
    "format_label",
    "noun",
    "pattern_label",
    "say",
    "speaking",
    "tr",
]
