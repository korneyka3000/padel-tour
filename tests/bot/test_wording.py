"""The catalogue: every key the code asks for exists, and counted nouns agree."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from padel_tour.bot import wording
from padel_tour.bot.menu import commands
from padel_tour.bot.wording import Lang, en, noun, ru, speaking, tr
from padel_tour.engine import Format, PairingPattern

BOT = Path(__file__).resolve().parents[2] / "src" / "padel_tour" / "bot"

#: ``tr("some.key"`` with a literal key. Built keys (``f"format.{…}"``) are checked below.
_LITERAL = re.compile(r"""\btr\(\s*["']([a-z_.]+)["']""")


def keys_in_code() -> set[str]:
    return {
        key
        for path in BOT.rglob("*.py")
        for key in _LITERAL.findall(path.read_text(encoding="utf-8"))
    }


def test_every_key_the_code_asks_for_is_written() -> None:
    missing = sorted(keys_in_code() - set(ru.TEXTS))

    assert missing == []


def test_every_command_and_label_is_written() -> None:
    assert all(command.description for command in commands())
    assert {wording.format_label(fmt) for fmt in Format}
    assert {wording.pattern_label(pattern) for pattern in PairingPattern}


@pytest.mark.parametrize(
    ("count", "expected"),
    [(1, "игрок"), (2, "игрока"), (5, "игроков"), (11, "игроков"), (21, "игрок"), (22, "игрока")],
)
def test_russian_nouns_agree_with_the_number(count: int, expected: str) -> None:
    assert noun("player", count) == expected


def test_params_are_filled_in() -> None:
    assert tr("roster.chosen", chosen=3, total=8) == "Выбрано: <b>3</b> из 8"


def test_the_language_is_scoped_to_the_block() -> None:
    with speaking(Lang.EN):
        assert wording.current() is Lang.EN
        assert tr("nav.back") == "← Back"
    assert wording.current() is Lang.RU


_FIELD = re.compile(r"{(\w+)}")


@pytest.mark.parametrize("table", ["TEXTS", "ERRORS", "NOUNS"])
def test_english_says_everything_russian_does(table: str) -> None:
    russian, english = getattr(ru, table), getattr(en, table)

    assert set(english) == set(russian)


def test_translations_fill_in_the_same_blanks() -> None:
    for table in ("TEXTS", "ERRORS"):
        russian, english = getattr(ru, table), getattr(en, table)
        for key, text in russian.items():
            assert set(_FIELD.findall(english[key])) == set(_FIELD.findall(text)), key


@pytest.mark.parametrize(("count", "expected"), [(1, "player"), (2, "players"), (11, "players")])
def test_english_nouns_agree_with_the_number(count: int, expected: str) -> None:
    with speaking(Lang.EN):
        assert noun("player", count) == expected
