/**
 * Two languages, no library.
 *
 * `react-i18next` under two locales is a runtime, a plugin chain and a config file in
 * exchange for `t('key')`. What a library actually buys is the guarantee that no key is
 * missing — and TypeScript gives that for free: `en` is typed against the keys of `ru`, so
 * a forgotten phrase is a build failure rather than a blank on somebody's screen.
 *
 * Counting and dates go through `Intl`. The hand-written `plural()` this replaces knew only
 * Russian and would have lied in English.
 */

export type Locale = 'ru' | 'en'

export const LOCALES: Locale[] = ['ru', 'en']

/** Shown in the switcher. Each language names itself — nobody looks for "Russian". */
export const LOCALE_LABEL: Record<Locale, string> = { ru: 'RU', en: 'EN' }

export const ru = {
  // ─────────────────────────────────────────────────────────────── chrome
  'nav.signIn': 'Войти',
  'nav.signOut': 'Выйти',
  'nav.profile': 'Профиль',
  'nav.home': '← На главную',
  'nav.toGroup': '← К группе',
  'nav.language': 'Язык',

  'async.loading': 'Загружаем',
  'async.failedTitle': 'Не открылось',
  'async.failedBody': '{message}. Обновите страницу или проверьте ссылку.',
  'async.somethingWrong': 'Что-то пошло не так',

  'notFound.title': 'Такой страницы нет',
  'notFound.body': 'Проверьте ссылку.',

  // ─────────────────────────────────────────────────────────────── home
  'landing.title': 'Турнир по паделу прямо в чате',
  'landing.lede':
    'Добавьте бота в Telegram-чат вашей компании. Он составит пары на каждый раунд, посчитает очки и покажет, кто впереди. Бесплатно и без регистрации.',
  'landing.start': 'Как начать',
  'landing.step1': 'Добавьте бота в чат, где вы договариваетесь об игре.',
  'landing.step2': 'Напишите, кто играет:',
  'landing.step2Command': '/add Аня, Боря, Вика, Гена',
  'landing.step3':
    'Нажмите «Новый турнир» и выберите формат: американо или мексикано. После каждого матча вносите счёт, таблица обновится сама.',
  'landing.guide': 'Чем отличаются форматы и как считаются очки',
  'landing.web': 'Без Telegram',
  'landing.webBody':
    'Введите имена и начните сразу, вход не нужен. Если играете постоянной компанией, войдите по почте: сайт будет хранить состав, прошлые турниры и статистику.',
  'landing.webSignIn': 'Войти по почте',
  'landing.orHere': 'Чата нет под рукой?',
  'landing.play': 'Проведите турнир прямо на сайте, без входа',
  'landing.resume': 'Вернуться к вашему турниру',
  'landing.webPlay': 'Ввести имена и начать',
  'play.title': 'Турнир без регистрации',
  'play.lede':
    'Введите имена, и сайт сразу составит пары на каждый раунд. Счёт и таблица будут на этой же странице.',
  'play.placeholder': 'Аня\nБоря\nВика\nГена',
  'play.counts': 'Каждое имя с новой строки или через запятую. Нужно 4, 8, 12, 16… игроков',
  'play.repeated': 'Имя «{name}» встречается дважды. Добавьте букву фамилии',
  'play.tooMany': 'В американо до {max} игроков. Для большего числа выберите мексикано',
  'play.tooManyAtAll': 'Здесь до {max} игроков',
  'play.long': 'Слишком длинное имя: {name}',
  'play.go': 'Составить пары',
  'guest.share': 'Отправьте игрокам ссылку',
  'guest.shareResult': 'Поделитесь результатом',
  'guest.link': 'Ссылка на турнир',
  'guest.onlyHere':
    'По ней видно пары и таблицу. Менять счёт можно только в этом браузере. Чтобы вести турнир и с других устройств,',
  'guest.keepResult': 'Чтобы турнир сохранился у вас и не потерялся вместе с этим браузером,',
  'guest.signIn': 'войдите по почте в этом же браузере',
  'guest.again': 'Сыграть ещё раз тем же составом',
  'growth.guestStarted': 'Турниров без входа, всего',
  'growth.guestFinished': 'Из них доиграно',
  'guide.whoGuest':
    'Турнир, начатый на сайте без входа, ведёт только тот браузер, в котором его начали: счёт, пересдача и завершение доступны в нём 30 дней, если не пропадать дольше чем на две недели. Остальные по ссылке видят пары и таблицу. Войдите в том же браузере, и турнир перейдёт в ваш аккаунт.',

  'bot.addToChat': 'Добавить бота в чат',
  'bot.open': 'Открыть {handle}',

  'demo.title': 'Вот весь турнир на четверых',
  'demo.body':
    'Американо: каждый по разу играет в паре с каждым. Очки пары получает каждый из двоих, побеждает тот, кто набрал больше.',
  'demo.round': 'Раунд {round}',
  'demo.after': 'Таблица после раунда {round}',
  'demo.player1': 'Аня',
  'demo.player2': 'Боря',
  'demo.player3': 'Вика',
  'demo.player4': 'Гена',

  'home.yourGroups': 'Ваши группы',
  'home.noGroups': 'Пока ни одной. Заведите свою — вы станете её владельцем.',
  'home.newGroup': 'Новая группа',
  'home.newGroupPlaceholder': 'Вторничный падел',
  'home.create': 'Завести',
  'home.creating': 'Заводим…',
  'home.createFailed': 'Не создалась',

  // ─────────────────────────────────────────────────────────────── signing in
  'signIn.eyebrow': 'Вход',
  'signIn.title': 'Ссылка вместо пароля',
  'signIn.body': 'Оставьте адрес — пришлём ссылку, по которой вы окажетесь внутри. Пароля здесь нет.',
  'signIn.emailLabel': 'Почта',
  'signIn.send': 'Прислать ссылку',
  'signIn.sending': 'Отправляем…',
  'signIn.failed': 'Не отправилось',
  'signIn.telegram':
    'Играете через бота? Не входите по почте: это будет отдельный аккаунт без ваших турниров. Напишите /login боту в личку, он пришлёт ссылку для входа.',
  'signIn.checkMail': 'Проверьте почту',
  'signIn.sentTo': 'Отправили ссылку на {email}. Она действует пятнадцать минут и срабатывает один раз.',

  'enter.noToken': 'В ссылке нет токена',
  'enter.failed': 'Ссылка не сработала',
  'enter.title': 'Не вошли',
  'enter.askNew': 'Запросите новую ссылку',

  // ─────────────────────────────────────────────────────────────── profile
  'profile.eyebrow': 'Вы вошли как',
  'profile.unnamed': 'Без имени',
  'profile.waysIn': 'Способ входа',
  'profile.emailOnly':
    'Играете через бота? Турниры из Telegram привязаны к другому аккаунту. Чтобы их увидеть, выйдите, напишите /login боту в личку и откройте ссылку из ответа.',
  'profile.playsAs': 'Вы в группах',
  'profile.playsAsNobody':
    'Ни одно имя в составах пока не привязано к вам. Попросите владельца группы прислать приглашение, и ваши матчи появятся здесь.',
  'profile.signedOut': 'Вы не вошли',
  'profile.signedOutBody': 'После входа здесь будет видно, под каким именем вас знает сайт.',

  // ─────────────────────────────────────────────────────────────── invitation
  'invite.notFound': 'Приглашение не найдено',
  'invite.eyebrow': 'Приглашение',
  'invite.youAre': 'Вы — {name}',
  'invite.body': 'Приняв, вы получите свою историю матчей и сможете вносить счёт в своих играх.',
  'invite.accept': 'Играть как {name}',
  'invite.accepting': 'Принимаем…',
  'invite.signInFirst': 'Чтобы приглашение осталось за вами, сначала войдите.',
  'invite.signInAndContinue': 'Войти и продолжить',
  'invite.failed': 'Не получилось',

  // ─────────────────────────────────────────────────────────────── group
  'group.nowPlaying': 'Сейчас идёт {format} — раунд {round} из {total}',
  'group.nobodyPlaying': 'Сейчас никто не играет',
  'group.toTournament': 'К турниру',
  'group.assemble': 'Собрать турнир',
  'group.archive': 'Прошедшие турниры',
  'group.noneYet': 'Пока ни одного',
  'group.assembleFirst': 'Соберите первый — он появится здесь.',
  'group.someoneWill': 'Как только кто-нибудь соберёт турнир, он появится здесь.',
  'group.playedOf': 'сыграно {played} из {total}',
  'group.winner': 'победитель',

  // ─────────────────────────────────────────────────────────────── player
  'player.eyebrow': 'Игрок',
  'player.summary': 'Сводка',
  'player.tournaments': 'Турниров',
  'player.matches': 'Матчей',
  'player.wins': 'Побед',
  'player.pointsPerMatch': 'Очков за матч',
  'player.bestRank': 'Лучшее место',
  'player.podiums': 'Призовых',
  'player.history': 'Турниры',
  'player.neverPlayed': 'Ещё не играл',
  'player.neverPlayedBody': 'Сыграйте турнир — он появится здесь.',

  // ─────────────────────────────────────────────────────────────── tournament
  'tournament.finished': 'Завершён',
  'tournament.live': 'Идёт сейчас',
  'tournament.matchTo': 'матч до {points}',
  'tournament.nextRound': 'Следующий раунд',
  'tournament.reroll': 'Пересдать',
  'tournament.finish': 'Завершить',
  'tournament.actionFailed': 'Не получилось',

  // ─────────────────────────────────────────────────────────────── drawing one
  'draw.title': 'Собрать турнир',
  'draw.pickWho': 'Отметьте, кто играет',
  'draw.whoPlays': 'Кто играет',
  'draw.needMultiple': 'нужно 4, 8, 12, 16…',
  'draw.rules': 'Правила',
  'draw.format': 'Формат',
  'draw.americanoHint': 'каждый с каждым в паре',
  'draw.mexicanoHint': 'пары по таблице',
  'draw.matchTo': 'Матч до',
  'draw.pairs': 'Пары',
  'draw.crossover': 'Крест',
  'draw.crossoverHint': '1+4 против 2+3',
  'draw.split': 'Через одного',
  'draw.splitHint': '1+3 против 2+4',
  'draw.topHeavy': 'По силе',
  'draw.topHeavyHint': '1+2 против 3+4',
  'draw.rounds': 'Раундов',
  'draw.go': 'Жеребьёвка',
  'draw.going': 'Жеребьёвка…',
  'draw.failed': 'Не собралось',

  // ─────────────────────────────────────────────────────────────── roster
  'roster.title': 'Состав',
  'roster.rename': 'переименовать',
  'nav.admin': 'Админка',
  'admin.eyebrow': 'ТОЛЬКО ДЛЯ АДМИНИСТРАТОРОВ',
  'admin.title': 'Управление',
  'admin.notYou': 'Этот раздел доступен только администраторам. Если это ошибка — проверьте, тем ли способом вы вошли: вход по почте и вход из бота создают разные аккаунты.',
  'admin.overview': 'Сводка',
  'admin.growth': 'Рост',
  'admin.feedback': 'Отзывы',
  'growth.newGroups7d': 'Новых групп за 7 дней',
  'growth.newGroups30d': 'Новых групп за 30 дней',
  'growth.activeGroups': 'Активных групп (турнир за 14 дней)',
  'growth.tournaments7d': 'Турниров начато за 7 дней',
  'growth.finished7d': 'Турниров доиграно за 7 дней',
  'growth.funnel': 'Воронка',
  'growth.groups': 'Групп всего',
  'growth.activated': 'Доиграли хотя бы один турнир',
  'growth.returned': 'Вернулись за вторым в течение 21 дня',
  'growth.returnedNote': 'Считаются группы, чей первый турнир был не меньше 21 дня назад: {cohort}',
  'growth.weeks': 'По неделям',
  'growth.week': 'Неделя с',
  'growth.weekGroups': 'Новые группы',
  'growth.weekTournaments': 'Начато',
  'growth.weekFinished': 'Доиграно',
  'growth.sources': 'Откуда пришли',
  'growth.source': 'Источник',
  'growth.noSource': 'Неизвестно',
  'growth.from.site': 'Наш сайт',
  'growth.from.podium': 'Карточка победителей в чате',
  'growth.from.results': 'Итоговая таблица в чате',
  'growth.from.guest': 'Сайт, без входа',
  'growth.sourceGroups': 'Групп',
  'growth.sourceActivated': 'Доиграли турнир',
  'growth.sourceHint': 'По какой ссылке или кнопке группы нашли Padel Tour',
  'feedback.empty': 'Пока никто ничего не написал',
  'feedback.anonymous': 'аноним',
  'feedback.open': 'Написать нам: идея, ошибка, чего не хватает',
  'feedback.label': 'Сообщение',
  'feedback.placeholder': 'Например: хочу формат King of the Court',
  'feedback.contact': 'Как с вами связаться (необязательно)',
  'feedback.contactPlaceholder': 'Почта или @ник в Telegram',
  'feedback.send': 'Отправить',
  'feedback.sending': 'Отправляем…',
  'feedback.cancel': 'Отмена',
  'feedback.thanks': 'Спасибо! Сообщение получено.',
  'admin.people': 'Люди',
  'admin.groups': 'Группы',
  'admin.tournaments': 'Турниры',
  'admin.data': 'Таблицы',
  'admin.accounts': 'Аккаунты',
  'admin.groupsCount': 'Группы',
  'admin.playersCount': 'Игроки',
  'admin.tournamentsCount': 'Турниры',
  'admin.health': 'Состояние',
  'admin.noName': 'Без имени',
  'admin.noWayIn': 'Нет способов входа',
  'admin.noPlayers': 'Нет ни в одном списке игроков',
  'admin.lastSeen': 'Последний раз',
  'admin.never': 'никогда',
  'admin.badge': 'админ',
  'admin.detach': 'отвязать',
  'admin.nameLabel': 'Как зовут',
  'admin.save': 'Сохранить',
  'admin.mergeInto': 'присоединить к…',
  'admin.merge': 'присоединить',
  'admin.nothingToMove': 'ничего, кроме способа входа',
  'admin.confirmMerge': 'Присоединить эту запись к выбранной? Переедет — {rows}. Эта запись будет удалена, отменить нельзя.',
  'admin.delete': 'удалить',
  'admin.confirmDelete': 'Удалить «{name}»? Вместе с ней исчезнут игроки: {players} и турниры: {tournaments}. Это необратимо.',
  'admin.confirmDetach': 'Отвязать {name} от этого аккаунта?',
  'admin.deleted': 'Удалено: «{name}», игроков {players}, турниров {tournaments}.',
  'admin.withheld': 'Не показываются: {columns}',
  'admin.showing': 'Показано {shown} из {total}',
  'nav.guide': 'Руководство',
  'guide.title': 'Как это работает',
  'guide.lede': 'Padel Tour раскладывает турнир за вас: кто с кем играет каждый раунд, сколько у кого очков и кто в итоге выиграл. Вам остаётся играть и вводить счёт.',
  'guide.flow': 'Как проходит турнир',
  'guide.flow1': 'Соберите состав. В чате — командой /add, на сайте — в разделе группы. Игрок это просто имя; аккаунт ему не нужен.',
  'guide.flow2':
    'Начните турнир. Выберите, кто сегодня играет, формат и до скольки очков идёт матч. Игроков должно быть кратно четырём; в американо — не больше 24.',
  'guide.flow3': 'Играйте раунд. Бот и сайт показывают корты: кто с кем и против кого. Матч идёт до фиксированной суммы очков.',
  'guide.flow4':
    'Введите счёт. Таблица и график пересчитываются сразу. Ошиблись — исправьте счёт на сайте, на странице турнира.',
  'guide.formats': 'Американо и мексикано',
  'guide.americano': 'Американо — расписание известно заранее. Каждый играет в паре с каждым ровно один раз, и против каждого ровно дважды. Восемь человек — семь раундов. Формат про то, чтобы все поиграли со всеми.',
  'guide.mexicano': 'Мексикано — пары на следующий раунд составляет таблица. Первый раунд случайный, дальше лидеры играют с лидерами. Формат про то, чтобы игра оставалась ровной: чем лучше вы идёте, тем сложнее соперники. Число раундов выбираете вы.',
  'guide.moreAmericano': 'Американо подробнее: сколько раундов и кортов',
  'guide.moreMexicano': 'Мексикано подробнее: как составляются пары',
  'guide.scoring': 'Как считаются очки',
  'guide.scoringBody': 'Матч идёт до фиксированной суммы — обычно 24. Каждый игрок забирает себе счёт своей пары: 14:10 означает по 14 очков обоим победителям и по 10 обоим проигравшим. Поэтому в таблице выигрывает не тот, кто чаще побеждал, а тот, кто набрал больше — разгромная победа стоит дороже вымученной.',
  'guide.tieBreak':
    'При равенстве очков сравнивается число побед, затем личные встречи. Если и это не разводит — жеребьёвка, зафиксированная в начале турнира. Порядок всегда однозначен, иначе мексикано не смог бы составить следующий раунд.',
  'guide.who': 'Кто что может',
  'guide.whoOwner':
    'Владелец группы держит состав: добавляет и переименовывает игроков, рассылает приглашения. В группе, созданной из чата, это делает тот, кто начал последний турнир. Пока турниров не было, состав может набрать любой участник чата.',
  'guide.whoOrganiser':
    'Организатор турнира — тот, кто его начал. Он может пересдать сетку до первого результата, добавить раунд в мексикано и завершить турнир. То же может владелец группы.',
  'guide.whoPlayer':
    'Счёт вводит любой из четверых, кто играл на этом корте, или организатор. Пока игрок не принял приглашение, бот не знает, кто он, и принимает счёт от любого в чате.',
  'guide.whoAway':
    'В чате начавший турнир может открыть состав для всех: раздел «Состав», кнопка внизу. Если он пропал и турнир остался незавершённым, через 12 часов после начала его может завершить любой участник чата.',
  'guide.invites': 'Приглашения',
  'guide.invitesBody': 'Игрок в составе — это имя, которое кто-то напечатал. Оно копит историю, но никому не принадлежит. Приглашение связывает имя с человеком: тот, кто откроет ссылку, станет этим игроком, и статистика станет его. Ссылка одноразовая и живёт семь дней.',
  'guide.data': 'Данные',
  'guide.dataBody':
    'Мы храним имена игроков, которые вы вводите, результаты турниров, сообщения из формы отзыва и то, чем вы входите: telegram-id с именем или адрес почты. Рекламы здесь нет, данные мы не продаём. Турнир видно любому, у кого есть ссылка на него. Состав группы, созданной на сайте, видят только её участники.',
  'guide.dataContact':
    'Вопрос или просьба удалить данные — напишите через форму внизу страницы или боту командой /feedback. Оставьте контакт, чтобы мы могли ответить.',
  'archive.yourPlace': 'ваше место',
  'home.yourTournaments': 'Ваши турниры',
  'home.noTournaments': 'Пока ничего. Турниры появятся здесь, когда вы сыграете — или когда владелец группы привяжет к вам игрока.',
  'roster.claimed': 'привязан',
  'roster.copy': 'Копировать',
  'roster.copied': 'Скопировано',
  'roster.inviteExplain': 'Ссылка для {name}. Отправьте её — тот, кто откроет, станет этим игроком, и вся его статистика будет его.',
  'roster.inviteTerms': 'Сработает один раз и действует 7 дней.',
  'roster.invite': 'пригласить',
  'roster.remove': 'убрать',
  'roster.cancel': 'отмена',
  'roster.ok': 'ОК',
  'roster.newNameFor': 'Новое имя для {name}',
  'roster.inviteLinkFor': 'Ссылка-приглашение для {name}',
  'roster.addPlayer': 'Добавить игрока',
  'roster.addPlaceholder': 'Аня',
  'roster.add': 'Добавить',
  'roster.adding': 'Добавляем…',
  'roster.renameFailed': 'Не переименовался',
  'roster.removeFailed': 'Не убрался',
  'roster.inviteFailed': 'Не выписалось',
  'roster.addFailed': 'Не добавился',

  // ─────────────────────────────────────────────────────────────── court
  'court.number': 'Корт {court}',
  'court.live': 'Идёт',
  'court.roundOf': 'раунд из {total}',
  'court.roundDone': 'доигран',
  'court.fixScore': 'исправить счёт',
  'court.prevRound': 'Предыдущий раунд',
  'court.nextRound': 'Следующий раунд',
  'court.pointsFor': 'Очки пары {pair}',
  'court.ok': 'ОК',
  'court.scoreFailed': 'Не записалось',

  // ─────────────────────────────────────────────────────────────── figures
  'podium.title': 'Пьедестал',
  'podium.points': '{points} очков',
  'standings.title': 'Таблица',
  'standings.place': 'Место',
  'standings.player': 'Игрок',
  'standings.matches': 'Матчи',
  'standings.wins': 'Победы',
  'standings.points': 'Очки',
  'standings.diff': 'Разница',

  'climb.title': 'Ход турнира',
  'climb.subtitle': 'места по раундам',
  'climb.aria': 'Места по раундам. Лидирует {name}.',

  'format.americano': 'Американо',
  'format.mexicano': 'Мексикано',

  'api.requestFailed': 'Запрос не прошёл ({status})',
  'api.empty': 'Пусто',

  // ─────────────────────────────────────────────────────────────── counting
  'company.title': 'С кем и против кого',
  'company.partners': 'В паре с',
  'company.opponents': 'Против',
  'count.matches.one': 'матч',
  'count.matches.few': 'матча',
  'count.matches.many': 'матчей',
  'count.matches.other': 'матча',
  'count.players.one': 'игрок',
  'count.players.few': 'игрока',
  'count.players.many': 'игроков',
  'count.players.other': 'игрока',
  'count.rounds.one': 'раунд',
  'count.rounds.few': 'раунда',
  'count.rounds.many': 'раундов',
  'count.rounds.other': 'раунда',
  'count.courts.one': 'корт',
  'count.courts.few': 'корта',
  'count.courts.many': 'кортов',
  'count.courts.other': 'корта',

  // ─────────────────────────────────────────── refusals, keyed by the server's code
  'error.not_signed_in': 'Нужно войти',
  'error.forbidden': 'Так нельзя',
  'error.not_a_member': 'Вы не состоите в этой группе',
  'error.not_the_owner': 'Это может сделать только владелец группы, а в группе из чата — тот, кто начал последний турнир',
  'error.not_the_organiser': 'Это может сделать только тот, кто начал турнир',
  'error.finish_too_soon': 'Завершить турнир может тот, кто его начал, а через 12 часов после начала — любой в чате',
  'error.not_on_this_court': 'Счёт вносит тот, кто играл этот матч, или организатор',
  'error.group_not_found': 'Такой группы нет',
  'error.player_not_found': 'Такого игрока нет',
  'error.tournament_not_found': 'Такого турнира нет',
  'error.duplicate_group_name': 'Группа с таким названием уже есть',
  'error.duplicate_player_name': 'Такое имя в группе уже занято',
  'error.player_not_in_group': 'Этот игрок из другой группы',
  'error.inactive_player': 'Этот игрок больше не в составе',
  'error.active_tournament_exists': 'В этой группе уже идёт турнир — сначала завершите его',
  'error.invalid_token': 'Ссылка недействительна — запросите новую',
  'error.token_expired': 'Ссылка устарела — запросите новую',
  'error.too_many_requests': 'Письмо уже отправлено — проверьте почту',
  'error.too_much_feedback': 'Слишком много сообщений за час — попробуйте позже',
  'error.too_many_starts':
    'Слишком много новых турниров за час. Попробуйте позже или проведите турнир через бота в Telegram',
  'error.invite_not_found': 'Приглашение не найдено',
  'error.invite_used': 'Приглашение уже использовано',
  'error.player_already_claimed': '{name} уже занят(а)',
  'error.already_playing_here': 'В этой группе вы уже {name}',
  'error.no_active_tournament': 'Сейчас нет активного турнира',
  'error.no_tournaments_yet': 'Турниров ещё не было',
  'error.unidentified_caller': 'Не вижу, от кого сообщение',
  'error.invalid_config': 'Такие настройки не сходятся',
  'error.invalid_player_count': 'Игроков должно быть кратно четырём',
  'error.unsupported_player_count': 'Для такого числа игроков расписания пока нет',
  'error.duplicate_player': 'Один и тот же игрок дважды в составе',
  'error.table_not_found': 'Такой таблицы нет',
  'error.unknown_match': 'Такого матча нет',
  'error.invalid_score': 'Счёт не сходится с матчем',
  'error.result_already_recorded': 'Счёт уже записан — исправьте его',
  'error.round_incomplete': 'В этом раунде сыграно не всё',
  'error.reroll_too_late': 'Пересдавать можно только до первого результата',
  'error.tournament_finished': 'Турнир уже завершён',
  'error.no_more_rounds': 'Раунды кончились',
  'error.wrong_format': 'Так в этом формате нельзя',
} as const

export type Key = keyof typeof ru

/**
 * The same keys in English. Typed against `ru`, so leaving one out does not compile.
 *
 * The `count.*.few` and `count.*.many` entries are unused here — English has two plural
 * categories, not four — but they are filled rather than skipped, because the alternative
 * is making the type partial, and a partial type is how a missing phrase becomes a blank.
 */
export const en: Record<Key, string> = {
  'nav.signIn': 'Sign in',
  'nav.signOut': 'Sign out',
  'nav.profile': 'Profile',
  'nav.home': '← Home',
  'nav.toGroup': '← Back to group',
  'nav.language': 'Language',

  'async.loading': 'Loading',
  'async.failedTitle': 'Did not open',
  'async.failedBody': '{message}. Reload the page, or check the link.',
  'async.somethingWrong': 'Something went wrong',

  'notFound.title': 'No such page',
  'notFound.body': 'Check the link.',

  'landing.title': 'Run a padel tournament in your chat',
  'landing.lede':
    'Add the bot to your group chat in Telegram. It draws the pairs for every round, counts the points and shows who is ahead. Free, with no sign-up.',
  'landing.start': 'How to start',
  'landing.step1': 'Add the bot to the chat where you arrange your games.',
  'landing.step2': 'Say who is playing:',
  'landing.step2Command': '/add Anna, Bob, Kate, Dan',
  'landing.step3':
    'Press “New tournament” and choose a format: Americano or Mexicano. Enter the score after each match and the table updates itself.',
  'landing.guide': 'How the formats differ and how points work',
  'landing.web': 'Without Telegram',
  'landing.webBody':
    'Type the names and start at once, with no sign-in. If the same people play every week, sign in by email and the site keeps the roster, past tournaments and statistics.',
  'landing.webSignIn': 'Sign in by email',
  'landing.orHere': 'No chat at hand?',
  'landing.play': 'Run a tournament right here, without signing in',
  'landing.resume': 'Back to your tournament',
  'landing.webPlay': 'Type the names and start',
  'play.title': 'A tournament without signing up',
  'play.lede':
    'Type the names and the site draws the pairs for every round. Scores and the table live on the same page.',
  'play.placeholder': 'Anna\nBob\nKate\nDan',
  'play.counts': 'One name per line, or separated by commas. It takes 4, 8, 12, 16… players',
  'play.repeated': '“{name}” is there twice. Add a letter of the surname',
  'play.tooMany': 'An Americano takes up to {max} players. Choose Mexicano for more',
  'play.tooManyAtAll': 'Up to {max} players here',
  'play.long': 'That name is too long: {name}',
  'play.go': 'Draw the pairs',
  'guest.share': 'Send the players a link',
  'guest.shareResult': 'Share the result',
  'guest.link': 'Link to the tournament',
  'guest.onlyHere':
    'It shows the pairs and the table. Scores can only be changed in this browser. To run the tournament from other devices too,',
  'guest.keepResult': 'To keep this tournament rather than lose it with this browser,',
  'guest.signIn': 'sign in by email from this same browser',
  'guest.again': 'Play again with the same people',
  'growth.guestStarted': 'Tournaments without sign-in, total',
  'growth.guestFinished': 'Of those, played out',
  'guide.whoGuest':
    'A tournament started on the site without signing in is run only by the browser it was started in: scoring, redrawing and finishing work there for 30 days, as long as you do not stay away for more than two weeks. Everybody else sees the pairs and the table by the link. Sign in from the same browser and the tournament moves to your account.',

  'bot.addToChat': 'Add the bot to a chat',
  'bot.open': 'Open {handle}',

  'demo.title': 'A whole tournament for four',
  'demo.body':
    'Americano: everybody partners everybody once. Both players take their pair’s points, and whoever collects most wins.',
  'demo.round': 'Round {round}',
  'demo.after': 'Table after round {round}',
  'demo.player1': 'Anna',
  'demo.player2': 'Bob',
  'demo.player3': 'Kate',
  'demo.player4': 'Dan',

  'home.yourGroups': 'Your groups',
  'home.noGroups': 'None yet. Start one — you will own it.',
  'home.newGroup': 'New group',
  'home.newGroupPlaceholder': 'Tuesday padel',
  'home.create': 'Create',
  'home.creating': 'Creating…',
  'home.createFailed': 'Could not create it',

  'signIn.eyebrow': 'Sign in',
  'signIn.title': 'A link instead of a password',
  'signIn.body': 'Leave your address and we will send a link that takes you in. There is no password here.',
  'signIn.emailLabel': 'Email',
  'signIn.send': 'Send the link',
  'signIn.sending': 'Sending…',
  'signIn.failed': 'Could not send it',
  'signIn.telegram':
    'Playing through the bot? Do not sign in by email: that makes a separate account without your tournaments. Send /login to the bot in private and it will reply with a sign-in link.',
  'signIn.checkMail': 'Check your inbox',
  'signIn.sentTo': 'A link is on its way to {email}. It lasts fifteen minutes and works once.',

  'enter.noToken': 'The link carries no token',
  'enter.failed': 'The link did not work',
  'enter.title': 'Not signed in',
  'enter.askNew': 'Ask for a new link',

  // ─────────────────────────────────────────────────────────────── profile
  'profile.eyebrow': 'Signed in as',
  'profile.unnamed': 'No name yet',
  'profile.waysIn': 'How you sign in',
  'profile.emailOnly':
    'Playing through the bot? Tournaments from Telegram belong to a different account. To see them, sign out, send /login to the bot in private and open the link it replies with.',
  'profile.playsAs': 'You in your groups',
  'profile.playsAsNobody':
    'No name on any roster is yours yet. Ask the group owner for an invitation and your matches will show up here.',
  'profile.signedOut': 'You are not signed in',
  'profile.signedOutBody': 'Once you sign in, this page shows the name the site knows you by.',

  'invite.notFound': 'No such invitation',
  'invite.eyebrow': 'Invitation',
  'invite.youAre': 'You are {name}',
  'invite.body': 'Accept and you get your own match history, and can enter scores for your games.',
  'invite.accept': 'Play as {name}',
  'invite.accepting': 'Accepting…',
  'invite.signInFirst': 'Sign in first, so the invitation stays yours.',
  'invite.signInAndContinue': 'Sign in and continue',
  'invite.failed': 'That did not work',

  'group.nowPlaying': '{format} in progress — round {round} of {total}',
  'group.nobodyPlaying': 'Nobody is playing right now',
  'group.toTournament': 'Go to the tournament',
  'group.assemble': 'Start a tournament',
  'group.archive': 'Past tournaments',
  'group.noneYet': 'None yet',
  'group.assembleFirst': 'Start the first one — it will show up here.',
  'group.someoneWill': 'As soon as somebody starts a tournament, it will show up here.',
  'group.playedOf': '{played} of {total} played',
  'group.winner': 'winner',

  'player.eyebrow': 'Player',
  'player.summary': 'Summary',
  'player.tournaments': 'Tournaments',
  'player.matches': 'Matches',
  'player.wins': 'Wins',
  'player.pointsPerMatch': 'Points per match',
  'player.bestRank': 'Best finish',
  'player.podiums': 'Podiums',
  'player.history': 'Tournaments',
  'player.neverPlayed': 'Has not played yet',
  'player.neverPlayedBody': 'Play a tournament — it will show up here.',

  'tournament.finished': 'Finished',
  'tournament.live': 'In progress',
  'tournament.matchTo': 'to {points}',
  'tournament.nextRound': 'Next round',
  'tournament.reroll': 'Redraw',
  'tournament.finish': 'Finish',
  'tournament.actionFailed': 'That did not work',

  'draw.title': 'Start a tournament',
  'draw.pickWho': 'Tick who is playing',
  'draw.whoPlays': 'Who is playing',
  'draw.needMultiple': 'needs 4, 8, 12, 16…',
  'draw.rules': 'Rules',
  'draw.format': 'Format',
  'draw.americanoHint': 'everyone partners everyone',
  'draw.mexicanoHint': 'pairs from the table',
  'draw.matchTo': 'Match to',
  'draw.pairs': 'Pairs',
  'draw.crossover': 'Crossover',
  'draw.crossoverHint': '1+4 vs 2+3',
  'draw.split': 'Split',
  'draw.splitHint': '1+3 vs 2+4',
  'draw.topHeavy': 'Top-heavy',
  'draw.topHeavyHint': '1+2 vs 3+4',
  'draw.rounds': 'Rounds',
  'draw.go': 'Draw',
  'draw.going': 'Drawing…',
  'draw.failed': 'Could not draw it',

  'roster.title': 'Roster',
  'roster.rename': 'rename',
  'nav.admin': 'Admin',
  'admin.eyebrow': 'ADMINISTRATORS ONLY',
  'admin.title': 'Administration',
  'admin.notYou': 'This section is for administrators. If that seems wrong, check which door you came in by: email and the bot create different accounts.',
  'admin.overview': 'Overview',
  'admin.growth': 'Growth',
  'admin.feedback': 'Feedback',
  'growth.newGroups7d': 'New groups, 7 days',
  'growth.newGroups30d': 'New groups, 30 days',
  'growth.activeGroups': 'Active groups (tournament in 14 days)',
  'growth.tournaments7d': 'Tournaments started, 7 days',
  'growth.finished7d': 'Tournaments finished, 7 days',
  'growth.funnel': 'Funnel',
  'growth.groups': 'Groups in total',
  'growth.activated': 'Finished at least one tournament',
  'growth.returned': 'Came back for a second within 21 days',
  'growth.returnedNote': 'Counting groups whose first tournament is at least 21 days old: {cohort}',
  'growth.weeks': 'By week',
  'growth.week': 'Week of',
  'growth.weekGroups': 'New groups',
  'growth.weekTournaments': 'Started',
  'growth.weekFinished': 'Finished',
  'growth.sources': 'Where they came from',
  'growth.source': 'Source',
  'growth.noSource': 'Unknown',
  'growth.from.site': 'Our website',
  'growth.from.podium': 'Winners card in a chat',
  'growth.from.results': 'Final table in a chat',
  'growth.from.guest': 'Website, without sign-in',
  'growth.sourceGroups': 'Groups',
  'growth.sourceActivated': 'Finished a tournament',
  'growth.sourceHint': 'Which link or button brought each group to Padel Tour',
  'feedback.empty': 'Nobody has written anything yet',
  'feedback.anonymous': 'anonymous',
  'feedback.open': 'Write to us: an idea, a bug, something missing',
  'feedback.label': 'Message',
  'feedback.placeholder': 'For example: I want a King of the Court format',
  'feedback.contact': 'How to reach you (optional)',
  'feedback.contactPlaceholder': 'Email or Telegram @handle',
  'feedback.send': 'Send',
  'feedback.sending': 'Sending…',
  'feedback.cancel': 'Cancel',
  'feedback.thanks': 'Thank you! Message received.',
  'admin.people': 'People',
  'admin.groups': 'Groups',
  'admin.tournaments': 'Tournaments',
  'admin.data': 'Tables',
  'admin.accounts': 'Accounts',
  'admin.groupsCount': 'Groups',
  'admin.playersCount': 'Players',
  'admin.tournamentsCount': 'Tournaments',
  'admin.health': 'Health',
  'admin.noName': 'No name',
  'admin.noWayIn': 'No way in',
  'admin.noPlayers': 'Not on any roster',
  'admin.lastSeen': 'Last seen',
  'admin.never': 'never',
  'admin.badge': 'admin',
  'admin.detach': 'detach',
  'admin.nameLabel': 'Name',
  'admin.save': 'Save',
  'admin.mergeInto': 'merge into…',
  'admin.merge': 'merge',
  'admin.nothingToMove': 'nothing but the way in',
  'admin.confirmMerge': 'Merge this account into the chosen one? Moving: {rows}. This account is deleted, and there is no undo.',
  'admin.delete': 'delete',
  'admin.confirmDelete': 'Delete "{name}"? It takes {players} players and {tournaments} tournaments with it. There is no undo.',
  'admin.confirmDetach': 'Detach {name} from this account?',
  'admin.deleted': 'Deleted "{name}": {players} players, {tournaments} tournaments.',
  'admin.withheld': 'Withheld: {columns}',
  'admin.showing': 'Showing {shown} of {total}',
  'nav.guide': 'Guide',
  'guide.title': 'How it works',
  'guide.lede': 'Padel Tour lays the tournament out for you: who partners whom each round, where everybody stands, and who won. You play and enter the scores.',
  'guide.flow': 'How a tournament runs',
  'guide.flow1': 'Build the roster. In a chat with /add, on the site in the group. A player is just a name; it needs no account.',
  'guide.flow2':
    'Start a tournament. Pick who is playing today, the format, and what a match runs to. The number of players has to be a multiple of four, and at most 24 in an Americano.',
  'guide.flow3': 'Play a round. The bot and the site show the courts: who is with whom and against whom. A match runs to a fixed total.',
  'guide.flow4':
    'Enter the score. The table and the chart recompute at once. Got it wrong? Correct it on the site, on the tournament page.',
  'guide.formats': 'Americano and Mexicano',
  'guide.americano': 'Americano — the schedule is known in advance. Everybody partners everybody exactly once, and faces everybody exactly twice. Eight players, seven rounds. The format is about everyone playing with everyone.',
  'guide.mexicano': 'Mexicano — the table draws the next round. The first is random; after that leaders play leaders. The format is about keeping the game level: the better you do, the harder your opponents. You choose how many rounds.',
  'guide.moreAmericano': 'More on Americano: how many rounds and courts',
  'guide.moreMexicano': 'More on Mexicano: how the pairs are drawn',
  'guide.scoring': 'How points work',
  'guide.scoringBody': 'A match runs to a fixed total — usually 24. Each player takes their pair\u2019s score: 14:10 means 14 points each to the winners and 10 each to the losers. So the table is won by whoever scored most, not by whoever won most — a thrashing is worth more than a squeaker.',
  'guide.tieBreak':
    'Level on points, the tie-break compares wins, then the head-to-head. If that still does not separate them, the draw order fixed at the start does. The order is always total, or Mexicano could not draw its next round.',
  'guide.who': 'Who can do what',
  'guide.whoOwner':
    'The group owner keeps the roster: adds and renames players, hands out invitations. In a group made from a chat that is whoever started the latest tournament. Until the first one, anybody in the chat may put the roster together.',
  'guide.whoOrganiser':
    'The tournament organiser is whoever started it. They can redraw before the first result, add a round to a Mexicano, and finish it. So can the group owner.',
  'guide.whoPlayer':
    'Any of the four who played a court may enter its score, and so may the organiser. Until a player accepts an invitation the bot cannot tell who they are, and takes a score from anybody in the chat.',
  'guide.whoAway':
    'In a chat, whoever started the tournament can open the roster to everybody: the Players screen, the button at the bottom. If they are gone and the tournament was left running, anybody in the chat can end it 12 hours after the start.',
  'guide.invites': 'Invitations',
  'guide.invitesBody': 'A player on the roster is a name somebody typed. It carries the history and belongs to nobody. An invitation binds the name to a person: whoever opens the link becomes that player, and the record becomes theirs. The link works once and lasts seven days.',
  'guide.data': 'Data',
  'guide.dataBody':
    'We keep the player names you type, tournament results, messages sent through the feedback form, and the way you sign in: a Telegram id with its name, or an email address. There are no ads and we do not sell data. A tournament is visible to anybody holding its link. The roster of a group made on the site is visible only to its members.',
  'guide.dataContact':
    'A question, or a request to delete your data? Use the form at the bottom of this page, or send the bot /feedback. Leave a contact so that we can answer.',
  'archive.yourPlace': 'your place',
  'home.yourTournaments': 'Your tournaments',
  'home.noTournaments': 'Nothing yet. Tournaments appear here once you play — or once a group owner attaches a player to you.',
  'roster.claimed': 'claimed',
  'roster.copy': 'Copy',
  'roster.copied': 'Copied',
  'roster.inviteExplain': 'A link for {name}. Send it — whoever opens it becomes this player, and the history becomes theirs.',
  'roster.inviteTerms': 'Works once, and lasts seven days.',
  'roster.invite': 'invite',
  'roster.remove': 'remove',
  'roster.cancel': 'cancel',
  'roster.ok': 'OK',
  'roster.newNameFor': 'New name for {name}',
  'roster.inviteLinkFor': 'Invitation link for {name}',
  'roster.addPlayer': 'Add a player',
  'roster.addPlaceholder': 'Anya',
  'roster.add': 'Add',
  'roster.adding': 'Adding…',
  'roster.renameFailed': 'Could not rename',
  'roster.removeFailed': 'Could not remove',
  'roster.inviteFailed': 'Could not issue it',
  'roster.addFailed': 'Could not add',

  'court.number': 'Court {court}',
  'court.live': 'Playing',
  'court.roundOf': 'of {total} rounds',
  'court.roundDone': 'played out',
  'court.fixScore': 'fix the score',
  'court.prevRound': 'Previous round',
  'court.nextRound': 'Next round',
  'court.pointsFor': 'Points for {pair}',
  'court.ok': 'OK',
  'court.scoreFailed': 'Could not save it',

  'podium.title': 'Podium',
  'podium.points': '{points} points',
  'standings.title': 'Table',
  'standings.place': 'Place',
  'standings.player': 'Player',
  'standings.matches': 'Matches',
  'standings.wins': 'Wins',
  'standings.points': 'Points',
  'standings.diff': 'Diff',

  'climb.title': 'How it went',
  'climb.subtitle': 'places by round',
  'climb.aria': 'Places by round. {name} is leading.',

  'format.americano': 'Americano',
  'format.mexicano': 'Mexicano',

  'api.requestFailed': 'The request failed ({status})',
  'api.empty': 'Empty',

  'company.title': 'With and against',
  'company.partners': 'Partnered',
  'company.opponents': 'Faced',
  'count.matches.one': 'match',
  'count.matches.few': 'matches',
  'count.matches.many': 'matches',
  'count.matches.other': 'matches',
  'count.players.one': 'player',
  'count.players.few': 'players',
  'count.players.many': 'players',
  'count.players.other': 'players',
  'count.rounds.one': 'round',
  'count.rounds.few': 'rounds',
  'count.rounds.many': 'rounds',
  'count.rounds.other': 'rounds',
  'count.courts.one': 'court',
  'count.courts.few': 'courts',
  'count.courts.many': 'courts',
  'count.courts.other': 'courts',

  'error.not_signed_in': 'Sign in to see this',
  'error.forbidden': 'Not allowed',
  'error.not_a_member': 'You are not a member of this group',
  'error.not_the_owner': 'Only the group owner can do this — in a chat group, whoever started the latest tournament',
  'error.not_the_organiser': 'Only whoever started this tournament can do this',
  'error.finish_too_soon': 'Whoever started the tournament can end it; 12 hours after the start, anybody in the chat can',
  'error.not_on_this_court': 'Scores are entered by whoever played the match, or the organiser',
  'error.group_not_found': 'No such group',
  'error.player_not_found': 'No such player',
  'error.tournament_not_found': 'No such tournament',
  'error.duplicate_group_name': 'A group with that name already exists',
  'error.duplicate_player_name': 'That name is already taken in this group',
  'error.player_not_in_group': 'That player belongs to another group',
  'error.inactive_player': 'That player is no longer on the roster',
  'error.active_tournament_exists': 'This group already has a tournament running — finish it first',
  'error.invalid_token': 'This link is not valid — ask for a new one',
  'error.token_expired': 'This link has expired — ask for a new one',
  'error.too_many_requests': 'A link is already on its way — check your inbox',
  'error.too_much_feedback': 'Too many messages this hour — try again later',
  'error.too_many_starts':
    'Too many new tournaments this hour. Try again later, or run yours with the Telegram bot',
  'error.invite_not_found': 'No such invitation',
  'error.invite_used': 'That invitation has already been accepted',
  'error.player_already_claimed': '{name} is already claimed',
  'error.already_playing_here': 'In this group you already play as {name}',
  'error.no_active_tournament': 'No tournament is running right now',
  'error.no_tournaments_yet': 'No tournaments have been played yet',
  'error.unidentified_caller': 'Cannot tell who this came from',
  'error.invalid_config': 'Those settings do not add up',
  'error.invalid_player_count': 'The number of players has to be a multiple of four',
  'error.unsupported_player_count': 'No schedule is known for that many players',
  'error.duplicate_player': 'The same player appears twice',
  'error.table_not_found': 'No such table',
  'error.unknown_match': 'No such match',
  'error.invalid_score': 'That score does not add up to the match total',
  'error.result_already_recorded': 'That match already has a score — correct it instead',
  'error.round_incomplete': 'This round is not played out yet',
  'error.reroll_too_late': 'Redrawing is only possible before the first result',
  'error.tournament_finished': 'This tournament is over',
  'error.no_more_rounds': 'No rounds left',
  'error.wrong_format': 'That does not apply to this format',
}

export const DICTIONARIES: Record<Locale, Record<Key, string>> = { ru, en }

/** Bases that get counted. Each needs the four plural categories in the dictionary. */
export type Countable = 'players' | 'rounds' | 'courts' | 'matches'

export type Params = Record<string, string | number>

function fill(template: string, params?: Params): string {
  if (!params) return template
  return template.replace(/\{(\w+)\}/g, (whole, name: string) =>
    name in params ? String(params[name]) : whole,
  )
}

export function isLocale(value: string | null): value is Locale {
  return value === 'ru' || value === 'en'
}

export interface Translate {
  (key: Key, params?: Params): string
  /** "8 игроков" / "8 players", with the category `Intl` picks for this language. */
  count(what: Countable, n: number): string
  date(iso: string): string
  /** A thrown failure, said in this language. */
  say(failure: unknown): string
  locale: Locale
}

export function translator(locale: Locale, describe: (failure: unknown) => string): Translate {
  const words = DICTIONARIES[locale]
  const rules = new Intl.PluralRules(locale)
  const dates = new Intl.DateTimeFormat(locale, { day: 'numeric', month: 'long' })

  const t = ((key: Key, params?: Params) => fill(words[key], params)) as Translate

  t.count = (what: Countable, n: number) => {
    const category = rules.select(n)
    const key = `count.${what}.${category}` as Key
    // `Intl` can return categories a language does not use (`two`, `zero`); falling back to
    // `other` is what those mean anyway, and beats printing "undefined" next to a number.
    return `${n} ${words[key] ?? words[`count.${what}.other` as Key]}`
  }
  t.date = (iso: string) => dates.format(new Date(iso))
  t.say = describe
  t.locale = locale

  return t
}
