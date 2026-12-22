"""A fake bot and a way to press its buttons, shared by the handler tests."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, cast

from conftest import NAMES
from padel_tour.bot import handlers
from padel_tour.bot.callbacks import Action, Callback, Screen, plain, show
from padel_tour.bot.wording import say
from padel_tour.db import PROVIDER_TELEGRAM
from padel_tour.faults import CodedError
from padel_tour.services import (
    ChatMember,
    active_tournament,
    add_player,
    create_group,
    link_group,
)

if TYPE_CHECKING:
    import uuid

    from aiogram import Bot
    from aiogram.types import InlineKeyboardMarkup
    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.services import RoundView


CHAT_ID = -100500
ORGANISER = 4242
BYSTANDER = 777


@dataclass(frozen=True)
class Posted:
    """A message the bot would have sent or rewritten."""

    chat_id: int
    text: str
    markup: InlineKeyboardMarkup | None
    message_id: int | None = None

    @property
    def buttons(self) -> list[str]:
        """Button labels — half of what a screen says lives here, not in the text."""
        if self.markup is None:
            return []
        return [button.text for row in self.markup.inline_keyboard for button in row]


@dataclass(frozen=True)
class FakeMessage:
    message_id: int


@dataclass
class FakeBot:
    """Records what the bot would have said, and hands back plausible message ids."""

    sent: list[Posted] = field(default_factory=list)
    edited: list[Posted] = field(default_factory=list)
    next_message_id: int = 1000

    async def send_message(
        self,
        chat_id: int,
        text: str,
        reply_markup: InlineKeyboardMarkup | None = None,
        **_: object,
    ) -> FakeMessage:
        self.sent.append(Posted(chat_id, text, reply_markup))
        self.next_message_id += 1
        return FakeMessage(self.next_message_id)

    async def edit_message_text(
        self,
        text: str,
        chat_id: int,
        message_id: int,
        reply_markup: InlineKeyboardMarkup | None = None,
        **_: object,
    ) -> None:
        self.edited.append(Posted(chat_id, text, reply_markup, message_id))


@dataclass
class Answer:
    text: str | None
    alert: bool


@dataclass
class FakeChat:
    id: int
    title: str


@dataclass
class FakeQueryMessage:
    chat: FakeChat
    message_id: int


@dataclass
class FakeUser:
    id: int
    full_name: str


@dataclass
class FakeQuery:
    """Just enough of a CallbackQuery for the handler to work with."""

    data: str
    message: FakeQueryMessage
    from_user: FakeUser
    answers: list[Answer] = field(default_factory=list)

    async def answer(self, text: str | None = None, *, show_alert: bool = False) -> None:
        self.answers.append(Answer(text, show_alert))


def make_query(data: str, *, message_id: int = 1001, user_id: int = ORGANISER) -> FakeQuery:
    return FakeQuery(
        data=data,
        message=FakeQueryMessage(FakeChat(CHAT_ID, "Вторничный падел"), message_id),
        from_user=FakeUser(user_id, "Организатор"),
    )


async def press(
    session: AsyncSession, bot: FakeBot, data: str, *, user_id: int = ORGANISER
) -> FakeQuery:
    """Push a button the way aiogram would, bypassing its Message type check."""
    query = make_query(data, user_id=user_id)
    parsed = Callback.parse(data)
    assert parsed is not None

    chat_id = CHAT_ID
    group_id = await handlers.group_for(session, chat_id, "Вторничный падел")
    actor = ChatMember(await handlers.account_for(session, user_id), group_id)
    try:
        rendered, tournament_id, note = await handlers.dispatch(
            session, parsed, chat_id, group_id, actor
        )
    except CodedError as exc:
        # Mirrors what on_callback does: the alert a person sees is Russian, not the
        # English the exception carries.
        await query.answer(say(exc), show_alert=True)
        return query

    await query.answer(note or None)
    if rendered is not None:
        await handlers.paint(
            # FakeBot is a stand-in: it implements the two calls the painter makes and
            # nothing else, which is the point of using one.
            cast("Bot", bot),
            session,
            chat_id,
            rendered,
            tournament_id=tournament_id,
            message_id=query.message.message_id,
        )
    return query


async def seeded_group(session: AsyncSession) -> uuid.UUID:
    group = await create_group(session, "Вторничный падел")
    await link_group(session, group.id, PROVIDER_TELEGRAM, str(CHAT_ID))
    for name in NAMES:
        await add_player(session, group.id, name)
    return group.id


async def start_from_buttons(
    session: AsyncSession, bot: FakeBot, *, user_id: int = ORGANISER
) -> uuid.UUID:
    """Walk the real path: roster → setup → draw.

    Nobody is ticked here, because everybody already is — the selection screen starts with
    the whole group in, which is what an ordinary evening looks like.
    """
    group_id = await seeded_group(session)
    await press(session, bot, show(Screen.ROSTER), user_id=user_id)
    await press(session, bot, show(Screen.SETUP), user_id=user_id)
    await press(session, bot, plain(Action.BEGIN), user_id=user_id)
    return group_id


async def round_of(session: AsyncSession, group_id: uuid.UUID, number: int) -> RoundView:
    view = await active_tournament(session, group_id)
    assert view is not None
    return view.rounds[number - 1]
