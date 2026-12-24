"""Stand-ins for the Telegram side, shared by the tests that drive real handlers.

Only what the handlers actually call is implemented, which is the point of a fake: a handler
that starts calling something new fails here first.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING, cast

from aiogram.exceptions import TelegramBadRequest
from aiogram.methods import SendPhoto, SetMyCommands
from aiogram.types import Chat, Message

if TYPE_CHECKING:
    from aiogram import Bot
    from aiogram.types import BotCommand, CallbackQuery, InlineKeyboardMarkup

CHAT_ID = -100500
CHAT_TITLE = "Вторничный падел"
ORGANISER = 4242


@dataclass(frozen=True)
class Posted:
    chat_id: int
    text: str
    markup: InlineKeyboardMarkup | None
    message_id: int | None = None


@dataclass(frozen=True)
class Sent:
    message_id: int


@dataclass
class FakeBot:
    """Records what the bot would have said, and hands back plausible message ids."""

    sent: list[Posted] = field(default_factory=list)
    edited: list[Posted] = field(default_factory=list)
    photos: list[str] = field(default_factory=list)
    remarked: list[Posted] = field(default_factory=list)
    deleted: list[int] = field(default_factory=list)
    refuse_photos: bool = False
    refuse_menus: bool = False
    menus: list[tuple[list[BotCommand], dict[str, object]]] = field(default_factory=list)
    next_message_id: int = 2000

    def _next(self) -> Sent:
        self.next_message_id += 1
        return Sent(self.next_message_id)

    async def send_message(
        self, chat_id: int, text: str, reply_markup: InlineKeyboardMarkup | None = None
    ) -> Sent:
        self.sent.append(Posted(chat_id, text, reply_markup))
        return self._next()

    async def edit_message_text(
        self,
        text: str,
        chat_id: int,
        message_id: int,
        reply_markup: InlineKeyboardMarkup | None = None,
    ) -> None:
        self.edited.append(Posted(chat_id, text, reply_markup, message_id))

    async def send_photo(self, chat_id: int, caption: str, **_: object) -> Sent:
        if self.refuse_photos:
            raise TelegramBadRequest(SendPhoto(chat_id=chat_id, photo="x"), "not enough rights")
        self.photos.append(caption)
        return self._next()

    async def edit_message_reply_markup(
        self, chat_id: int, message_id: int, reply_markup: InlineKeyboardMarkup | None = None
    ) -> None:
        self.remarked.append(Posted(chat_id, "", reply_markup, message_id))

    async def delete_message(self, chat_id: int, message_id: int) -> None:
        assert chat_id == CHAT_ID
        self.deleted.append(message_id)

    async def set_my_commands(self, commands: list[BotCommand], **where: object) -> None:
        if self.refuse_menus:
            raise TelegramBadRequest(SetMyCommands(commands=commands), "chat not found")
        self.menus.append((commands, where))

    def as_bot(self) -> Bot:
        return cast("Bot", self)


@dataclass(frozen=True)
class FakeUser:
    id: int
    full_name: str = "Организатор"


@dataclass(frozen=True)
class FakeChat:
    id: int = CHAT_ID
    title: str = CHAT_TITLE
    type: str = "group"


@dataclass
class FakeCommand:
    """A typed command, and the replies it gets."""

    text: str
    chat: FakeChat = field(default_factory=FakeChat)
    from_user: FakeUser | None = field(default_factory=lambda: FakeUser(ORGANISER))
    replies: list[str] = field(default_factory=list)

    async def reply(self, text: str, **_: object) -> None:
        self.replies.append(text)

    def as_message(self) -> Message:
        return cast("Message", self)


@dataclass(frozen=True)
class Answer:
    text: str | None
    alert: bool


@dataclass
class FakeQuery:
    """A button press. The message is a real aiogram one: the handler checks its type."""

    data: str
    message: Message
    from_user: FakeUser
    answers: list[Answer] = field(default_factory=list)

    async def answer(self, text: str | None = None, *, show_alert: bool = False) -> None:
        self.answers.append(Answer(text, show_alert))

    def as_query(self) -> CallbackQuery:
        return cast("CallbackQuery", self)


def screen_message(message_id: int = 1001) -> Message:
    return Message(
        message_id=message_id,
        date=datetime.now(UTC),
        chat=Chat(id=CHAT_ID, type="group", title=CHAT_TITLE),
    )


def query(data: str, *, user_id: int = ORGANISER) -> FakeQuery:
    return FakeQuery(data=data, message=screen_message(), from_user=FakeUser(user_id))
