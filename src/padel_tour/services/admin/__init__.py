"""What an administrator can see and do that an ordinary member cannot.

Everything here is still the service layer: the rules are the same ones the bot and the web
obey, and an admin is somebody the permission checks do not stop. What is different is the
*scope* of the questions — across every group rather than inside one — and a handful of
operations nobody else has any business asking for.

Two of those operations delete things. Both answer, first, what would go with them: the
foreign keys cascade, so removing a group takes its roster and every tournament it ever
played, and a confirmation that does not say so is asking for a yes to a question nobody was
shown.

Deleting a **player** is deliberately not here. Players are deactivated, never removed —
somebody who leaves still has to appear in the tournaments they played, or the history stops
adding up (``db/models``).
"""

from padel_tour.services.admin.accounts import (
    AccountView,
    Held,
    Identified,
    attach_player,
    detach_player,
    list_accounts,
    rename_account,
)
from padel_tour.services.admin.cleanup import (
    Doomed,
    delete_group,
    delete_tournament,
    group_impact,
    set_owner,
)
from padel_tour.services.admin.merge import Merge, merge_accounts, merge_preview
from padel_tour.services.admin.overview import PROVIDERS, Totals, all_tournaments, totals

__all__ = [
    "PROVIDERS",
    "AccountView",
    "Doomed",
    "Held",
    "Identified",
    "Merge",
    "Totals",
    "all_tournaments",
    "attach_player",
    "delete_group",
    "delete_tournament",
    "detach_player",
    "group_impact",
    "list_accounts",
    "merge_accounts",
    "merge_preview",
    "rename_account",
    "set_owner",
    "totals",
]
