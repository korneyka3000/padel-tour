"""The final card is what gets forwarded, so it has to lead somewhere."""

from __future__ import annotations

from io import BytesIO
from typing import TYPE_CHECKING

from PIL import Image

from conftest import NAMES, make_tournament, play_round
from padel_tour.bot import podium, screens
from padel_tour.bot.wording import Lang, speaking
from padel_tour.settings import bot_address, bot_handle, invite_url

if TYPE_CHECKING:
    import pytest
    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.services import TournamentView


async def finished(session: AsyncSession) -> TournamentView:
    view = await make_tournament(session, names=NAMES[:4])
    for number in range(1, view.total_rounds + 1):
        view = await play_round(session, view, number)
    return view


def links(markup: object) -> list[str]:
    rows = getattr(markup, "inline_keyboard", [])
    return [button.url for row in rows for button in row if button.url]


async def test_the_caption_offers_the_table_and_a_tournament_of_your_own(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("BOT_USERNAME", "padeltourbot")
    view = await finished(session)

    text, markup = screens.podium_caption(view)

    assert view.standings[0].name in text
    assert links(markup) == [
        f"http://localhost:5173/t/{view.id}?src=podium",
        "https://t.me/padeltourbot?startgroup=src_podium",
    ]


async def test_the_caption_speaks_the_chat_language(session: AsyncSession) -> None:
    view = await finished(session)

    with speaking(Lang.EN):
        text, markup = screens.podium_caption(view)

    labels = [button.text for row in markup.inline_keyboard for button in row]
    assert "takes the tournament" in text
    assert labels == ["📸 Card for Stories", "📊 Full table", "🎾 Run your own tournament"]


def test_without_a_username_the_invitation_goes_to_the_site() -> None:
    assert invite_url("podium") == "http://localhost:5173/?src=podium"
    assert bot_address() == "http://localhost:5173"
    assert bot_handle() == "http://localhost:5173"


def test_with_a_username_the_card_names_the_bot(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BOT_USERNAME", "@padeltourbot")

    assert bot_address() == "t.me/padeltourbot"
    assert bot_handle() == "@padeltourbot"


async def test_the_card_leaves_room_for_where_it_came_from(session: AsyncSession) -> None:
    view = await finished(session)

    card = podium.render(view)

    assert card is not None
    image = Image.open(BytesIO(card))
    below = len(view.standings) - podium.PODIUM
    listed = podium.LIST_TOP + podium.ROW * below + podium.BOTTOM
    assert image.height == listed + podium.FOOTER


async def test_the_final_table_invites_a_tournament_of_your_own(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("BOT_USERNAME", "padeltourbot")
    view = await finished(session)

    _, markup = screens.finish_screen(view)

    assert "https://t.me/padeltourbot?startgroup=src_results" in links(markup)
