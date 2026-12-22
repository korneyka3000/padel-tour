/**
 * Assembling a tournament: who is playing, and under what rules.
 *
 * The counts an Americano allows are a property of the schedule, not a preference, so the
 * screen says which ones work before the draw is attempted rather than letting the server
 * refuse a form that looked fine.
 */

import { useState } from 'react'
import { useNavigate, useParams } from 'react-router'

import { Failed, Loading, useAsync } from '../components/Async'
import { useT } from '../components/Locale'
import { DEFAULT_RULES, Rules } from '../components/Rules'
import { api, sentRules } from '../lib/api'

/** A round needs four people on a court, and an Americano needs whole courts. */
const PER_COURT = 4

export function DrawPage() {
  const t = useT()
  const { id = '' } = useParams()
  const navigate = useNavigate()
  const { data, error, loading } = useAsync(() => api.group(id), [id])

  const [picked, setPicked] = useState<Set<string>>(new Set())
  const [rules, setRules] = useState(DEFAULT_RULES)
  const [busy, setBusy] = useState(false)
  const [failure, setFailure] = useState<string | null>(null)

  if (loading) return <Loading />
  if (error) return <Failed failure={error} />
  if (!data) return null

  function toggle(playerId: string) {
    setPicked((current) => {
      const next = new Set(current)
      if (!next.delete(playerId)) next.add(playerId)
      return next
    })
  }

  const count = picked.size
  const fits = count >= PER_COURT && count % PER_COURT === 0
  const courts = Math.floor(count / PER_COURT)

  async function submit() {
    setBusy(true)
    setFailure(null)
    try {
      const drawn = await api.draw(id, {
        player_ids: [...picked],
        ...sentRules(rules),
      })
      void navigate(`/t/${drawn.id}`)
    } catch (problem) {
      setFailure(t.say(problem))
      setBusy(false)
    }
  }

  return (
    <>
      <a className="back" href={`/g/${id}`}>
        {t('nav.toGroup')}
      </a>

      <header>
        <p className="eyebrow">{data.name}</p>
        <h1 className="title">{t('draw.title')}</h1>
        <p className="subtitle">
          {count === 0
            ? t('draw.pickWho')
            : `${t.count('players', count)}${fits ? ` · ${t.count('courts', courts)}` : ''}`}
        </p>
      </header>

      <section className="section" aria-labelledby="who-heading">
        <div className="section-head">
          <h2 id="who-heading">{t('draw.whoPlays')}</h2>
          {!fits && count > 0 && (
            <span className="eyebrow">{t('draw.needMultiple')}</span>
          )}
        </div>
        <ul className="picks">
          {data.players.map((player) => (
            <li key={player.id}>
              <button
                className={`pick${picked.has(player.id) ? ' is-picked' : ''}`}
                type="button"
                aria-pressed={picked.has(player.id)}
                onClick={() => toggle(player.id)}
              >
                {player.name}
              </button>
            </li>
          ))}
        </ul>
      </section>

      <Rules value={rules} onChange={setRules} />

      <div className="actions">
        <button
          className="button"
          type="button"
          disabled={!fits || busy}
          onClick={() => void submit()}
        >
          {busy ? t('draw.going') : t('draw.go')}
        </button>
        {failure && <p className="field-error">{failure}</p>}
      </div>
    </>
  )
}
