"""What every handler needs: the router, the per-chat state, and the lookups they share.

Below this line nothing knows that Telegram exists — these helpers are where a chat id
becomes a group and a Telegram user becomes an account.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from aiogram import Router

from padel_tour.bot import screens
from padel_tour.bot.middleware import LanguageMiddleware
from padel_tour.bot.screen_store import show_screen
from padel_tour.bot.setup_state import Draft, DraftStore
from padel_tour.bot.wording import current
from padel_tour.db import PROVIDER_TELEGRAM
from padel_tour.services import (
    active_tournament,
    create_group,
    ensure_identity,
    get_tournament,
    group_for_link,
    link_group,
    list_players,
    list_tournaments,
)
from padel_tour.services.actors import ChatMember
from padel_tour.services.errors import (
    NoActiveTournamentError,
    NoTournamentsYetError,
    UnidentifiedCallerError,
)
from padel_tour.services.groups import free_group_name, get_group

if TYPE_CHECKING:
    import uuid

    from aiogram import Bot
    from aiogram.types import Chat, Message, User
    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.db import Account
    from padel_tour.services import TournamentView

router = Router(name="padel")
router.message.middleware(LanguageMiddleware())
router.callback_query.middleware(LanguageMiddleware())

drafts = DraftStore()

#: Where a pending score sits between "who won" and "how many", keyed by chat *and person*.
#: Both halves matter. The chat, because one account may play in several groups; the person,
#: because a tournament runs on more than one court and the phones nearest each of them
#: belong to different people. Keyed by chat alone, whoever pressed a court button second
#: would silently steal the first person's match, and the score would land where nobody was
#: watching.
pending_score: dict[tuple[int, uuid.UUID], tuple[int, str]] = {}

#: How many past tournaments the history screen shows.
HISTORY_LIMIT = 10

#: What a press produces: the screen to draw, which tournament owns it, and an optional note
#: to flash above the message.
type Outcome = tuple[screens.Rendered | None, "uuid.UUID | None", str]

NOTHING: Outcome = (None, None, "")


def title_of(chat: Chat, user: User | None) -> str:
    """What to call the group behind this chat: its title, or in a private chat, the person."""
    return chat.title or (user.full_name if user else "")


async def group_for(
    session: AsyncSession, chat_id: int, title: str, *, source: str | None = None
) -> uuid.UUID:
    """The group reachable from this chat, created the first time the bot is used here.

    Resolving a chat id to a group is the adapter's job. Below this line nothing knows
    that Telegram exists.

    A group made this way is left **without an owner**: whoever adds the bot is not
    necessarily the person who runs the evening. The service layer lets the whole chat type
    the first roster in, and from then on it is kept by whoever started the latest
    tournament. Groups created on the web get an owner straight away.

    ``source`` tags a group made here with the link that brought it; an existing group keeps
    whatever it had. A new group also keeps the language this update is being answered in,
    which for a chat without a group is the guess from the sender's app.
    """
    existing = await group_for_link(session, PROVIDER_TELEGRAM, str(chat_id))
    if existing is not None:
        return existing.id
    created = await create_group(
        session,
        await free_group_name(session, title.strip() or f"Chat {chat_id}"),
        source=source,
        language=current().value,
    )
    await link_group(session, created.id, PROVIDER_TELEGRAM, str(chat_id))
    return created.id


async def account_for(
    session: AsyncSession, user_id: int, *, display_name: str | None = None
) -> Account:
    """The account behind a Telegram user, minted on first sight.

    A bot already knows who is pressing, so an unfamiliar id is a first visit rather than
    an error — which is why the bot needs no sign-in flow of its own.

    It also knows their name, and used to throw it away: only the Mini App ever passed one,
    so an account made by pressing /start stayed nameless however often its owner came back,
    and an admin reading a list of them had nothing but Telegram ids to tell people apart.
    Optional rather than required, because the callers that have a user pass it and the ones
    that only have an id are not lying about the name — they simply do not know it.
    """
    return await ensure_identity(
        session, PROVIDER_TELEGRAM, str(user_id), display_name=display_name
    )


async def actor_of(session: AsyncSession, message: Message) -> Account:
    """Who sent this.

    A message with no sender is a channel post. There is nobody to attribute it to, and
    passing "nobody" downstream would read as *system*, which skips every permission check.
    """
    if message.from_user is None:
        raise UnidentifiedCallerError("no sender on this message — write under your own name")
    return await account_for(
        session, message.from_user.id, display_name=message.from_user.full_name
    )


async def member_of(session: AsyncSession, message: Message, group_id: uuid.UUID) -> ChatMember:
    """Who sent this, vouched for by the chat they sent it in."""
    return ChatMember(await actor_of(session, message), group_id)


async def group_name(session: AsyncSession, group_id: uuid.UUID) -> str:
    return (await get_group(session, group_id)).name


async def home(session: AsyncSession, group_id: uuid.UUID) -> screens.Rendered:
    roster = await list_players(session, group_id)
    return screens.home(await group_name(session, group_id), roster)


async def current_screen(session: AsyncSession, group_id: uuid.UUID) -> screens.Rendered:
    """Whatever this chat should be looking at right now."""
    view = await active_tournament(session, group_id)
    if view is not None:
        return screens.round_screen(view)
    return await home(session, group_id)


async def paint(
    bot: Bot,
    session: AsyncSession,
    chat_id: int,
    rendered: screens.Rendered,
    *,
    tournament_id: uuid.UUID | None = None,
    message_id: int | None = None,
) -> None:
    await show_screen(
        bot,
        session,
        chat_id,
        rendered,
        tournament_id=tournament_id,
        message_id=message_id,
    )


async def require_active(session: AsyncSession, group_id: uuid.UUID) -> TournamentView:
    view = await active_tournament(session, group_id)
    if view is None:
        raise NoActiveTournamentError("no tournament is running right now")
    return view


async def active_or_last(session: AsyncSession, group_id: uuid.UUID) -> TournamentView:
    """The running tournament, or the most recent one if nothing is live."""
    view = await active_tournament(session, group_id)
    if view is not None:
        return view
    recent = await list_tournaments(session, group_id, limit=1)
    if not recent:
        raise NoTournamentsYetError("no tournaments have been played yet")
    return await get_tournament(session, recent[0].id)


def setup_view(draft: Draft) -> screens.Rendered:
    return screens.setup_screen(
        draft.format,
        draft.points_per_match,
        draft.pairing_pattern,
        draft.rounds or draft.default_rounds,
        len(draft.selected),
    )


async def round_outcome(session: AsyncSession, group_id: uuid.UUID) -> Outcome:
    view = await require_active(session, group_id)
    return screens.round_screen(view), view.id, ""
