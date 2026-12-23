"""Generate the images the site cannot draw in CSS: the home-screen icon and the link card.

Committed as a script rather than as files somebody once exported: the card is made of the same
palette as everything else and will be wrong the day it changes, and the icons are cut from one
picture. Run it:

    uv run python scripts/make_art.py

Pillow rather than an SVG toolchain: the bot already draws its chart and its podium card with
it, using this exact palette and this exact typeface, so a link preview and a picture in a
chat come out of one place and look like one product.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter
from PIL.PngImagePlugin import PngInfo

from padel_tour.bot.paint import COURT, COURT_LIT, INK, INK_DIM, NIGHT, font

OUT = Path(__file__).resolve().parents[1] / "web" / "public"

#: The bot's avatar and the source of the raster icons. Generated, and its metadata says so.
RACKET = Path(__file__).resolve().parent / "art" / "racket.jpg"

#: What a phone wants for a home-screen icon. One size covers every current device.
TOUCH = 180

#: The large square: an installer's icon, and what bot catalogues ask for.
LARGE = 512

#: What every link unfurler expects. Smaller and Telegram crops it; larger buys nothing.
CARD = (1200, 630)

#: How much of the card's height the racket takes. Any taller and it reaches the words.
RACKET_HEIGHT = 550

#: The outline of the grip in the photograph, in its pixels.
GRIP = ((210, 846), (290, 890), (283, 912), (207, 1023), (93, 1023), (106, 1002), (200, 858))


def racket(height: int) -> Image.Image:
    """The racket cut out of its photograph, on a transparent ground.

    The face is found by its red channel: the ground is teal and the holes are dark, so both
    fall away and the court shows through where the photograph had nothing. The grip is black on
    near-black, which no threshold separates, so its two straight edges are given by hand. It
    leaves the photograph at the bottom, so the cut-out has to stand on the edge of the card.
    """
    with Image.open(RACKET) as photo:
        picture = photo.convert("RGB")
    mask = picture.getchannel("R").point(lambda red: min(255, max(0, red - 60) * 4))
    ImageDraw.Draw(mask).polygon(GRIP, fill=255)
    picture.putalpha(mask.filter(ImageFilter.GaussianBlur(0.8)))
    box = mask.getbbox()
    if box is None:
        raise ValueError(f"no racket found in {RACKET}")
    cut = picture.crop(box)
    return cut.resize((round(cut.width * height / cut.height), height), Image.Resampling.LANCZOS)


def provenance() -> PngInfo:
    """Says the picture is generated. It travels with every copy, as on the story cards."""
    with Image.open(RACKET) as photo:
        mark = PngInfo()
        mark.add_itxt("XML:com.adobe.xmp", photo.info["xmp"].decode())
    return mark


def icon() -> None:
    """The racket from the bot's avatar, so the site and the bot are recognisably one thing.

    The tab icon is not made here: a photograph is mush at sixteen pixels, so ``icon.svg`` is
    the same racket drawn by hand with fewer, larger holes.
    """
    with Image.open(RACKET) as photo:
        picture = photo.convert("RGB")
    for size, name in ((TOUCH, "apple-touch-icon.png"), (LARGE, "icon-512.png")):
        reduced = picture.resize((size, size), Image.Resampling.LANCZOS)
        reduced.save(OUT / name, pnginfo=provenance())


def floodlight(size: tuple[int, int]) -> Image.Image:
    """The app's own lighting, reused so text has something to sit on.

    A plain dark bar would read as a banner pasted over a photograph. This is the same idea
    the court already uses in CSS — brightest where the light is, falling away — so the card
    looks lit rather than covered.
    """
    _, height = size
    scrim = Image.new("L", (1, height))
    for y in range(height):
        fade = max(0.0, 1 - (y / (height * 0.62)) ** 1.6)
        scrim.putpixel((0, y), int(215 * fade))
    return scrim.resize(size, Image.BILINEAR)


def card() -> None:
    """The picture that appears when somebody drops a link into a chat.

    The court is the whole card rather than a strip under the title, because at 2:1 it is
    almost exactly the shape of a link preview — and because a court squeezed to 4:1 stops
    being a padel court: the service lines land where a tennis court keeps its tramlines,
    which is the confusion this drawing was fixed to avoid in the first place.
    """
    width, height = CARD
    image = Image.new("RGB", CARD, NIGHT)
    draw = ImageDraw.Draw(image)

    margin = 36
    left, top = margin, margin
    right, bottom = width - margin, height - margin
    span, depth = right - left, bottom - top

    draw.rectangle((left, top, right, bottom), fill=COURT, outline=COURT_LIT, width=3)

    # Service lines 6.95m from the net on a 10m half, and the centre line only between the
    # net and them — never into the back strip, where a real court has no line at all.
    net = left + span / 2
    service = span / 2 * 0.695
    middle = top + depth / 2
    for x in (net - service, net + service):
        draw.line((x, top, x, bottom), fill=INK_DIM, width=2)
    draw.line((net - service, middle, net + service, middle), fill=INK_DIM, width=2)
    # The net last and brightest: it divides the game rather than the court, and at this size
    # every other marking is a hairline.
    draw.line((net, top, net, bottom), fill=INK, width=6)

    image.paste(Image.new("RGB", CARD, NIGHT), (0, 0), floodlight(CARD))

    draw = ImageDraw.Draw(image)
    draw.text((left + 60, top + 28), "Padel Tour", font=font(96), fill=INK)
    draw.text(
        (left + 64, top + 150),
        "Американо и мексикано:\nсетка, счёт, таблица",
        font=font(40),
        fill=INK_DIM,
        spacing=14,
    )

    # On the right, where the words are not, standing on the bottom edge.
    drawn = racket(RACKET_HEIGHT)
    image.paste(drawn, (width - margin - drawn.width - 24, height - drawn.height), drawn)
    image.save(OUT / "og.png", pnginfo=provenance())


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    icon()
    card()
    print(f"wrote apple-touch-icon.png, icon-512.png and og.png to {OUT}")
