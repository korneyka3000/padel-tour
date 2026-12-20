"""Before a tournament: the group's home, its roster, who plays today and the settings."""

from __future__ import annotations

from typing import TYPE_CHECKING

from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from padel_tour.bot.callbacks import (
    Action,
    Screen,
    claim,
    drop,
    plain,
    release,
    setting,
    show,
    toggle,
)
from padel_tour.bot.screens.base import PLAYERS_PER_COURT, Rendered, esc, nav
from padel_tour.bot.wording import FORMAT_LABEL, PATTERN_LABEL, plural
from padel_tour.engine import COMMON_POINT_TARGETS, Format, PairingPattern

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence

    from padel_tour.services import PlayerView

#: Names listed on the home screen before it collapses into "…and N more".
HOME_NAME_LIMIT = 12


def home(group_name: str, roster: Sequence[PlayerView]) -> Rendered:
    """What the chat sees when nothing is running."""
    lines = [f"<b>{esc(group_name)}</b>", ""]
    if roster:
        counted = plural(len(roster), "игрок", "игрока", "игроков")
        lines.append(f"<b>{len(roster)}</b> {counted}")
        lines.append("")
        # One per line. Comma-joined, eight names are a paragraph nobody reads and nobody
        # can point at; stacked, the roster is something you can check at a glance.
        lines.extend(f"· {esc(player.name)}" for player in roster[:HOME_NAME_LIMIT])
        if len(roster) > HOME_NAME_LIMIT:
            rest = len(roster) - HOME_NAME_LIMIT
            lines.append(f"<i>…и ещё {rest}</i>")
    else:
        lines.append("Пока никого. Добавьте игроков: <code>/add Аня, Боря, Вика</code>")

    builder = InlineKeyboardBuilder()
    if len(roster) >= PLAYERS_PER_COURT:
        builder.row(InlineKeyboardButton(text="🎾 Новый турнир", callback_data=show(Screen.ROSTER)))
    builder.row(*nav(("👥 Состав", show(Screen.SQUAD)), ("📜 История", show(Screen.HISTORY))))
    return "\n".join(lines), builder.as_markup()


def squad_screen(roster: Sequence[PlayerView], mine: uuid.UUID | None = None) -> Rendered:
    """The group's roster, and the three things done to it.

    Removing hides rather than deletes — the row carries every match that person played —
    and ``/add`` with the same name brings them back, which is why one tap is enough and
    there is no confirmation standing in the way.

    Saying which of these names is you is the other tap, and it is the one that makes a
    personal history exist at all: matches are recorded against a player, so until an
    account holds one, "my statistics" has nothing to point at.
    """
    lines = ["<b>Состав группы</b>", ""]
    if not roster:
        lines.append("Пока никого.")
    elif mine is None:
        lines.append("Отметьте себя — тогда бот запомнит вашу статистику.")
    lines.append("")
    lines.append("Добавить: <code>/add Аня, Боря</code>")
    lines.append("Переименовать: <code>/rename Аня = Анна</code>")

    builder = InlineKeyboardBuilder()
    for player in roster:
        row = [InlineKeyboardButton(text=f"✕ {player.name}", callback_data=drop(player.id))]
        if player.id == mine:
            row.append(InlineKeyboardButton(text="это я ✓", callback_data=release(player.id)))
        elif mine is None:
            row.append(InlineKeyboardButton(text="это я", callback_data=claim(player.id)))
        builder.row(*row)
    builder.row(*nav(("🏠 В начало", show(Screen.HOME))))
    return "\n".join(lines), builder.as_markup()


def roster_screen(
    roster: Sequence[PlayerView],
    selected: set[uuid.UUID],
    allowed_counts: Sequence[int],
) -> Rendered:
    """Pick who is playing. 'Дальше' only appears once the count is one we can schedule."""
    chosen = len(selected)
    options = ", ".join(str(value) for value in allowed_counts)

    lines = ["<b>Кто играет?</b>", ""]
    lines.append("Все отмечены — снимите тех, кого сегодня нет.")
    lines.append("")
    lines.append(f"Выбрано: <b>{chosen}</b> из {len(roster)}")
    if chosen in allowed_counts:
        lines.append("Можно начинать.")
    else:
        lines.append(f"Нужно {options} — столько влезает в корты по четверо.")

    builder = InlineKeyboardBuilder()
    for player in roster:
        mark = "✅" if player.id in selected else "▫️"
        builder.row(
            InlineKeyboardButton(text=f"{mark} {player.name}", callback_data=toggle(player.id))
        )

    tail = []
    if chosen in allowed_counts:
        tail.append(("Дальше →", show(Screen.SETUP)))
    tail.append(("✖️ Отмена", show(Screen.HOME)))
    builder.row(*nav(*tail))
    return "\n".join(lines), builder.as_markup()


def setup_screen(
    fmt: Format,
    points_per_match: int,
    pattern: PairingPattern,
    rounds: int,
    player_count: int,
) -> Rendered:
    """Tournament options. Every value is one tap away from changing."""
    lines = [
        "<b>Настройки турнира</b>",
        "",
        f"Игроков: <b>{player_count}</b>, кортов: <b>{player_count // PLAYERS_PER_COURT}</b>",
    ]
    if fmt is Format.AMERICANO:
        lines.append(
            f"Американо: {player_count - 1} "
            + plural(player_count - 1, "раунд", "раунда", "раундов")
            + ", каждый с каждым в паре."
        )
    else:
        lines.append("Мексикано: пары по таблице после каждого раунда.")

    builder = InlineKeyboardBuilder()
    builder.row(
        *[
            InlineKeyboardButton(
                text=("• " if value is fmt else "") + FORMAT_LABEL[value],
                callback_data=setting("fmt", value.value),
            )
            for value in Format
        ]
    )
    builder.row(
        *[
            InlineKeyboardButton(
                text=("• " if value == points_per_match else "") + f"до {value}",
                callback_data=setting("pts", str(value)),
            )
            for value in COMMON_POINT_TARGETS
        ]
    )
    if fmt is Format.MEXICANO:
        for value in PairingPattern:
            builder.row(
                InlineKeyboardButton(
                    text=("• " if value is pattern else "") + PATTERN_LABEL[value],
                    callback_data=setting("pat", value.value),
                )
            )
        builder.row(
            InlineKeyboardButton(text="−1 раунд", callback_data=setting("rnd", "-1")),
            InlineKeyboardButton(text=f"{rounds} раундов", callback_data=setting("rnd", "0")),
            InlineKeyboardButton(text="+1 раунд", callback_data=setting("rnd", "+1")),
        )

    builder.row(*nav(("🎲 Жеребьёвка", plain(Action.BEGIN)), ("←", show(Screen.ROSTER))))
    return "\n".join(lines), builder.as_markup()
