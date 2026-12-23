"""The site's pictures are the size they promise, and say that they are generated."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "web" / "public"
RACKET = ROOT / "scripts" / "art" / "racket.jpg"
MANIFEST = json.loads((PUBLIC / "manifest.webmanifest").read_text(encoding="utf-8"))
RASTER = {
    icon["src"].removeprefix("/"): icon["sizes"]
    for icon in MANIFEST["icons"]
    if icon["type"] == "image/png"
}


@pytest.mark.parametrize("name", sorted(RASTER))
def test_an_icon_has_the_size_the_manifest_declares(name: str) -> None:
    with Image.open(PUBLIC / name) as icon:
        assert f"{icon.width}x{icon.height}" == RASTER[name]


@pytest.mark.parametrize(
    "path", [RACKET, *(PUBLIC / name for name in ("og.png", *sorted(RASTER)))], ids=str
)
def test_the_racket_says_it_is_generated(path: Path) -> None:
    assert b"trainedAlgorithmicMedia" in path.read_bytes()


def test_the_link_preview_has_the_size_unfurlers_expect() -> None:
    with Image.open(PUBLIC / "og.png") as card:
        assert card.size == (1200, 630)
