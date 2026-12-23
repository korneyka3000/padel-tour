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
    language,
    plain,
    release,
    setting,
    show,
    toggle,
)
from padel_tour.bot.callbacks import access as switch_access
from padel_tour.bot.screens.base import PLAYERS_PER_COURT, Rendered, esc, nav
from padel_tour.bot.wording import (
    LANGUAGE_NAMES,
    Lang,
    current,
    format_label,
    noun,
    pattern_label,
    tr,
)
from padel_tour.engine import COMMON_POINT_TARGETS, Format, PairingPattern

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence

    from padel_tour.services import PlayerView
    from padel_tour.services.groups import RosterAccess

#: Names listed on the home screen before it collapses into "…and N more".
HOME_NAME_LIMIT = 12


def home(group_name: str, roster: Sequence[PlayerView]) -> Rendered:
    """What the chat sees when nothing is running."""
    lines = [f"<b>{esc(group_name)}</b>", ""]
    if roster:
        lines.append(tr("home.count", count=len(roster), players=noun("player", len(roster))))
        lines.append("")
        # One per line. Comma-joined, eight names are a paragraph nobody reads and nobody
        # can point at; stacked, the roster is something you can check at a glance.
        lines.extend(f"· {esc(player.name)}" for player in roster[:HOME_NAME_LIMIT])
        if len(roster) > HOME_NAME_LIMIT:
            rest = len(roster) - HOME_NAME_LIMIT
            lines.append(tr("home.more", rest=rest))
    else:
        lines.append(tr("home.empty"))

    builder = InlineKeyboardBuilder()
    if len(roster) >= PLAYERS_PER_COURT:
        builder.row(InlineKeyboardButton(text=tr("home.new"), callback_data=show(Screen.ROSTER)))
    builder.row(
        *nav((tr("nav.squad"), show(Screen.SQUAD)), (tr("nav.history"), show(Screen.HISTORY)))
    )
    # The way to the other language, named in that language: whoever cannot read this one
    # can still find theirs. /language does the same, but a command has to be known first.
    other = Lang.EN if current() is Lang.RU else Lang.RU
    builder.row(InlineKeyboardButton(text=LANGUAGE_NAMES[other], callback_data=language(other)))
    return "\n".join(lines), builder.as_markup()


def squad_screen(
    roster: Sequence[PlayerView],
    mine: uuid.UUID | None = None,
    access: RosterAccess | None = None,
) -> Rendered:
    """The group's roster, and the three things done to it.

    Removing hides rather than deletes — the row carries every match that person played —
    and ``/add`` with the same name brings them back, which is why one tap is enough and
    there is no confirmation standing in the way.

    Saying which of these names is you is the other tap, and it is the one that makes a
    personal history exist at all: matches are recorded against a player, so until an
    account holds one, "my statistics" has nothing to point at.

    ``access`` adds who may edit this list, and the switch for whoever may flip it.
    """
    lines = [tr("squad.title"), ""]
    if not roster:
        lines.append(tr("squad.empty"))
    elif mine is None:
        lines.append(tr("squad.claim_hint"))
    lines.append("")
    lines.append(tr("squad.add_hint"))
    lines.append(tr("squad.rename_hint"))
    if access is not None:
        lines.append("")
        lines.append(tr("squad.open") if access.is_open else tr("squad.closed"))

    builder = InlineKeyboardBuilder()
    for player in roster:
        row = [InlineKeyboardButton(text=f"✕ {player.name}", callback_data=drop(player.id))]
        if player.id == mine:
            row.append(
                InlineKeyboardButton(text=tr("squad.me_marked"), callback_data=release(player.id))
            )
        elif mine is None:
            row.append(InlineKeyboardButton(text=tr("squad.me"), callback_data=claim(player.id)))
        builder.row(*row)
    if access is not None and access.may_change:
        label = tr("squad.do_close") if access.is_open else tr("squad.do_open")
        switch = switch_access(is_open=not access.is_open)
        builder.row(InlineKeyboardButton(text=label, callback_data=switch))
    builder.row(*nav((tr("nav.home"), show(Screen.HOME))))
    return "\n".join(lines), builder.as_markup()


def roster_screen(
    roster: Sequence[PlayerView],
    selected: set[uuid.UUID],
    allowed_counts: Sequence[int],
) -> Rendered:
    """Pick who is playing. 'Next' only appears once the count is one we can schedule."""
    chosen = len(selected)
    options = ", ".join(str(value) for value in allowed_counts)

    lines = [tr("roster.title"), ""]
    lines.append(tr("roster.untick"))
    lines.append("")
    lines.append(tr("roster.chosen", chosen=chosen, total=len(roster)))
    if chosen in allowed_counts:
        lines.append(tr("roster.ready"))
    else:
        lines.append(tr("roster.need", options=options))

    builder = InlineKeyboardBuilder()
    for player in roster:
        mark = "✅" if player.id in selected else "▫️"
        builder.row(
            InlineKeyboardButton(text=f"{mark} {player.name}", callback_data=toggle(player.id))
        )

    tail = []
    if chosen in allowed_counts:
        tail.append((tr("nav.next"), show(Screen.SETUP)))
    tail.append((tr("nav.cancel"), show(Screen.HOME)))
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
        tr("setup.title"),
        "",
        tr("setup.size", players=player_count, courts=player_count // PLAYERS_PER_COURT),
    ]
    if fmt is Format.AMERICANO:
        count = player_count - 1
        lines.append(tr("setup.americano", count=count, rounds=noun("round", count)))
    else:
        lines.append(tr("setup.mexicano"))

    builder = InlineKeyboardBuilder()
    builder.row(
        *[
            InlineKeyboardButton(
                text=("• " if value is fmt else "") + format_label(value),
                callback_data=setting("fmt", value.value),
            )
            for value in Format
        ]
    )
    builder.row(
        *[
            InlineKeyboardButton(
                text=("• " if value == points_per_match else "") + tr("setup.to", points=value),
                callback_data=setting("pts", str(value)),
            )
            for value in COMMON_POINT_TARGETS
        ]
    )
    if fmt is Format.MEXICANO:
        for value in PairingPattern:
            builder.row(
                InlineKeyboardButton(
                    text=("• " if value is pattern else "") + pattern_label(value),
                    callback_data=setting("pat", value.value),
                )
            )
        builder.row(
            InlineKeyboardButton(text=tr("setup.fewer"), callback_data=setting("rnd", "-1")),
            InlineKeyboardButton(
                text=tr("setup.rounds", rounds=rounds), callback_data=setting("rnd", "0")
            ),
            InlineKeyboardButton(text=tr("setup.more"), callback_data=setting("rnd", "+1")),
        )

    builder.row(*nav((tr("setup.draw"), plain(Action.BEGIN)), ("←", show(Screen.ROSTER))))
    return "\n".join(lines), builder.as_markup()
