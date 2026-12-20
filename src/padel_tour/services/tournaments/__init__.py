"""The life of a tournament, from draw to final table.

Every function loads the stored tournament, rebuilds the engine state, asks the engine to do
the work, and writes back only what changed. The rules live in the engine and nowhere else;
what lives here is everything the engine cannot know — who these players are, which group
they belong to, and whether this is allowed right now.

None of these functions commit. The caller owns the transaction.
"""

from padel_tour.services.tournaments.lifecycle import (
    advance_round,
    extend_tournament,
    finish_tournament,
    reroll_tournament,
    start_tournament,
)
from padel_tour.services.tournaments.queries import (
    active_tournament,
    count_tournaments,
    get_tournament,
    list_tournaments,
    my_tournaments,
    player_history,
)
from padel_tour.services.tournaments.scoring import amend_score, record_score

__all__ = [
    "active_tournament",
    "advance_round",
    "amend_score",
    "count_tournaments",
    "extend_tournament",
    "finish_tournament",
    "get_tournament",
    "list_tournaments",
    "my_tournaments",
    "player_history",
    "record_score",
    "reroll_tournament",
    "start_tournament",
]
