"""Send the bot's name and descriptions to Telegram (texts: ``padel_tour.bot.profile``).

Kept as a script rather than done by hand in BotFather, because otherwise the text lives in
one person's chat history and nobody can review a change to it.

    uv run python scripts/describe_bot.py          # show what is set now
    uv run python scripts/describe_bot.py --apply  # write what differs

Telegram limits how often a name may change. Only differences are written, so after a
refusal wait as long as it says and run the same command again: it carries on.
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict

from padel_tour.bot.config import load_config
from padel_tour.bot.profile import profiles_by_code

METHODS = {
    "name": "MyName",
    "description": "MyDescription",
    "short_description": "MyShortDescription",
}


def call(token: str, method: str, **params: str) -> dict[str, object]:
    url = f"https://api.telegram.org/bot{token}/{method}"
    data = urllib.parse.urlencode(params).encode()
    try:
        with urllib.request.urlopen(url, data=data, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as refusal:
        # Telegram explains itself in the body: which limit, and how long to wait.
        return json.load(refusal)


def main() -> int:
    token = load_config().token
    apply = "--apply" in sys.argv

    for code, profile in profiles_by_code().items():
        for field, value in asdict(profile).items():
            label = f"{code or 'default'} {field}"
            answer = call(token, f"get{METHODS[field]}", language_code=code)
            current = answer.get("result")
            if not answer.get("ok") or not isinstance(current, dict):
                print(f"{label}: cannot read, {answer.get('description')}")
                return 1
            if current.get(field) == value:
                print(f"{label}: already set")
                continue
            if not apply:
                print(f"{label}: would change from {current.get(field)!r}")
                continue
            answer = call(token, f"set{METHODS[field]}", language_code=code, **{field: value})
            if not answer.get("ok"):
                print(f"{label}: refused, {answer.get('description')}")
                return 1
            print(f"{label}: ok")

    if not apply:
        print("\nnothing written — pass --apply")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
