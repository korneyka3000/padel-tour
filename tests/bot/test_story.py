"""The card a winner posts to Stories, and the button that asks for it."""

from __future__ import annotations

import uuid
from io import BytesIO
from itertools import pairwise
from typing import TYPE_CHECKING

import pytest
from fakes import CHAT_ID, FakeBot, FakeQuery, query
from PIL import Image

from conftest import NAMES, make_tournament, play_round
from padel_tour.bot import handlers, screens, story
from padel_tour.bot.callbacks import story as story_button
from padel_tour.bot.paint import ASSETS
from padel_tour.bot.wording import Lang, speaking
from padel_tour.db import PROVIDER_TELEGRAM
from padel_tour.services import create_group, link_group

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from padel_tour.services import TournamentView


def opened(card: bytes) -> Image.Image:
    return Image.open(BytesIO(card))


def brightest(card: Image.Image, top: int, bottom: int) -> int:
    """The lightest grey between two heights."""
    histogram = card.crop((0, top, card.width, bottom)).convert("L").histogram()
    return max(grey for grey, count in enumerate(histogram) if count)


async def finished_here(session: AsyncSession) -> TournamentView:
    view = await make_tournament(session, names=NAMES[:4])
    await link_group(session, view.group_id, PROVIDER_TELEGRAM, str(CHAT_ID))
    for number in range(1, view.total_rounds + 1):
        view = await play_round(session, view, number)
    return view


async def press(session: AsyncSession, bot: FakeBot, data: str) -> FakeQuery:
    pressed = query(data)
    await handlers.on_press(pressed.as_query(), session, bot.as_bot())
    return pressed


def button_labels(markup: object) -> list[str]:
    return [button.text for row in getattr(markup, "inline_keyboard", []) for button in row]


@pytest.mark.parametrize("scene", story.SCENES)
def test_every_scene_fills_a_story(scene: story.Scene) -> None:
    card = opened(story.render("Аня", scene))

    assert card.format == "JPEG"
    assert card.size == (story.WIDTH, story.HEIGHT)
    # A photograph above, and nothing but the dark where apps put their own controls.
    assert brightest(card, 0, 700) > 200
    assert brightest(card, 1650, story.HEIGHT) < 30


@pytest.mark.parametrize("photo", sorted({scene.photo for scene in story.SCENES}))
def test_a_photograph_says_it_is_generated_and_not_by_whom(photo: str) -> None:
    raw = (ASSETS / "scenes" / photo).read_bytes()

    assert b"TrainedAlgorithmicMedia" in raw
    # Canva writes the account into these fields, and the repository is public.
    for personal in (b"Author", b"CreatorTool", b"attribution.com"):
        assert personal not in raw


def test_the_card_still_says_the_photograph_is_generated() -> None:
    card = opened(story.render("Аня", story.SCENES[0]))

    assert b"TrainedAlgorithmicMedia" in card.info["xmp"]


@pytest.mark.parametrize(
    "name",
    ["Аня", "Александр Константинопольский", "Щ" * 100],
    ids=["short", "long", "longest"],
)
def test_a_name_of_any_length_stays_inside_the_card(name: str) -> None:
    card = opened(story.render(name, story.SCENES[0])).convert("L")
    line = card.crop((0, story.NAME_BASE - 120, story.WIDTH, story.NAME_BASE + 40))

    box = line.point(lambda value: 255 if value > 128 else 0).getbbox()

    assert box is not None
    assert box[0] > 40
    assert box[2] < story.WIDTH - 40


def test_the_headline_speaks_the_chat_language() -> None:
    russian = story.render("Anna", story.SCENES[0])
    with speaking(Lang.EN):
        english = story.render("Anna", story.SCENES[0])

    assert russian != english


def test_each_win_moves_to_another_photograph() -> None:
    player = uuid.uuid7()
    scenes = [story.scene_for(player, win) for win in range(1, 6)]

    assert len(set(scenes[:4])) == len(story.SCENES)
    assert scenes[4] == scenes[0]
    assert all(now.photo != then.photo for now, then in pairwise(scenes))


def test_people_start_from_different_scenes() -> None:
    first_wins = {story.scene_for(uuid.UUID(int=number), 1) for number in range(4)}

    assert len(first_wins) == len(story.SCENES)


async def test_the_button_posts_the_card_and_goes_away(session: AsyncSession) -> None:
    view = await finished_here(session)
    bot = FakeBot()
    _, before = screens.podium_caption(view)
    assert "📸 Карточка для сторис" in button_labels(before)

    await press(session, bot, story_button(view.id))

    assert bot.photos == ["Сохраните картинку и выложите в сторис"]
    (after,) = bot.remarked
    assert button_labels(after.markup) == ["📊 Вся таблица", "🎾 Провести свой турнир"]


async def test_the_button_stays_when_the_photo_is_refused(session: AsyncSession) -> None:
    view = await finished_here(session)
    bot = FakeBot(refuse_photos=True)

    pressed = await press(session, bot, story_button(view.id))

    assert bot.remarked == []
    assert pressed.answers[-1].alert


async def test_a_tournament_that_is_gone_is_explained(session: AsyncSession) -> None:
    await finished_here(session)
    bot = FakeBot()

    pressed = await press(session, bot, story_button(uuid.uuid7()))

    assert pressed.answers[-1].alert
    assert bot.photos == []


async def test_a_chat_cannot_ask_for_another_groups_card(session: AsyncSession) -> None:
    elsewhere = await make_tournament(session, names=NAMES[:4])
    for number in range(1, elsewhere.total_rounds + 1):
        elsewhere = await play_round(session, elsewhere, number)
    here = await create_group(session, "Другой чат")
    await link_group(session, here.id, PROVIDER_TELEGRAM, str(CHAT_ID))
    bot = FakeBot()

    await press(session, bot, story_button(elsewhere.id))
    await press(session, bot, "story:nonsense")

    assert bot.photos == []


async def test_a_running_tournament_has_no_winner_to_draw(session: AsyncSession) -> None:
    view = await make_tournament(session, names=NAMES[:4])
    await link_group(session, view.group_id, PROVIDER_TELEGRAM, str(CHAT_ID))
    bot = FakeBot()

    await press(session, bot, story_button(view.id))

    assert bot.photos == []
