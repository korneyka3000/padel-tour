"""Stored rows and engine state turned into the views every interface reads."""

from __future__ import annotations

from typing import TYPE_CHECKING

from padel_tour.db.mapper import load_state, to_uuid
from padel_tour.engine import (
    Format,
    TournamentState,
    progression,
    standings,
)
from padel_tour.services.views import (
    MatchView,
    PlayerProgress,
    ProgressPointView,
    RoundView,
    StandingView,
    TournamentSummary,
    TournamentView,
)

if TYPE_CHECKING:
    import uuid

    from padel_tour.db import Tournament


def names_of(row: Tournament) -> dict[str, str]:
    """Player id (as the engine sees it) to display name."""
    return {str(entry.player_id): entry.player.name for entry in row.entries}


def to_view(row: Tournament, state: TournamentState) -> TournamentView:
    names = names_of(row)

    rounds = tuple(
        RoundView(
            number=rnd.number,
            matches=tuple(
                MatchView(
                    court=match.court,
                    team_a=(names[match.team_a.a], names[match.team_a.b]),
                    team_b=(names[match.team_b.a], names[match.team_b.b]),
                    score_a=match.result.score_a if match.result else None,
                    score_b=match.result.score_b if match.result else None,
                    team_a_ids=(to_uuid(match.team_a.a), to_uuid(match.team_a.b)),
                    team_b_ids=(to_uuid(match.team_b.a), to_uuid(match.team_b.b)),
                )
                for match in rnd.matches
            ),
        )
        for rnd in state.rounds
    )

    table = tuple(
        StandingView(
            rank=line.rank,
            player_id=to_uuid(line.player),
            name=names[line.player],
            played=line.played,
            wins=line.wins,
            draws=line.draws,
            losses=line.losses,
            points_for=line.points_for,
            points_against=line.points_against,
        )
        for line in standings(state)
    )

    # Joined to the standings here and nowhere else. The engine answers by player id, and
    # every consumer wants the same thing from it: named lines, best first.
    series = progression(state)
    chart = tuple(
        PlayerProgress(
            player_id=line.player_id,
            name=line.name,
            points=tuple(
                ProgressPointView.model_validate(point)
                for point in series.get(str(line.player_id), ())
            ),
        )
        for line in table
    )

    return TournamentView(
        id=row.id,
        group_id=row.group_id,
        format=Format(row.format),
        points_per_match=row.points_per_match,
        pairing_pattern=state.config.pairing_pattern,
        total_rounds=row.total_rounds,
        finished=state.finished,
        created_at=row.created_at,
        finished_at=row.finished_at,
        organiser_account_id=row.organiser_account_id,
        rounds=rounds,
        standings=table,
        progression=chart,
        state=state,
    )


def to_summary(
    row: Tournament,
    *,
    for_account: uuid.UUID | None = None,
    group_name: str | None = None,
) -> TournamentSummary:
    """An archive line. Naming the winner means ranking, so the engine runs here too.

    ``for_account`` asks the extra question a cross-group list needs — *where did I come?* —
    and it is answered from rows already loaded, so it costs nothing but a lookup.
    """
    state = load_state(row)
    table = standings(state)
    played = sum(1 for rnd in state.rounds if rnd.complete)
    mine = player_of(row, for_account) if for_account is not None else None
    return TournamentSummary(
        id=row.id,
        group_id=row.group_id,
        group_name=group_name,
        format=Format(row.format),
        finished=state.finished,
        player_count=len(row.entries),
        rounds_played=played,
        total_rounds=row.total_rounds,
        created_at=row.created_at,
        finished_at=row.finished_at,
        winner_name=names_of(row)[table[0].player] if table and played else None,
        placings=tuple(names_of(row)[line.player] for line in table) if played else (),
        my_rank=next((line.rank for line in table if line.player == mine), None)
        if played
        else None,
    )


def player_of(row: Tournament, account_id: uuid.UUID) -> str | None:
    """Which player, in the engine's spelling, this account holds in this tournament."""
    return next(
        (str(entry.player_id) for entry in row.entries if entry.player.account_id == account_id),
        None,
    )
