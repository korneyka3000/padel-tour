"""The winner's card for Stories: a full-screen photograph, one word, one name.

The podium is for the group that played; this is for the winner's own followers, who were not
there and give it a second. In that second it has to say *won*, *a tournament*, *padel* — so
there is no score on it, and nobody in the photograph either: a stock player is always the
wrong person for somebody.

The scene moves on with every win, and people start from different ones, so neither a group
nor a regular winner gets the same card each time.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from typing import TYPE_CHECKING

from PIL import Image, ImageDraw, ImageFont, ImageOps

from padel_tour.settings import bot_handle

from .paint import ASSETS, font
from .wording import tr

if TYPE_CHECKING:
    import uuid

WIDTH, HEIGHT = 1080, 1920
CENTRE = WIDTH // 2

TITLE_BASE = 1226
TITLE_WIDTH = 944
SUBTITLE_BASE = 1342
NAME_BASE = 1500
NAME_WIDTH = 930
NAME_SIZE = 170
#: The last line. Apps lay their own controls over a story below this, so nothing else goes there.
ADDRESS_BASE = 1590

#: Where the photograph starts to go dark, and where it is gone.
FADE = (860, 1330)
DARK = (4, 6, 10)
WHITE = "#FFFFFF"
#: Top, middle and bottom of the headline.
GOLD = ((255, 240, 198), (240, 200, 112), (206, 150, 62))

#: The photographs are generated, and the card made from them says so too. Written afresh and
#: not copied: the originals' own metadata also names the account that made them.
GENERATED = b"""<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/">
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
<rdf:Description rdf:about="" xmlns:Iptc4xmpExt="http://iptc.org/std/Iptc4xmpExt/2008-02-29/">
<Iptc4xmpExt:DigitalSourceType>http://cv.iptc.org/newscodes/digitalsourcetype/compositeWithTrainedAlgorithmicMedia</Iptc4xmpExt:DigitalSourceType>
</rdf:Description>
</rdf:RDF>
</x:xmpmeta>
<?xpacket end="w"?>"""


@dataclass(frozen=True, slots=True)
class Scene:
    """One framing of one photograph. ``left`` and ``top`` are fractions of the original."""

    photo: str
    top: float
    left: float = 0.0
    zoom: float = 1.0
    mirrored: bool = False


#: Neighbours use different photographs, so two wins in a row never look alike.
SCENES = (
    Scene("trophy.jpg", top=0.035),
    Scene("medal.jpg", top=0.03),
    Scene("trophy.jpg", top=0.06, left=0.068, zoom=1.42, mirrored=True),
    Scene("medal.jpg", top=0.1, left=0.215, zoom=1.3),
)


def scene_for(player_id: uuid.UUID, win_number: int) -> Scene:
    """Where this player starts, moved on by one for every win since the first."""
    return SCENES[(player_id.int + win_number - 1) % len(SCENES)]


def render(name: str, scene: Scene) -> bytes:
    """The card as a JPEG: it is a photograph, and a PNG of one weighs several times more."""
    with Image.open(ASSETS / "scenes" / scene.photo) as photo:
        card = _framed(photo.convert("RGB"), scene)

    card.paste(DARK, (0, 0), _fade())
    title = tr("story.title")
    _gild(card, title, _fitted(title, width=TITLE_WIDTH, largest=420))

    draw = ImageDraw.Draw(card)
    lines = (
        (SUBTITLE_BASE, tr("story.subtitle"), font(62)),
        (NAME_BASE, name, _fitted(name, width=NAME_WIDTH, largest=NAME_SIZE)),
        (ADDRESS_BASE, bot_handle(), font(40)),
    )
    for base, text, face in lines:
        draw.text((CENTRE, base), text, font=face, fill=WHITE, anchor="ms")

    buffer = BytesIO()
    card.save(buffer, format="JPEG", quality=92, xmp=GENERATED)
    return buffer.getvalue()


def _framed(photo: Image.Image, scene: Scene) -> Image.Image:
    """The part of the photograph this scene shows, at the full width of the card."""
    if scene.mirrored:
        photo = ImageOps.mirror(photo)
    left, top = round(photo.width * scene.left), round(photo.height * scene.top)
    right = min(photo.width, left + round(photo.width / scene.zoom))
    bottom = min(photo.height, top + round(photo.height / scene.zoom))
    shown = photo.crop((left, top, right, bottom))

    card = Image.new("RGB", (WIDTH, HEIGHT), DARK)
    height = round(shown.height * WIDTH / shown.width)
    card.paste(shown.resize((WIDTH, height), Image.Resampling.LANCZOS))
    return card


def _fade() -> Image.Image:
    """Clear over the picture, solid under the words."""
    start, end = FADE
    column = Image.new("L", (1, HEIGHT))
    for y in range(HEIGHT):
        column.putpixel((0, y), round(255 * min(1.0, max(0.0, (y - start) / (end - start)))))
    return column.resize((WIDTH, HEIGHT))


def _gild(card: Image.Image, text: str, face: ImageFont.FreeTypeFont) -> None:
    """The headline, filled with gold that darkens towards the foot of the letters."""
    letters = Image.new("L", card.size)
    ImageDraw.Draw(letters).text((CENTRE, TITLE_BASE), text, font=face, fill=255, anchor="ms")
    box = letters.getbbox()
    if box is None:  # pragma: no cover - the headline is ours and is never blank
        return
    left, top, right, bottom = box
    gold = Image.new("RGB", (1, len(GOLD)))
    for y, colour in enumerate(GOLD):
        gold.putpixel((0, y), colour)
    fill = gold.resize((right - left, bottom - top), Image.Resampling.BILINEAR)
    card.paste(fill, (left, top), letters.crop(box))


def _fitted(text: str, *, width: int, largest: int) -> ImageFont.FreeTypeFont:
    """The headline face, as large as lets this text fit on one line."""
    face = _headline(largest)
    length = face.getlength(text)
    if length <= width:
        return face
    return _headline(max(1, int(largest * width / length)))


@lru_cache(maxsize=32)
def _headline(size: int) -> ImageFont.FreeTypeFont:
    """Condensed, unlike the rest of the bot: a long name stays large on a narrow card."""
    face = ImageFont.truetype(ASSETS / "SofiaSansExtraCondensed.ttf", size)
    face.set_variation_by_axes([900])
    return face


__all__ = ["HEIGHT", "SCENES", "WIDTH", "Scene", "render", "scene_for"]
