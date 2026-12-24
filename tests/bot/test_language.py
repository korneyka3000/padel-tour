"""Which language a chat is answered in, and switching it."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from aiogram.types import BotCommandScopeChat, Chat, InlineKeyboardMarkup, User
from fakes import CHAT_ID, ORGANISER, FakeBot, FakeCommand, query

from conftest import NAMES
from padel_tour.bot import handlers, screens
from padel_tour.bot.callbacks import language
from padel_tour.bot.middleware import LanguageMiddleware
from padel_tour.bot.wording import Lang, current, lang_for, speaking
from padel_tour.db import PROVIDER_TELEGRAM
from padel_tour.services import add_player, create_group, link_group
from padel_tour.services.groups import language_for_link, set_group_language

if TYPE_CHECKING:
    import uuid

    from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("ru", Lang.RU),
        ("uk", Lang.RU),
        ("kk", Lang.RU),
        ("en", Lang.EN),
        ("de", Lang.EN),
        ("pt-br", Lang.EN),
        ("RU", Lang.RU),
        (None, Lang.RU),
    ],
)
def test_the_first_guess_comes_from_the_app_language(code: str | None, expected: Lang) -> None:
    assert lang_for(code) is expected


def test_a_screen_speaks_the_current_language() -> None:
    with speaking(Lang.EN):
        text, markup = screens.home("Tuesday padel", [])
    labels = [button.text for row in markup.inline_keyboard for button in row]

    assert "Nobody yet" in text
    assert "👥 Players" in labels


@pytest.mark.parametrize(("lang", "address"), [(Lang.RU, "/guide"), (Lang.EN, "/en/guide")])
def test_help_opens_the_guide_in_the_same_language(lang: Lang, address: str) -> None:
    with speaking(lang):
        _, markup = screens.help_screen("https://site.test")

    assert markup.inline_keyboard[0][0].url == f"https://site.test{address}"


async def linked_group(session: AsyncSession, *, language: str | None = None) -> uuid.UUID:
    group = await create_group(session, "Вторничный падел", language=language)
    await link_group(session, group.id, PROVIDER_TELEGRAM, str(CHAT_ID))
    for name in NAMES[:4]:
        await add_player(session, group.id, name)
    return group.id


async def language_seen(session: AsyncSession, *, app_language: str | None) -> Lang:
    seen: list[Lang] = []

    async def handler(_event: object, _data: dict[str, object]) -> None:
        seen.append(current())

    data: dict[str, object] = {
        "session": session,
        "event_chat": Chat(id=CHAT_ID, type="group"),
        "event_from_user": User(
            id=ORGANISER, is_bot=False, first_name="A", language_code=app_language
        ),
    }
    await LanguageMiddleware()(handler, Chat(id=CHAT_ID, type="group"), data)
    return seen[0]


async def test_a_chat_without_a_group_is_guessed_from_the_sender(session: AsyncSession) -> None:
    assert await language_seen(session, app_language="en") is Lang.EN
    assert await language_seen(session, app_language="ru") is Lang.RU


async def test_a_group_that_never_chose_speaks_russian_to_anyone(session: AsyncSession) -> None:
    await linked_group(session)

    assert await language_seen(session, app_language="en") is Lang.RU


async def test_a_group_that_chose_keeps_its_choice(session: AsyncSession) -> None:
    await linked_group(session, language="en")

    assert await language_seen(session, app_language="ru") is Lang.EN


async def test_a_new_group_keeps_the_language_it_was_made_in(session: AsyncSession) -> None:
    with speaking(Lang.EN):
        await handlers.group_for(session, CHAT_ID, "Tuesday padel")

    assert await language_for_link(session, PROVIDER_TELEGRAM, str(CHAT_ID)) == "en"


async def test_the_language_command_offers_both() -> None:
    command = FakeCommand("/language")
    await handlers.on_language(command.as_message())

    assert command.replies == ["На каком языке боту говорить в этом чате?"]


async def test_choosing_english_switches_the_chat_and_redraws(session: AsyncSession) -> None:
    group_id = await linked_group(session)
    bot = FakeBot()

    pressed = query(language("en"))
    await handlers.on_press(pressed.as_query(), session, bot.as_bot())

    assert await language_for_link(session, PROVIDER_TELEGRAM, str(CHAT_ID)) == "en"
    assert bot.edited[0].text == "Done: this chat now speaks English."
    home = bot.sent[-1]
    assert home.markup is not None
    assert "🎾 New tournament" in [b.text for row in home.markup.inline_keyboard for b in row]
    assert group_id


async def test_an_unknown_language_is_ignored(session: AsyncSession) -> None:
    await linked_group(session)
    bot = FakeBot()

    pressed = query(language("xx"))
    await handlers.on_press(pressed.as_query(), session, bot.as_bot())

    assert await language_for_link(session, PROVIDER_TELEGRAM, str(CHAT_ID)) == "ru"
    assert bot.edited == []


async def test_an_unsupported_language_cannot_be_stored(session: AsyncSession) -> None:
    group_id = await linked_group(session)

    with pytest.raises(ValueError, match="unsupported"):
        await set_group_language(session, group_id, "xx")


async def test_choosing_a_language_gives_the_chat_a_menu_in_it(session: AsyncSession) -> None:
    """Otherwise the app's language picks the menu, and a Russian app reads a Russian menu
    in a chat the bot answers in English."""
    await linked_group(session)
    bot = FakeBot()

    await handlers.on_press(query(language("en")).as_query(), session, bot.as_bot())

    ((commands, where),) = bot.menus
    assert where["scope"] == BotCommandScopeChat(chat_id=CHAT_ID)
    assert {command.description for command in commands} >= {"Show the tournament screen again"}


def test_home_offers_the_other_language_in_that_language() -> None:
    with speaking(Lang.RU):
        _, in_russian = screens.home("Вторничный падел", [])
    with speaking(Lang.EN):
        _, in_english = screens.home("Tuesday padel", [])

    def labelled(markup: InlineKeyboardMarkup) -> dict[str, str | None]:
        return {b.text: b.callback_data for row in markup.inline_keyboard for b in row}

    assert labelled(in_russian)["🇬🇧 English"] == language("en")
    assert labelled(in_english)["🇷🇺 Русский"] == language("ru")
