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

from PIL import Image, ImageDraw
from PIL.PngImagePlugin import PngInfo

from padel_tour.bot.paint import COURT, COURT_LIT, INK, INK_DIM, NIGHT, SIGN, font

OUT = Path(__file__).resolve().parents[1] / "web" / "public"

#: The bot's avatar and the source of the raster icons. Generated, and its metadata says so.
RACKET = Path(__file__).resolve().parent / "art" / "racket.jpg"

#: What a phone wants for a home-screen icon. One size covers every current device.
TOUCH = 180

#: The large square: an installer's icon, and what bot catalogues ask for.
LARGE = 512

#: What every link unfurler expects. Smaller and Telegram crops it; larger buys nothing.
CARD = (1200, 630)


def ball(size: int) -> Image.Image:
    """A padel ball on its own transparent square.

    Drawn and then masked, because Pillow's ``arc`` has no idea where the ball ends: the
    seams are arcs of circles centred outside it, so without a mask the visible part is two
    black hooks sticking out into the background. The mask is the ball, so what survives is
    exactly the part of each arc that lies on it — which is what a seam is.
    """
    scale = 4  # drawn large and reduced, the cheap way to clean up an edge
    big = size * scale
    layer = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.ellipse((0, 0, big - 1, big - 1), fill=SIGN)

    seam = max(int(big * 0.055), 1)
    for side in (-1, 1):
        centre = big / 2 + side * big * 0.78
        radius = big * 0.66
        draw.arc(
            (centre - radius, big / 2 - radius, centre + radius, big / 2 + radius),
            start=0,
            end=360,
            fill=NIGHT,
            width=seam,
        )

    mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, big - 1, big - 1), fill=255)
    layer.putalpha(mask)
    return layer.resize((size, size), Image.LANCZOS)


def icon() -> None:
    """The racket from the bot's avatar, so the site and the bot are recognisably one thing.

    The tab icon is not made here: a photograph is mush at sixteen pixels, so ``icon.svg`` is
    the same racket drawn by hand with fewer, larger holes.
    """
    with Image.open(RACKET) as photo:
        # Says the picture is generated. It travels with every copy, as on the story cards.
        provenance = PngInfo()
        provenance.add_itxt("XML:com.adobe.xmp", photo.info["xmp"].decode())
        picture = photo.convert("RGB")
    for size, name in ((TOUCH, "apple-touch-icon.png"), (LARGE, "icon-512.png")):
        reduced = picture.resize((size, size), Image.Resampling.LANCZOS)
        reduced.save(OUT / name, pnginfo=provenance)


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
    draw.text((left + 60, top + 60), "Padel Tour", font=font(96), fill=INK)
    draw.text(
        (left + 64, top + 186),
        "Американо и мексикано: сетка, счёт, таблица",
        font=font(40),
        fill=INK_DIM,
    )

    # Bottom right, in the back strip behind the service line — the one region of a padel
    # court that carries no markings, so nothing is drawn over.
    spot = 132
    image.paste(ball(spot), (right - spot - 54, bottom - spot - 54), ball(spot))
    image.save(OUT / "og.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    icon()
    card()
    print(f"wrote apple-touch-icon.png, icon-512.png and og.png to {OUT}")
