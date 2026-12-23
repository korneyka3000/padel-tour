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

from . import en, ru

if TYPE_CHECKING:
    from collections.abc import Generator

    from padel_tour.engine import Format, PairingPattern
    from padel_tour.faults import CodedError


class Lang(StrEnum):
    RU = "ru"
    EN = "en"


_CATALOGUES = {Lang.RU: ru, Lang.EN: en}

#: Telegram app languages whose speakers are better served by Russian than by English.
#: A guess, and a cheap one: ``/language`` changes it for good.
RUSSIAN_READERS = frozenset({"ru", "uk", "be", "kk", "ky", "uz", "hy", "az", "ka", "tg", "tk"})

#: Each language named in itself, so whoever cannot read the current one can find theirs.
LANGUAGE_NAMES = {Lang.RU: "🇷🇺 Русский", Lang.EN: "🇬🇧 English"}


_current: ContextVar[Lang] = ContextVar("bot_language", default=Lang.RU)

#: Error phrases in the default language, for the test that keeps the bot and the web in step.
PHRASES = ru.ERRORS


def current() -> Lang:
    return _current.get()


def lang_for(language_code: str | None) -> Lang:
    """A first guess from the Telegram app's language: Russian for the post-Soviet region,
    English for everyone else. ``None`` (Telegram did not say) stays with Russian, the
    language of the bot's first audience."""
    if language_code is None:
        return Lang.RU
    primary = language_code.split("-")[0].lower()
    return Lang.RU if primary in RUSSIAN_READERS else Lang.EN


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
    text = _CATALOGUES[current()].TEXTS[key]
    return text.format(**params) if params else text


def noun(key: str, count: int) -> str:
    """The form of a counted noun that agrees with ``count``: player, players."""
    catalogue = _CATALOGUES[current()]
    return catalogue.NOUNS[key][catalogue.plural_form(count)]


def format_label(fmt: Format) -> str:
    return tr(f"format.{fmt.value}")


def pattern_label(pattern: PairingPattern) -> str:
    return tr(f"pattern.{pattern.value}")


def say(exc: CodedError) -> str:
    """This error in words — or in English if nobody has written them yet."""
    phrase = _CATALOGUES[current()].ERRORS.get(exc.code)
    if phrase is None:
        return str(exc)
    try:
        return phrase.format(**exc.params)
    except KeyError, IndexError:  # pragma: no cover - a wording bug, not a runtime one
        return phrase


__all__ = [
    "LANGUAGE_NAMES",
    "PHRASES",
    "Lang",
    "current",
    "format_label",
    "lang_for",
    "noun",
    "pattern_label",
    "say",
    "speaking",
    "tr",
]
