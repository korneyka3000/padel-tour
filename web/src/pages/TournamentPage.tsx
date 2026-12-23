/** One tournament: where play has got to, the table, the climb — and running it. */

import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router'

import { Failed, Loading, useAsync } from '../components/Async'
import { Climb } from '../components/Climb'
import { CourtGrid } from '../components/Court'
import { GuestPanel } from '../components/GuestPanel'
import { Podium } from '../components/Podium'
import { Standings } from '../components/Standings'
import type { Scoring } from '../components/Court'
import type { Tournament } from '../lib/api'
import { useT } from '../components/Locale'
import { api, canScore } from '../lib/api'
import { useSession } from '../lib/auth'
import { follow } from '../lib/follow'
import { useTitle } from '../lib/title'

export function TournamentPage() {
  const t = useT()
  const { id = '' } = useParams()
  const { me, loading: checking } = useSession()
  const { data, error, loading } = useAsync(() => api.tournament(id), [id])
  // Every write answers with the whole tournament, so the screen is redrawn from the
  // server's own copy rather than from a guess about what the write changed.
  const [live, setLive] = useState<Tournament | null>(null)
  // Which round is on screen. Null means "wherever play has got to", which is what someone
  // standing on court wants; a number means they have stepped back to correct something.
  const [looking, setLooking] = useState<number | null>(null)

  // Above the early returns: a hook called conditionally is a hook called in a different
  // order next render, which React refuses to survive.
  const loaded = live ?? data
  useTitle(loaded ? `${t(`format.${loaded.format}`)} · ${t.date(loaded.created_at)}` : null)

  // Somebody else may be entering the scores. Restarted by every new copy, whether it came
  // from here or from the server, so a read sent before a write can never undo it.
  useEffect(() => {
    if (!loaded || loaded.finished) return undefined
    return follow(loaded, () => api.tournament(loaded.id), setLive)
  }, [loaded])

  if (loading) return <Loading />
  if (error) return <Failed failure={error} />
  if (!data) return null

  const tournament = live ?? data
  // Where play has got to, unless the reader has stepped back to fix something.
  const current = tournament.rounds.findIndex((round) => !round.complete)
  const at = looking ?? (current === -1 ? tournament.rounds.length - 1 : current)
  const showing = tournament.rounds[at]
  const players = tournament.standings.length

  const scoring: Scoring | undefined =
    tournament.finished || !showing
      ? undefined
      : {
          points: tournament.points_per_match,
          can: (match) => canScore(tournament.viewer, match),
          submit: async (court, a, b) => {
            setLive(await api.putScore(tournament.id, showing.number, court, a, b))
          },
        }

  const rounds = showing ? (
    <CourtGrid
      round={showing}
      totalRounds={tournament.total_rounds}
      scoring={scoring}
      nav={
        tournament.rounds.length > 1
          ? {
              onStep: (delta) => setLooking(at + delta),
              canGoBack: at > 0,
              canGoForward: at < tournament.rounds.length - 1,
            }
          : undefined
      }
    />
  ) : null

  // The one person who runs this without an account, and has to be told what that means.
  const guest =
    !checking && !me && tournament.viewer.is_organiser ? (
      <GuestPanel finished={tournament.finished} />
    ) : null

  return (
    <>
      {/* Somebody who is not signed in has no group page to go back to. */}
      <Link className="back" to={me ? `/g/${tournament.group_id}` : '/'}>
        {t(me ? 'nav.toGroup' : 'nav.home')}
      </Link>

      <header>
        <p className="eyebrow">
          {tournament.finished ? t('tournament.finished') : t('tournament.live')} ·{' '}
          {t.date(tournament.created_at)}
        </p>
        <h1 className="title">{t(`format.${tournament.format}`)}</h1>
        <p className="subtitle">
          {t.count('players', players)} ·{' '}
          {t('tournament.matchTo', { points: tournament.points_per_match })} ·{' '}
          {t.count('rounds', tournament.total_rounds)}
        </p>
      </header>

      <Controls tournament={tournament} onChange={setLive} />

      {/*
       * Two pages, and the order is the difference between them. While it is being played
       * the only thing that matters is the court in front of you, so that comes first and
       * the table is what you scroll to. Once it is over nobody is standing on a court —
       * they want the result, then the table, and the rounds are the replay underneath.
       */}
      {tournament.finished ? (
        <>
          <Podium rows={tournament.standings} />
          <Standings rows={tournament.standings} />
          <Climb progression={tournament.progression} />
          {rounds}
          {guest}
        </>
      ) : (
        <>
          {rounds}
          {guest}
          <Standings rows={tournament.standings} />
          <Climb progression={tournament.progression} />
        </>
      )}
    </>
  )
}

/**
 * What the organiser can do to the tournament as a whole.
 *
 * Drawing the next round is offered to any member, not just the organiser, and the server
 * agrees: the next round follows from the standing and nobody chooses anything, so whoever
 * enters the last score of a round should not have to wait for someone else to press this.
 */
function Controls({
  tournament,
  onChange,
}: {
  tournament: Tournament
  onChange: (tournament: Tournament) => void
}) {
  const t = useT()
  const [busy, setBusy] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const { viewer } = tournament
  const started = tournament.rounds.some((round) =>
    round.matches.some((match) => match.score_a !== null),
  )
  const roundsDrawn = tournament.rounds.length
  const currentComplete = tournament.rounds.at(-1)?.complete ?? false
  const canAdvance =
    !tournament.finished && currentComplete && roundsDrawn < tournament.total_rounds

  async function run(what: string, action: () => Promise<Tournament>) {
    setBusy(what)
    setError(null)
    try {
      onChange(await action())
    } catch (failure) {
      setError(t.say(failure))
    } finally {
      setBusy(null)
    }
  }

  if (tournament.finished || !viewer.is_member) return null

  const buttons = [
    canAdvance && {
      key: 'next',
      label: t('tournament.nextRound'),
      run: () => api.nextRound(tournament.id),
    },
    viewer.is_organiser &&
      !started && {
        key: 'reroll',
        label: t('tournament.reroll'),
        run: () => api.reroll(tournament.id),
      },
    viewer.is_organiser && {
      key: 'finish',
      label: t('tournament.finish'),
      run: () => api.finish(tournament.id),
    },
  ].filter((entry) => entry !== false && entry !== undefined)

  if (buttons.length === 0) return null

  return (
    <div className="actions">
      {buttons.map((button) => (
        <button
          className="button button-quiet"
          key={button.key}
          type="button"
          disabled={busy !== null}
          onClick={() => void run(button.key, button.run)}
        >
          {busy === button.key ? '…' : button.label}
        </button>
      ))}
      {error && <p className="field-error">{error}</p>}
    </div>
  )
}
