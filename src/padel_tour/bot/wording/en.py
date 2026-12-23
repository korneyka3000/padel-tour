"""Everything the bot says, in English. Same keys and placeholders as :mod:`.ru`."""

from __future__ import annotations

TEXTS: dict[str, str] = {
    # labels
    "format.americano": "Americano",
    "format.mexicano": "Mexicano",
    "pattern.crossover": "1+4 vs 2+3",
    "pattern.split": "1+3 vs 2+4",
    "pattern.top_heavy": "1+2 vs 3+4",
    # buttons that move between screens
    "nav.home": "🏠 Home",
    "nav.squad": "👥 Players",
    "nav.history": "📜 History",
    "nav.table": "📊 Table",
    "nav.chart": "📈 Chart",
    "nav.to_round": "🎾 To the round",
    "nav.finish": "🏁 Finish",
    "nav.back": "← Back",
    "nav.cancel": "✖️ Cancel",
    "nav.next": "Next →",
    # home
    "home.count": "<b>{count}</b> {players}",
    "home.more": "<i>…and {rest} more</i>",
    "home.empty": "Nobody yet. Add players: <code>/add Anna, Bob, Kate</code>",
    "home.new": "🎾 New tournament",
    # squad
    "squad.title": "<b>Players</b>",
    "squad.empty": "Nobody yet.",
    "squad.claim_hint": "Mark yourself, and the bot will keep your stats.",
    "squad.add_hint": "Add: <code>/add Anna, Bob</code>",
    "squad.rename_hint": "Rename: <code>/rename Anna = Ann</code>",
    "squad.me": "that's me",
    "squad.me_marked": "that's me ✓",
    "squad.open": "Anybody in this chat can edit the roster.",
    "squad.closed": "Whoever started the latest tournament edits the roster.",
    "squad.do_open": "🔓 Let the whole chat edit",
    "squad.do_close": "🔒 Only whoever starts the tournament",
    # who plays
    "roster.title": "<b>Who's playing?</b>",
    "roster.untick": "Everyone is ticked: untick whoever isn't here today.",
    "roster.chosen": "Selected: <b>{chosen}</b> of {total}",
    "roster.ready": "Ready to start.",
    "roster.need": "Need {options}: that's what fits on courts of four.",
    # settings
    "setup.title": "<b>Tournament settings</b>",
    "setup.size": "Players: <b>{players}</b>, courts: <b>{courts}</b>",
    "setup.americano": "Americano: {count} {rounds}, everyone partners everyone.",
    "setup.mexicano": "Mexicano: pairs follow the table after every round.",
    "setup.to": "to {points}",
    "setup.fewer": "−1 round",
    "setup.rounds": "{rounds} rounds",
    "setup.more": "+1 round",
    "setup.draw": "🎲 Draw",
    # the draw and the round
    "draw.title": "<b>Draw: {format}</b>",
    "draw.round": "<b>Round {number}</b>",
    "draw.rounds": "Rounds: {total}",
    "draw.reroll": "🎲 Redraw",
    "draw.go": "▶️ Let's go",
    "draw.later": "<b>Rounds {first}–{last}</b>",
    "draw.rest": "<i>…and {rest} more {rounds}, shown as you play.</i>",
    "match.court": "Court {court}",
    "round.title": "<b>Round {number} of {total}</b>",
    "round.target": "<i>matches to {points} points</i>",
    "round.score": "✍️ Score: court {court}",
    "round.plan_done": "<b>Played {total} of {total}</b>",
    "round.leader": "<b>{name}</b> leads with {points}.",
    "round.more_or_done": "One more round, or call it a night?",
    "round.extend": "➕ One more round",
    # entering a score
    "score.court_round": "<b>Court {court}, round {number}</b>",
    "score.who_won": "Who won?",
    "score.draw": "🤝 Draw",
    "score.court": "<b>Court {court}</b>",
    "score.how_many": "How many points did the winners get? Match to {points}.",
    # the table
    "table.player": "player",
    "table.points": "pts",
    "table.diff": "diff",
    "table.title": "<b>Table</b> · played {played} of {total}",
    "finish.title": "🏆 <b>Tournament over</b>",
    "finish.winner": "Winner: <b>{name}</b>, {points} points",
    "finish.thanks": "<i>All {count} played. Thanks, everyone.</i>",
    "finish.confirm_title": "<b>Finish the tournament?</b>",
    "finish.confirm_body": "Played {played} of {total}. The table stays as it is.",
    "finish.yes": "🏁 Yes, finish",
    "finish.no": "← No",
    "chart.title": "<b>How it went</b>",
    "chart.subtitle": "Places, round by round.",
    "chart.open": "📊 Open the chart",
    "chart.nothing": "Play a round first, then there'll be something to show",
    "podium.title": "TOURNAMENT OVER",
    "podium.subtitle": "{format} · {count} {players} · to {points}",
    "podium.caption": "🏆 <b>{name}</b> takes the tournament",
    "podium.footer": "Run your own tournament in a chat: {address}",
    "podium.table": "📊 Full table",
    "podium.invite": "🎾 Run your own tournament",
    "podium.story": "📸 Card for Stories",
    "story.title": "WINNER",
    "story.subtitle": "of a padel tournament",
    "story.caption": "Save the picture and post it to your story",
    "story.refused": "Could not send the picture. Let the bot post photos in this chat.",
    # history
    "history.title": "<b>Past tournaments</b>",
    "history.empty": "None yet.",
    "history.running": " <i>(in progress)</i>",
    "history.rest": "  <i>and {count} more {players}</i>",
    "history.unplayed": "  <i>no rounds played yet</i>",
    # notes flashed above the message
    "note.extended": "One more round",
    "note.finished": "Tournament over",
    "note.next_round": "Next round",
    "note.recorded": "Saved",
    "note.score_range": "The winners' score is {lowest} to {points}",
    "note.claimed": "You are now {name}",
    "note.roster_opened": "Now anybody in the chat can edit the roster",
    "note.roster_closed": "Now only whoever started the tournament edits the roster",
    "note.released": "No longer {name}",
    "note.dropped": "{name} removed",
    "note.roster_changed": "The players no longer fit the format: go back a screen to fix it",
    "note.start_over": "Start again",
    "note.drawn": "Draw is ready",
    "note.rerolled": "Redrawn",
    # commands
    "start.joined": "Done: you now play as <b>{name}</b>",
    "add.usage": "Who should I add? For example: <code>/add Anna, Bob</code>",
    "add.added": "Added: {names}",
    "add.already": "Already there: {names}",
    "login.private": "Send me <code>/login</code> in a private chat: the link is personal.",
    "login.link": "Your sign-in link for the website. It works once, for fifteen minutes:\n{url}",
    "feedback.usage": (
        "Tell us what to add or what's wrong, in one message:\n"
        "<code>/feedback I want a tournament for 10 people</code>"
    ),
    "feedback.private": "private chat",
    "feedback.thanks": "Thanks! Message received.",
    "rename.usage": "How should I rename? For example: <code>/rename Anna = Ann</code>",
    "rename.unknown": "There's no player “{name}”",
    "language.choose": "Choose the bot's language for this chat:",
    "language.set": "Done: this chat now speaks English.",
    # help
    "help.body": "\n".join(
        [
            "<b>Padel Tour</b>: tournaments right in your chat.",
            "",
            "Add the bot to your group chat and build a roster. It works out who plays with",
            "whom each round, keeps the score and shows the table.",
            "",
            "<b>Getting started</b>",
            "1. <code>/add Anna, Bob, Kate</code>: build the roster",
            "2. “🎾 New tournament”: choose who plays today and the format",
            "3. After each match, tap the score and the table updates itself",
            "",
            "<b>Commands</b>",
            "· <code>/add</code>: add players",
            "· <code>/rename Anna = Ann</code>: fix a name",
            "· <code>/tournament</code>: show the tournament again",
            "· <code>/language</code>: switch the bot to Russian or English",
            "· <code>/login</code>: a link to the website (private chat only)",
            "· <code>/feedback text</code>: tell us what's missing",
            "",
            "How Americano differs from Mexicano and how the table is counted: see the guide.",
        ]
    ),
    "help.guide": "📖 Guide",
    # the command menu Telegram shows after a slash
    "command.start": "Start and show the current screen",
    "command.help": "What this is and how to play",
    "command.add": "Add players: /add Anna, Bob",
    "command.rename": "Rename: /rename Anna = Ann",
    "command.tournament": "Show the tournament screen again",
    "command.language": "Русский / English",
    "command.login": "Sign-in link for the website (private chat)",
    "command.feedback": "Write to us: an idea, a bug, a wish",
}

#: One, other.
NOUNS: dict[str, tuple[str, ...]] = {
    "player": ("player", "players"),
    "round": ("round", "rounds"),
}

#: The same sentences the web shows in English, so one person reads one wording.
ERRORS: dict[str, str] = {
    "not_signed_in": "Sign in to see this",
    "forbidden": "Not allowed",
    "not_a_member": "You are not a member of this group",
    "not_the_owner": (
        "Only the group owner can do this — in a chat group, whoever started the latest tournament"
    ),
    "not_the_organiser": "Only whoever started this tournament can do this",
    "finish_too_soon": (
        "Whoever started the tournament can end it; "
        "12 hours after the start, anybody in the chat can"
    ),
    "not_on_this_court": "Scores are entered by whoever played the match, or the organiser",
    "group_not_found": "No such group",
    "player_not_found": "No such player",
    "tournament_not_found": "No such tournament",
    "table_not_found": "No such table",
    "duplicate_group_name": "A group with that name already exists",
    "duplicate_player_name": "That name is already taken in this group",
    "player_not_in_group": "That player belongs to another group",
    "inactive_player": "That player is no longer on the roster",
    "active_tournament_exists": "This group already has a tournament running — finish it first",
    "invalid_token": "This link is not valid — ask for a new one",
    "token_expired": "This link has expired — ask for a new one",
    "too_many_requests": "A link is already on its way — check your inbox",
    "too_much_feedback": "Too many messages this hour — try again later",
    "too_many_starts": (
        "Too many new tournaments this hour. Try again later, or run yours with the Telegram bot"
    ),
    "invite_not_found": "No such invitation",
    "invite_used": "That invitation has already been accepted",
    "no_active_tournament": "No tournament is running right now",
    "no_tournaments_yet": "No tournaments have been played yet",
    "unidentified_caller": "Cannot tell who this came from — write under your own name",
    "player_already_claimed": "{name} is already claimed",
    "already_playing_here": "In this group you already play as {name}",
    "invalid_config": "Those settings do not add up",
    "invalid_player_count": "The number of players has to be a multiple of four",
    "unsupported_player_count": "No schedule is known for that many players",
    "duplicate_player": "The same player appears twice",
    "unknown_match": "No such match",
    "invalid_score": "That score does not add up to the match total",
    "result_already_recorded": "That match already has a score — correct it instead",
    "round_incomplete": "This round is not played out yet",
    "reroll_too_late": "Redrawing is only possible before the first result",
    "tournament_finished": "This tournament is over",
    "no_more_rounds": "No rounds left",
    "wrong_format": "That does not apply to this format",
}


def plural_form(count: int) -> int:
    """One player, two players."""
    return 0 if count == 1 else 1


__all__ = ["ERRORS", "NOUNS", "TEXTS", "plural_form"]
