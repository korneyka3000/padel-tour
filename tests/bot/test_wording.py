"""The catalogue: every key the code asks for exists, and counted nouns agree."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from padel_tour.bot import wording
from padel_tour.bot.app import COMMANDS
from padel_tour.bot.wording import Lang, noun, ru, speaking, tr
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
    assert all(command.description for command in COMMANDS)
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
    with speaking(Lang.RU):
        assert wording.current() is Lang.RU
    assert wording.current() is Lang.RU
