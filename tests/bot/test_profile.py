"""The bot's public profile: Telegram's limits, and one language from profile to reply."""

from __future__ import annotations

import pytest

from padel_tour.bot.profile import PROFILES, profiles_by_code
from padel_tour.bot.wording import Lang, lang_for


@pytest.mark.parametrize("lang", list(Lang))
def test_every_language_fits_telegrams_limits(lang: Lang) -> None:
    profile = PROFILES[lang]

    assert 0 < len(profile.name) <= 64
    assert 0 < len(profile.description) <= 512
    assert 0 < len(profile.short_description) <= 120


def test_the_name_starts_with_the_brand_and_carries_the_words_people_search_for() -> None:
    russian, english = PROFILES[Lang.RU].name, PROFILES[Lang.EN].name

    assert russian.startswith("Padel Tour")
    assert english.startswith("Padel Tour")
    assert all(word in russian for word in ("американо", "мексикано", "падел"))
    assert all(word in english for word in ("Americano", "Mexicano"))


def test_the_profile_is_in_the_language_the_bot_will_answer_in() -> None:
    profiles = profiles_by_code()

    for code in ("ru", "uk", "kk", "en", "es", "tr"):
        assert profiles.get(code, profiles[""]) == PROFILES[lang_for(code)]


def test_russian_and_the_default_are_sent_before_the_smaller_languages() -> None:
    assert list(profiles_by_code())[:2] == ["ru", ""]
