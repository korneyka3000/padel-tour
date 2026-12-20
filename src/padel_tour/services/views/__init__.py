"""What the service layer hands back to interfaces.

Views carry names, not just ids, and they carry the standings and the progression already
computed. If every interface called ``standings()`` and joined names itself, the bot and the
web would drift apart in small ways — a different tie-break here, a stale name there.

**One class per thing, all the way to the wire.** There used to be a second set of models in
``api/schemas`` mirroring these field for field, plus the mappers to get from one to the
other: ``Tournament.of`` alone was fifty lines whose only possible behaviour was to agree
with the class above it. They are the same objects now. Where a view holds something a client
must not see — an account id, the engine's own state — the field is marked
``Field(exclude=True)`` and simply does not serialise.

That is the whole mechanism, and it is enough. There is no ``to_bot_api()`` or output mixin
here because nothing needs one: each of these has exactly one shape on the wire, and
``exclude`` produces it whether the caller is FastAPI, ``model_dump_json`` or a test. A
second serialisation method would be a second opinion about the same question.
"""

from padel_tour.services.views.base import View
from padel_tour.services.views.people import GroupView, PlayerView, Together
from padel_tour.services.views.tournaments import (
    MatchView,
    PlayerProgress,
    ProgressPointView,
    RoundView,
    StandingView,
    TournamentSummary,
    TournamentView,
    Viewing,
)

__all__ = [
    "GroupView",
    "MatchView",
    "PlayerProgress",
    "PlayerView",
    "ProgressPointView",
    "RoundView",
    "StandingView",
    "Together",
    "TournamentSummary",
    "TournamentView",
    "View",
    "Viewing",
]
