"""Fill in what BotFather shows before anybody presses Start.

Three separate texts, and Telegram puts each in a different place:

* **name** — the chat title. It was `padel-tour`, which is the name of a repository.
* **description** — the whole of the empty-chat screen, shown *before* Start is pressed. It
  was blank, so the first thing a new person saw was nothing at all.
* **short description** — the bot's profile page, and the preview when its link is shared.

Kept as a script rather than done by hand in BotFather, because otherwise the text lives in
one person's chat history and nobody can review a change to it.

    uv run python scripts/describe_bot.py          # show what is set now
    uv run python scripts/describe_bot.py --apply  # write these
"""

from __future__ import annotations

import json
import sys
import urllib.parse
import urllib.request

from padel_tour.bot.config import load_config

NAME = "Padel Tour"

#: Shown on the empty chat, before Start. Telegram allows 512 characters; this is the only
#: chance to answer "what is this" before somebody decides.
DESCRIPTION = (
    "Турниры по паделу прямо в чате.\n\n"
    "Добавьте бота в чат вашей компании, соберите состав — и он разложит, кто с кем "
    "играет каждый раунд, посчитает очки и покажет таблицу.\n\n"
    "Американо: каждый играет в паре с каждым. Мексикано: пары на следующий раунд "
    "составляет таблица.\n\n"
    "Нажмите «Начать», а потом /help."
)

#: The profile page and link previews. 120 characters, so one sentence.
SHORT = "Турниры по паделу в чате: американо и мексикано, счёт по раундам и таблица."


def call(token: str, method: str, **params: str) -> dict[str, object]:
    url = f"https://api.telegram.org/bot{token}/{method}"
    data = urllib.parse.urlencode(params).encode()
    with urllib.request.urlopen(url, data=data, timeout=30) as response:
        return json.load(response)


def main() -> int:
    token = load_config().token
    apply = "--apply" in sys.argv

    wanted = {
        "setMyName": ("getMyName", "name", NAME),
        "setMyDescription": ("getMyDescription", "description", DESCRIPTION),
        "setMyShortDescription": ("getMyShortDescription", "short_description", SHORT),
    }

    for setter, (getter, field, value) in wanted.items():
        current = call(token, getter).get("result", {})
        now = current.get(field, "") if isinstance(current, dict) else ""
        if now == value:
            print(f"{field}: already set")  # noqa: T201
            continue
        if not apply:
            print(f"{field}: would change from {now!r}")  # noqa: T201
            continue
        answer = call(token, setter, **{field: value})
        print(f"{field}: {'ok' if answer.get('ok') else answer}")  # noqa: T201

    if not apply:
        print("\nnothing written — pass --apply")  # noqa: T201
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
