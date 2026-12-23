"""What Telegram shows about the bot before anybody has talked to it.

Three texts, and Telegram puts each in a different place:

* **name**: the chat title, and what Telegram's own search looks at. Hence the words people
  type, "американо" and "падел", and not only the brand. The brand comes first because chat
  lists cut long names off.
* **description**: the whole of the empty-chat screen, shown *before* Start is pressed.
* **short description**: the bot's profile page, and the preview when its link is shared.

``scripts/describe_bot.py`` sends them to Telegram.
"""

from __future__ import annotations

from dataclasses import dataclass

from padel_tour.bot.wording import RUSSIAN_READERS, Lang


@dataclass(frozen=True, slots=True)
class Profile:
    name: str
    description: str
    short_description: str


PROFILES = {
    Lang.RU: Profile(
        name="Padel Tour: американо и мексикано по паделу",
        description=(
            "Турниры по паделу прямо в чате. Бесплатно.\n\n"
            "Добавьте бота в чат вашей компании, соберите состав — и он разложит, кто с кем "
            "играет каждый раунд, посчитает очки и покажет таблицу.\n\n"
            "Американо: каждый играет в паре с каждым. Мексикано: пары на следующий раунд "
            "составляет таблица.\n\n"
            "Нажмите «Начать», а потом /help."
        ),
        short_description=(
            "Турниры по паделу в чате: американо и мексикано, счёт по раундам и таблица. Бесплатно."
        ),
    ),
    Lang.EN: Profile(
        name="Padel Tour: Americano & Mexicano",
        description=(
            "Padel tournaments right in your group chat. Free.\n\n"
            "Add the bot to your group and list who's playing. It works out who plays with "
            "whom each round, keeps the score and shows the table.\n\n"
            "Americano: everyone partners everyone. Mexicano: the table decides the pairs for "
            "the next round.\n\n"
            "Press Start, then send /help."
        ),
        short_description=(
            "Padel Americano and Mexicano in your group chat: pairs, scores and a table. Free."
        ),
    ),
}


def profiles_by_code() -> dict[str, Profile]:
    """The profile for each Telegram ``language_code``; ``""`` is everybody not listed.

    The same split as ``lang_for``, so nobody reads one language on the profile and is
    answered in another. Ordered by how many people see each, because Telegram may refuse
    to go on halfway: Russian, then the default, then the smaller languages.
    """
    russian, english = PROFILES[Lang.RU], PROFILES[Lang.EN]
    return {
        "ru": russian,
        "": english,
        **dict.fromkeys(sorted(RUSSIAN_READERS - {"ru"}), russian),
    }
