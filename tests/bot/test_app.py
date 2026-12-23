"""Running the bot: the commands that start it, and what polling wires together."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import pytest
from fakes import FakeBot as ChatBot
from typer.testing import CliRunner

from padel_tour.bot import app, menu
from padel_tour.bot.config import BotConfig
from padel_tour.bot.middleware import SessionMiddleware
from padel_tour.bot.wording import Lang, speaking

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncEngine


@pytest.mark.parametrize(
    "arguments",
    [
        ["poll"],
        ["set-webhook", "https://example.com"],
        ["webhook-info"],
        ["drop-webhook"],
        ["publish-commands"],
    ],
)
def test_without_a_token_every_command_stops_with_an_error(
    monkeypatch: pytest.MonkeyPatch, arguments: list[str]
) -> None:
    monkeypatch.delenv("BOT_TOKEN", raising=False)

    result = CliRunner().invoke(app.cli, arguments)

    assert result.exit_code == 1


@dataclass
class FakeSession:
    closed: bool = False

    async def close(self) -> None:
        self.closed = True


@dataclass
class FakeMe:
    username: str = "padel_test_bot"


@dataclass
class FakeBot:
    session: FakeSession = field(default_factory=FakeSession)
    commands: dict[str | None, list[object]] = field(default_factory=dict)
    dropped_pending: bool = False

    async def get_me(self) -> FakeMe:
        return FakeMe()

    async def set_my_commands(
        self, commands: list[object], language_code: str | None = None
    ) -> None:
        self.commands[language_code] = commands

    async def delete_webhook(self, *, drop_pending_updates: bool) -> None:
        self.dropped_pending = drop_pending_updates


@dataclass
class FakeObserver:
    middlewares: list[object] = field(default_factory=list)

    def middleware(self, middleware: object) -> None:
        self.middlewares.append(middleware)


@dataclass
class FakeDispatcher:
    update: FakeObserver = field(default_factory=FakeObserver)
    routers: list[object] = field(default_factory=list)
    polled_with: object = None

    def include_router(self, router: object) -> None:
        self.routers.append(router)

    async def start_polling(self, bot: object) -> None:
        self.polled_with = bot


async def test_polling_gives_every_update_a_session_and_cleans_up(
    monkeypatch: pytest.MonkeyPatch, engine: AsyncEngine
) -> None:
    bot = FakeBot()
    dispatcher = FakeDispatcher()

    async def open_database() -> AsyncEngine:
        return engine

    monkeypatch.setattr(app, "load_config", lambda: BotConfig("123:not-a-real-one"))
    monkeypatch.setattr(app, "make_bot", lambda _token: bot)
    monkeypatch.setattr(app, "Dispatcher", lambda: dispatcher)
    monkeypatch.setattr(app, "_open_database", open_database)

    await app._poll()

    assert [type(item) for item in dispatcher.update.middlewares] == [SessionMiddleware]
    assert dispatcher.routers == [app.router]
    assert dispatcher.polled_with is bot
    with speaking(Lang.EN):
        assert bot.commands[None] == menu.commands()
    with speaking(Lang.RU):
        assert bot.commands["ru"] == menu.commands()
    assert bot.commands[None] != bot.commands["ru"]
    # Every app language the bot answers in Russian reads a Russian menu too.
    assert bot.commands["uk"] == bot.commands["ru"]
    assert bot.dropped_pending
    assert bot.session.closed


def test_publish_commands_sends_both_menus_and_closes_the_session(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bot = FakeBot()
    monkeypatch.setattr(app, "load_config", lambda: BotConfig("123:not-a-real-one"))
    monkeypatch.setattr(app, "make_bot", lambda _token: bot)

    result = CliRunner().invoke(app.cli, ["publish-commands"])

    assert result.exit_code == 0
    assert {None, "ru", "kk"} <= set(bot.commands)
    assert bot.session.closed


async def test_a_chat_telegram_refuses_a_menu_for_is_left_alone() -> None:
    bot = ChatBot(refuse_menus=True)

    await menu.pin_menu(bot.as_bot(), chat_id=42)

    assert bot.menus == []
