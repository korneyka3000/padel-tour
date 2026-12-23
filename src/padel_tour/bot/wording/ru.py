"""Everything the bot says, in Russian.

Keys are dotted by where the text appears. Placeholders are ``str.format`` fields; anything
a user typed is escaped by the caller before it gets here, never by the catalogue.
"""

from __future__ import annotations

#: Plain sentences and labels.
TEXTS: dict[str, str] = {
    # labels
    "format.americano": "Американо",
    "format.mexicano": "Мексикано",
    "pattern.crossover": "1+4 против 2+3",
    "pattern.split": "1+3 против 2+4",
    "pattern.top_heavy": "1+2 против 3+4",
    # buttons that move between screens
    "nav.home": "🏠 В начало",
    "nav.squad": "👥 Состав",
    "nav.history": "📜 История",
    "nav.table": "📊 Таблица",
    "nav.chart": "📈 График",
    "nav.to_round": "🎾 К раунду",
    "nav.finish": "🏁 Завершить",
    "nav.back": "← Назад",
    "nav.cancel": "✖️ Отмена",
    "nav.next": "Дальше →",
    # home
    "home.count": "<b>{count}</b> {players}",
    "home.more": "<i>…и ещё {rest}</i>",
    "home.empty": "Пока никого. Добавьте игроков: <code>/add Аня, Боря, Вика</code>",
    "home.new": "🎾 Новый турнир",
    # squad
    "squad.title": "<b>Состав группы</b>",
    "squad.empty": "Пока никого.",
    "squad.claim_hint": "Отметьте себя — тогда бот запомнит вашу статистику.",
    "squad.add_hint": "Добавить: <code>/add Аня, Боря</code>",
    "squad.rename_hint": "Переименовать: <code>/rename Аня = Анна</code>",
    "squad.me": "это я",
    "squad.me_marked": "это я ✓",
    "squad.open": "Состав меняет любой в этом чате.",
    "squad.closed": "Состав меняет тот, кто начал последний турнир.",
    "squad.do_open": "🔓 Разрешить менять всем в чате",
    "squad.do_close": "🔒 Оставить только начавшему турнир",
    # who plays
    "roster.title": "<b>Кто играет?</b>",
    "roster.untick": "Все отмечены — снимите тех, кого сегодня нет.",
    "roster.chosen": "Выбрано: <b>{chosen}</b> из {total}",
    "roster.ready": "Можно начинать.",
    "roster.need": "Нужно {options} — столько влезает в корты по четверо.",
    # settings
    "setup.title": "<b>Настройки турнира</b>",
    "setup.size": "Игроков: <b>{players}</b>, кортов: <b>{courts}</b>",
    "setup.americano": "Американо: {count} {rounds}, каждый с каждым в паре.",
    "setup.mexicano": "Мексикано: пары по таблице после каждого раунда.",
    "setup.to": "до {points}",
    "setup.fewer": "−1 раунд",
    "setup.rounds": "{rounds} раундов",
    "setup.more": "+1 раунд",
    "setup.draw": "🎲 Жеребьёвка",
    # the draw and the round
    "draw.title": "<b>Жеребьёвка — {format}</b>",
    "draw.round": "<b>Раунд {number}</b>",
    "draw.rounds": "Раундов: {total}",
    "draw.reroll": "🎲 Пересдать",
    "draw.go": "▶️ Поехали",
    "draw.later": "<b>Раунды {first}–{last}</b>",
    "draw.rest": "<i>…и ещё {rest} {rounds}: покажу по ходу турнира.</i>",
    "match.court": "Корт {court}",
    "round.title": "<b>Раунд {number} из {total}</b>",
    "round.target": "<i>матч до {points} очков</i>",
    "round.score": "✍️ Счёт — корт {court}",
    "round.plan_done": "<b>Сыграно {total} из {total}</b>",
    "round.leader": "Впереди <b>{name}</b> — {points}.",
    "round.more_or_done": "Играем ещё раунд или заканчиваем?",
    "round.extend": "➕ Ещё раунд",
    # entering a score
    "score.court_round": "<b>Корт {court}, раунд {number}</b>",
    "score.who_won": "Кто выиграл?",
    "score.draw": "🤝 Ничья",
    "score.court": "<b>Корт {court}</b>",
    "score.how_many": "Сколько очков у победителей? Матч до {points}.",
    # the table
    "table.player": "игрок",
    "table.points": "очки",
    "table.diff": "разн",
    "table.title": "<b>Таблица</b> · сыграно {played} из {total}",
    "finish.title": "🏆 <b>Турнир завершён</b>",
    "finish.winner": "Победитель — <b>{name}</b>, {points} очков",
    "finish.thanks": "<i>Сыграли все {count}. Спасибо каждому.</i>",
    "finish.confirm_title": "<b>Завершить турнир?</b>",
    "finish.confirm_body": "Сыграно {played} из {total}. Таблица останется как есть.",
    "finish.yes": "🏁 Да, завершить",
    "finish.no": "← Нет",
    "chart.title": "<b>Ход турнира</b>",
    "chart.subtitle": "Места по раундам.",
    "chart.open": "📊 Открыть график",
    "chart.nothing": "Сыграйте раунд — тогда будет что показать",
    "podium.title": "ТУРНИР ЗАВЕРШЁН",
    "podium.subtitle": "{format} · {count} {players} · до {points}",
    "podium.caption": "🏆 <b>{name}</b> берёт турнир",
    "podium.footer": "Свой турнир в чате — {address}",
    "podium.table": "📊 Вся таблица",
    "podium.invite": "🎾 Провести свой турнир",
    "podium.story": "📸 Карточка для сторис",
    "story.title": "ПОБЕДА",
    "story.subtitle": "в турнире по паделу",
    "story.caption": "Сохраните картинку и выложите в сторис",
    "story.refused": "Не получилось отправить картинку. Разрешите боту присылать фото в этот чат.",
    # history
    "history.title": "<b>Прошедшие турниры</b>",
    "history.empty": "Пока ни одного.",
    "history.running": " <i>(идёт)</i>",
    "history.rest": "  <i>и ещё {count} {players}</i>",
    "history.unplayed": "  <i>ещё не сыграно ни одного раунда</i>",
    # notes flashed above the message
    "note.extended": "Ещё раунд",
    "note.finished": "Турнир завершён",
    "note.next_round": "Следующий раунд",
    "note.recorded": "Записал",
    "note.score_range": "Счёт победителя — от {lowest} до {points}",
    "note.claimed": "Теперь вы — {name}",
    "note.roster_opened": "Теперь состав может менять любой в чате",
    "note.roster_closed": "Теперь состав меняет только тот, кто начал турнир",
    "note.released": "Больше не {name}",
    "note.dropped": "{name} убран",
    "note.roster_changed": "Состав больше не подходит под формат — поправьте на прошлом экране",
    "note.start_over": "Начните заново",
    "note.drawn": "Жеребьёвка готова",
    "note.rerolled": "Пересдал",
    # commands
    "start.joined": "Готово — теперь вы играете как <b>{name}</b>",
    "add.usage": "Кого добавить? Например: <code>/add Аня, Боря</code>",
    "add.added": "Добавлены: {names}",
    "add.already": "Уже были: {names}",
    "login.private": "Напишите мне <code>/login</code> в личку — ссылка личная.",
    "login.link": "Ссылка для входа на сайт — она одноразовая и живёт пятнадцать минут:\n{url}",
    "feedback.usage": (
        "Напишите, что добавить или что не так, одним сообщением:\n"
        "<code>/feedback хочу турнир на 10 человек</code>"
    ),
    "feedback.private": "личка",
    "feedback.thanks": "Спасибо! Сообщение получено.",
    "rename.usage": "Как переименовать? Например: <code>/rename Аня = Анна</code>",
    "rename.unknown": "В составе нет игрока «{name}»",
    "language.choose": "На каком языке боту говорить в этом чате?",
    "language.set": "Готово — в этом чате бот говорит по-русски.",
    # help
    "help.body": "\n".join(
        [
            "<b>Padel Tour</b> — турниры прямо в чате.",
            "",
            "Добавьте бота в чат вашей компании, соберите состав, и он сам разложит,",
            "кто с кем играет каждый раунд, посчитает очки и покажет таблицу.",
            "",
            "<b>С чего начать</b>",
            "1. <code>/add Аня, Боря, Вика</code> — соберите состав",
            "2. «🎾 Новый турнир» — выберите, кто сегодня играет, и формат",
            "3. После каждого матча жмите счёт — таблица пересчитается сама",
            "",
            "<b>Команды</b>",
            "· <code>/add</code> — добавить игроков",
            "· <code>/rename Аня = Анна</code> — исправить имя",
            "· <code>/tournament</code> — показать турнир заново",
            "· <code>/language</code> — переключить бота на английский или русский",
            "· <code>/login</code> — ссылка на сайт (только в личке)",
            "· <code>/feedback текст</code> — написать нам, чего не хватает",
            "",
            "Чем американо отличается от мексикано и как считается таблица — в руководстве.",
        ]
    ),
    "help.guide": "📖 Руководство",
    # the command menu Telegram shows after a slash
    "command.start": "Начать и показать текущий экран",
    "command.help": "Что это и как играть",
    "command.add": "Добавить игроков: /add Аня, Боря",
    "command.rename": "Переименовать: /rename Аня = Анна",
    "command.tournament": "Показать экран турнира заново",
    "command.language": "Русский / English",
    "command.login": "Ссылка для входа на сайт (в личке)",
    "command.feedback": "Написать нам: идея, ошибка, пожелание",
}

#: Nouns that agree with a number: one, few, many (1 игрок, 2 игрока, 5 игроков).
NOUNS: dict[str, tuple[str, ...]] = {
    "player": ("игрок", "игрока", "игроков"),
    "round": ("раунд", "раунда", "раундов"),
}

#: Error code to sentence. Keyed by the code rather than the class so this file needs to
#: import neither the engine nor the service layer — it is wording, not logic.
ERRORS: dict[str, str] = {
    # permissions
    "not_signed_in": "Нужно войти",
    "forbidden": "Так нельзя",
    "not_a_member": "Вы не состоите в этой группе",
    "not_the_owner": (
        "Это может сделать только владелец группы, "
        "а в группе из чата — тот, кто начал последний турнир"
    ),
    "not_the_organiser": "Это может сделать только тот, кто начал турнир",
    "finish_too_soon": (
        "Завершить турнир может тот, кто его начал, а через 12 часов после начала — любой в чате"
    ),
    "not_on_this_court": "Счёт вносит тот, кто играл этот матч, или организатор",
    # service
    "group_not_found": "Такой группы нет",
    "player_not_found": "Такого игрока нет",
    "tournament_not_found": "Такого турнира нет",
    # Only the admin table browser can raise this, and the bot has no admin screens.
    # It is here because the check is "every code has words", and an exception to that
    # rule is how the next one goes unnoticed.
    "table_not_found": "Такой таблицы нет",
    "duplicate_group_name": "Группа с таким названием уже есть",
    "duplicate_player_name": "Такое имя в группе уже занято",
    "player_not_in_group": "Этот игрок из другой группы",
    "inactive_player": "Этот игрок больше не в составе",
    "active_tournament_exists": "В этой группе уже идёт турнир — сначала завершите его",
    "invalid_token": "Ссылка недействительна — запросите новую",
    "token_expired": "Ссылка устарела — запросите новую",
    "too_many_requests": "Письмо уже отправлено — проверьте почту",
    "too_much_feedback": "Слишком много сообщений за час — попробуйте позже",
    "too_many_starts": (
        "Слишком много новых турниров за час. "
        "Попробуйте позже или проведите турнир через бота в Telegram"
    ),
    "invite_not_found": "Приглашение не найдено",
    "invite_used": "Приглашение уже использовано",
    "no_active_tournament": "Сейчас нет активного турнира",
    "no_tournaments_yet": "Турниров ещё не было",
    "unidentified_caller": "Не вижу, от кого сообщение — напишите от своего имени",
    "player_already_claimed": "{name} уже занят(а)",
    "already_playing_here": "В этой группе вы уже {name}",
    # engine
    "invalid_config": "Такие настройки не сходятся",
    "invalid_player_count": "Игроков должно быть кратно четырём",
    "unsupported_player_count": "Для такого числа игроков расписания пока нет",
    "duplicate_player": "Один и тот же игрок дважды в составе",
    "unknown_match": "Такого матча нет",
    "invalid_score": "Счёт не сходится с матчем",
    "result_already_recorded": "Счёт уже записан — исправьте его",
    "round_incomplete": "В этом раунде сыграно не всё",
    "reroll_too_late": "Пересдавать можно только до первого результата",
    "tournament_finished": "Турнир уже завершён",
    "no_more_rounds": "Раунды кончились",
    "wrong_format": "Так в этом формате нельзя",
}


def plural_form(count: int) -> int:
    """Which of the three forms: 1 игрок, 2 игрока, 5 игроков, and the teens exception."""
    last_two = count % 100
    last = count % 10
    if last == 1 and last_two != 11:  # noqa: PLR2004 - the rule is in the numbers
        return 0
    if 2 <= last <= 4 and not 12 <= last_two <= 14:  # noqa: PLR2004 - the rule is in the numbers
        return 1
    return 2


__all__ = ["ERRORS", "NOUNS", "TEXTS", "plural_form"]
