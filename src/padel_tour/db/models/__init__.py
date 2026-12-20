"""ORM models.

The constraints here are load-bearing. Anything the database can refuse outright — a
duplicate player name, half a score, two players in the same draw position — is refused
here rather than trusted to careful calling code.

Types stay portable: tests run on SQLite locally and Postgres in CI, so nothing
Postgres-specific appears unless it earns its keep.
"""

from padel_tour.db.models.accounts import Account, Identity, LoginSession, MagicLink
from padel_tour.db.models.base import (
    EXTERNAL_ID_LENGTH,
    FEEDBACK_LENGTH,
    LANGUAGE_LENGTH,
    NAME_LENGTH,
    PROVIDER_EMAIL,
    PROVIDER_TELEGRAM,
    SOURCE_LENGTH,
    Base,
    TournamentStatus,
    UtcDateTime,
    new_id,
    utc_now,
)
from padel_tour.db.models.feedback import Feedback
from padel_tour.db.models.groups import (
    Group,
    GroupLink,
    Match,
    Player,
    Round,
    Tournament,
    TournamentPlayer,
)
from padel_tour.db.models.invites import Invite

__all__ = [
    "EXTERNAL_ID_LENGTH",
    "FEEDBACK_LENGTH",
    "LANGUAGE_LENGTH",
    "NAME_LENGTH",
    "PROVIDER_EMAIL",
    "PROVIDER_TELEGRAM",
    "SOURCE_LENGTH",
    "Account",
    "Base",
    "Feedback",
    "Group",
    "GroupLink",
    "Identity",
    "Invite",
    "LoginSession",
    "MagicLink",
    "Match",
    "Player",
    "Round",
    "Tournament",
    "TournamentPlayer",
    "TournamentStatus",
    "UtcDateTime",
    "new_id",
    "utc_now",
]
