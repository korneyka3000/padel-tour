"""Screens: pure functions from state to text and buttons.

Nothing here touches the database or the network, which is what makes the whole interface
testable without Telegram. A handler's job is to change state and then ask for a screen.

Text is HTML-formatted (aiogram's default parse mode here), so anything coming from a user —
a player's name — goes through :func:`esc`.
"""

from padel_tour.bot.screens.base import MEDALS, PLAYERS_PER_COURT, PODIUM, Rendered, esc
from padel_tour.bot.screens.info import help_screen, history_screen
from padel_tour.bot.screens.lobby import (
    HOME_NAME_LIMIT,
    home,
    roster_screen,
    setup_screen,
    squad_screen,
)
from padel_tour.bot.screens.play import draw_screen, points_screen, round_screen, winner_screen
from padel_tour.bot.screens.standings import (
    chart_caption,
    confirm_finish,
    finish_screen,
    podium_caption,
    table_screen,
)

__all__ = [
    "HOME_NAME_LIMIT",
    "MEDALS",
    "PLAYERS_PER_COURT",
    "PODIUM",
    "Rendered",
    "chart_caption",
    "confirm_finish",
    "draw_screen",
    "esc",
    "finish_screen",
    "help_screen",
    "history_screen",
    "home",
    "podium_caption",
    "points_screen",
    "roster_screen",
    "round_screen",
    "setup_screen",
    "squad_screen",
    "table_screen",
    "winner_screen",
]
