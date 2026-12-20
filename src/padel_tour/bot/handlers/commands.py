"""Slash commands: what somebody can type, as opposed to press."""

from __future__ import annotations

from typing import TYPE_CHECKING

from aiogram.filters import Command, CommandStart

from padel_tour.bot import screens
from padel_tour.bot.wording import say
from padel_tour.services import (
    ServiceError,
    active_tournament,
    add_player,
    issue_sign_in_link,
    list_players,
    redeem_invite,
)
from padel_tour.services.errors import DuplicatePlayerNameError
from padel_tour.services.feedback import CHANNEL_BOT, leave_feedback
from padel_tour.services.groups import rename_player
from padel_tour.services.notify import notifier_from_env
from padel_tour.services.telegram_screens import remember_screen
from padel_tour.settings import base_url

from .shared import actor_of, current_screen, group_for, home, paint, router

if TYPE_CHECKING:
    from aiogram import Bot
    from aiogram.types import Message
    from sqlalchemy.ext.asyncio import AsyncSession

#: ``/start`` payloads that carry a channel tag rather than an invitation token. Tokens are
#: random URL-safe strings, so in principle one could begin with this — at 4 fixed characters
#: of a 43-character token, about one in 17 million, and the cost would be one invitation
#: that has to be sent again.
SOURCE_PREFIX = "src_"


@router.message(CommandStart())
async def on_start(message: Message, session: AsyncSession, bot: Bot) -> None:
    """Bind this chat to a group and show where things stand.

    ``/start <token>`` is how an invitation is accepted in Telegram: the owner shares a
    ``t.me/bot?start=<token>`` link and Telegram hands the token back here. It is the same
    token the web accepts, because it invites someone to a *player*, not to a surface.

    ``/start src_<tag>`` is the other kind of payload: a link that says where somebody found
    the bot — ``t.me/bot?startgroup=src_podium`` under a podium card, say. The tag goes on
    the group this creates, which is what lets the admin panel tell channels apart.
    """
    payload = (message.text or "").partition(" ")[2].strip()
    source = payload.removeprefix(SOURCE_PREFIX) if payload.startswith(SOURCE_PREFIX) else None
    if payload and source is None:
        await _accept_invite(session, message, payload)
        return

    title = message.chat.title or (message.from_user.full_name if message.from_user else "")
    group_id = await group_for(session, message.chat.id, title, source=source)
    await paint(bot, session, message.chat.id, await current_screen(session, group_id))


async def _accept_invite(session: AsyncSession, message: Message, token: str) -> None:
    """Claim the player an invitation names."""
    try:
        player = await redeem_invite(session, token, await actor_of(session, message))
    except ServiceError as exc:
        await message.reply(say(exc))
        return
    await message.reply(f"Готово — теперь вы играете как <b>{player.name}</b>")


@router.message(Command("help"))
async def on_help(message: Message) -> None:
    """What this is and what to press.

    Answers in place rather than repainting the chat's pinned screen: somebody asking what
    the bot does has not necessarily got a group yet, and replacing the tournament they are
    in the middle of would be a strange answer to a question about buttons.
    """
    text, keyboard = screens.help_screen(base_url())
    await message.reply(text, reply_markup=keyboard)


@router.message(Command("add"))
async def on_add(message: Message, session: AsyncSession, bot: Bot) -> None:
    """``/add Аня, Боря`` — put people on the roster."""
    _, _, rest = (message.text or "").partition(" ")
    names = [name.strip() for name in rest.split(",") if name.strip()]
    if not names:
        await message.reply("Кого добавить? Например: <code>/add Аня, Боря</code>")
        return

    actor = await actor_of(session, message)
    group_id = await group_for(session, message.chat.id, message.chat.title or "")
    added, already = [], []
    for name in names:
        try:
            player = await add_player(session, group_id, name, actor=actor)
        except DuplicatePlayerNameError:
            already.append(name)
        else:
            added.append(player.name)

    parts = []
    if added:
        parts.append("Добавлены: " + ", ".join(added))
    if already:
        parts.append("Уже были: " + ", ".join(already))
    await message.reply("\n".join(parts))
    await paint(bot, session, message.chat.id, await current_screen(session, group_id))


@router.message(Command("login"))
async def on_login(message: Message, session: AsyncSession) -> None:
    """A way into the web for somebody the bot already knows.

    **Private chats only, and that is not a nicety.** The link signs its holder in as the
    person who asked for it; posted in a group it would hand the whole chat one member's
    account. Telegram gives no way to make a message visible to one person in a group, so
    the answer there is to say where to ask instead.

    No mail server involved: the bot has already established who this is, which is the
    entire thing an emailed link exists to do.
    """
    if message.chat.type != "private":
        await message.reply("Напишите мне <code>/login</code> в личку — ссылка личная.")
        return

    actor = await actor_of(session, message)
    token = await issue_sign_in_link(session, actor)
    await message.reply(
        "Ссылка для входа на сайт — она одноразовая и живёт пятнадцать минут:\n"
        f"{base_url()}/auth/enter?token={token}"
    )


@router.message(Command("feedback"))
async def on_feedback(message: Message, session: AsyncSession) -> None:
    """``/feedback текст`` — tell the people behind the bot something.

    The only way back from people we will never meet, so it asks nothing of them: any chat,
    no sign-up, one line. The chat's title goes along as context, never as an identity.
    """
    text = (message.text or "").partition(" ")[2].strip()
    if not text:
        await message.reply(
            "Напишите, что добавить или что не так, одним сообщением:\n"
            "<code>/feedback хочу турнир на 10 человек</code>"
        )
        return

    origin = f"Telegram: {message.chat.title}" if message.chat.title else "Telegram: личка"
    try:
        await leave_feedback(
            session,
            text,
            channel=CHANNEL_BOT,
            account=await actor_of(session, message),
            notifier=notifier_from_env(),
            origin=origin,
        )
    except ServiceError as exc:
        await message.reply(say(exc))
        return
    await message.reply("Спасибо! Сообщение получено.")


@router.message(Command("rename"))
async def on_rename(message: Message, session: AsyncSession, bot: Bot) -> None:
    """``/rename Аня = Анна`` — fix a name without touching the history behind it."""
    _, _, rest = (message.text or "").partition(" ")
    before, sign, after = rest.partition("=")
    if not sign or not before.strip() or not after.strip():
        await message.reply("Как переименовать? Например: <code>/rename Аня = Анна</code>")
        return

    actor = await actor_of(session, message)
    group_id = await group_for(session, message.chat.id, message.chat.title or "")
    roster = await list_players(session, group_id)
    match = next((p for p in roster if p.name.casefold() == before.strip().casefold()), None)
    if match is None:
        await message.reply(f"В составе нет игрока «{before.strip()}»")
        return

    renamed = await rename_player(session, match.id, after.strip(), actor=actor)
    await message.reply(f"{match.name} → {renamed.name}")
    await paint(bot, session, message.chat.id, await current_screen(session, group_id))


@router.message(Command("tournament"))
async def on_tournament(message: Message, session: AsyncSession, bot: Bot) -> None:
    """Repost the live screen, for when it has scrolled out of sight."""
    group_id = await group_for(session, message.chat.id, message.chat.title or "")
    view = await active_tournament(session, group_id)
    text, markup = screens.round_screen(view) if view else await home(session, group_id)
    sent = await bot.send_message(chat_id=message.chat.id, text=text, reply_markup=markup)
    if view is not None:
        await remember_screen(session, view.id, message.chat.id, sent.message_id)
