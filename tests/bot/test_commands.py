"""Typed commands: /add, /rename, /tournament and /help."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from fakes import CHAT_ID, FakeBot, FakeCommand, FakeUser

from padel_tour.bot import handlers
from padel_tour.db import PROVIDER_TELEGRAM, Tournament
from padel_tour.engine import Format, TournamentConfig
from padel_tour.services import (
    ChatMember,
    add_player,
    create_group,
    link_group,
    list_players,
    start_tournament,
)
from padel_tour.services.errors import UnidentifiedCallerError

if TYPE_CHECKING:
    import uuid

    from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture
def bot() -> FakeBot:
    return FakeBot()


async def linked_group(session: AsyncSession, *names: str) -> uuid.UUID:
    group = await create_group(session, "Вторничный падел")
    await link_group(session, group.id, PROVIDER_TELEGRAM, str(CHAT_ID))
    for name in names:
        await add_player(session, group.id, name)
    return group.id


async def names_on(session: AsyncSession, group_id: uuid.UUID) -> list[str]:
    return sorted(player.name for player in await list_players(session, group_id))


async def test_add_without_names_says_how(session: AsyncSession, bot: FakeBot) -> None:
    command = FakeCommand("/add")

    await handlers.on_add(command.as_message(), session, bot.as_bot())

    assert "/add Аня, Боря" in command.replies[0]
    assert bot.sent == []


async def test_add_puts_new_names_on_the_roster_and_reports_the_rest(
    session: AsyncSession, bot: FakeBot
) -> None:
    group_id = await linked_group(session, "Аня")
    command = FakeCommand("/add Аня, Боря, , Вика")

    await handlers.on_add(command.as_message(), session, bot.as_bot())

    assert await names_on(session, group_id) == ["Аня", "Боря", "Вика"]
    assert command.replies == ["Добавлены: Боря, Вика\nУже были: Аня"]
    assert len(bot.sent) == 1


async def test_add_needs_somebody_to_attribute_it_to(session: AsyncSession, bot: FakeBot) -> None:
    command = FakeCommand("/add Аня", from_user=None)

    with pytest.raises(UnidentifiedCallerError):
        await handlers.on_add(command.as_message(), session, bot.as_bot())


@pytest.mark.parametrize("text", ["/rename", "/rename Аня", "/rename = Анна", "/rename Аня ="])
async def test_rename_without_both_names_says_how(
    session: AsyncSession, bot: FakeBot, text: str
) -> None:
    command = FakeCommand(text)

    await handlers.on_rename(command.as_message(), session, bot.as_bot())

    assert "/rename Аня = Анна" in command.replies[0]


async def test_rename_of_somebody_not_there_says_so(session: AsyncSession, bot: FakeBot) -> None:
    await linked_group(session, "Аня")
    command = FakeCommand("/rename Петя = Пётр")

    await handlers.on_rename(command.as_message(), session, bot.as_bot())

    assert command.replies == ["В составе нет игрока «Петя»"]


async def test_rename_matches_the_name_whatever_its_case(
    session: AsyncSession, bot: FakeBot
) -> None:
    group_id = await linked_group(session, "Аня")
    command = FakeCommand("/rename аня = Анна", from_user=FakeUser(4242))

    await handlers.on_rename(command.as_message(), session, bot.as_bot())

    assert await names_on(session, group_id) == ["Анна"]
    assert command.replies == ["Аня → Анна"]
    assert len(bot.sent) == 1


@pytest.mark.parametrize("text", ["/add Костя", "/rename Аня = Анна"])
async def test_the_roster_commands_explain_a_refusal(
    session: AsyncSession, bot: FakeBot, text: str
) -> None:
    """Silence would read as a broken bot: a command has no alert to fall back on."""
    names = ("Аня", "Боря", "Вика", "Гриша")
    group_id = await linked_group(session, *names)
    players = [player.id for player in await list_players(session, group_id)]
    starter = await handlers.account_for(session, 1)
    await start_tournament(
        session,
        group_id,
        players,
        TournamentConfig(format=Format.AMERICANO),
        actor=ChatMember(starter, group_id),
    )
    command = FakeCommand(text, from_user=FakeUser(2))

    handler = handlers.on_add if text.startswith("/add") else handlers.on_rename
    await handler(command.as_message(), session, bot.as_bot())

    assert "последний турнир" in command.replies[0]
    assert await names_on(session, group_id) == sorted(names)


async def test_tournament_without_one_running_shows_the_group(
    session: AsyncSession, bot: FakeBot
) -> None:
    await linked_group(session, "Аня")

    await handlers.on_tournament(FakeCommand("/tournament").as_message(), session, bot.as_bot())

    assert len(bot.sent) == 1
    assert "Аня" in bot.sent[0].text


async def test_tournament_reposts_the_live_screen_and_remembers_it(
    session: AsyncSession, bot: FakeBot
) -> None:
    names = ("Аня", "Боря", "Вика", "Гриша")
    group_id = await linked_group(session, *names)
    players = [player.id for player in await list_players(session, group_id)]
    view = await start_tournament(
        session, group_id, players, TournamentConfig(format=Format.AMERICANO)
    )

    await handlers.on_tournament(FakeCommand("/tournament").as_message(), session, bot.as_bot())

    # The repost is now the live screen: the next press rewrites it, not the lost one.
    assert len(bot.sent) == 1
    row = await session.get(Tournament, view.id)
    assert row is not None
    assert (row.screen_chat_id, row.screen_message_id) == (CHAT_ID, bot.next_message_id)


async def test_help_answers_in_place() -> None:
    command = FakeCommand("/help")

    await handlers.on_help(command.as_message())

    assert len(command.replies) == 1
