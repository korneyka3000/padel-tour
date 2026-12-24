/**
 * A tournament from a list of names, with no account.
 *
 * One box for all the names rather than a row per player: the list already exists as a
 * message in somebody's chat, and pasting it is the whole of the typing.
 */

import { useState } from 'react'
import { Link, useNavigate } from 'react-router'

import { useT } from '../components/Locale'
import { DEFAULT_RULES, Rules } from '../components/Rules'
import { api, sentRules } from '../lib/api'
import { lastGame, rememberGame } from '../lib/lastGame'
import { parseNames } from '../lib/names'
import { localized } from '../lib/publicPages'
import { source } from '../lib/source'

const PER_COURT = 4

/** The longest Americano there is a schedule for. A Mexicano has no such limit. */
const AMERICANO_MAX = 24

/** What the server takes: `MAX_GUEST_PLAYERS` and `MAX_NAME` in its schemas. */
const PLAYERS_MAX = 48
const NAME_MAX = 80

export function PlayPage() {
  const t = useT()
  const navigate = useNavigate()

  // Last time's names: the usual reasons to be back here are a rematch and a typo.
  const [text, setText] = useState(() => lastGame()?.names.join('\n') ?? '')
  const [rules, setRules] = useState(DEFAULT_RULES)
  const [busy, setBusy] = useState(false)
  const [failure, setFailure] = useState<string | null>(null)

  const { names, repeated } = parseNames(text)
  const count = names.length
  const whole = count >= PER_COURT && count % PER_COURT === 0
  const max = rules.format === 'americano' ? AMERICANO_MAX : PLAYERS_MAX
  const long = names.find((name) => name.length > NAME_MAX)
  const ready = whole && count <= max && repeated === null && long === undefined

  function verdict(): string {
    if (count === 0) return t('play.counts')
    if (repeated !== null) return t('play.repeated', { name: repeated })
    if (long !== undefined) return t('play.long', { name: `${long.slice(0, 20)}…` })
    if (count > PLAYERS_MAX) return t('play.tooManyAtAll', { max: PLAYERS_MAX })
    if (count > max) return t('play.tooMany', { max })
    const players = t.count('players', count)
    if (!whole) return `${players}: ${t('draw.needMultiple')}`
    return `${players} · ${t.count('courts', count / PER_COURT)}`
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault()
    setBusy(true)
    setFailure(null)
    try {
      const drawn = await api.play({ ...sentRules(rules), names, source: source() })
      rememberGame({ id: drawn.id, names })
      void navigate(`/t/${drawn.id}`)
    } catch (problem) {
      setFailure(t.say(problem))
      setBusy(false)
    }
  }

  return (
    <>
      <Link className="back" to={localized('/', t.locale)}>
        {t('nav.home')}
      </Link>
      <header>
        <h1 className="title">{t('play.title')}</h1>
        <p className="subtitle">{t('play.lede')}</p>
      </header>

      <form onSubmit={(event) => void submit(event)}>
        <label className="field section">
          <span className="field-label">{t('draw.whoPlays')}</span>
          <textarea
            className="field-input names-input"
            rows={8}
            autoComplete="off"
            spellCheck={false}
            aria-describedby="names-verdict"
            placeholder={t('play.placeholder')}
            value={text}
            onChange={(event) => setText(event.target.value)}
          />
        </label>
        <p
          className={count === 0 || ready ? 'names-verdict' : 'names-verdict is-off'}
          id="names-verdict"
          aria-live="polite"
        >
          {verdict()}
        </p>

        <Rules value={rules} onChange={setRules} />

        <div className="actions">
          <button className="button button-large" type="submit" disabled={!ready || busy}>
            {busy ? t('draw.going') : t('play.go')}
          </button>
          {failure && <p className="field-error">{failure}</p>}
        </div>
      </form>
    </>
  )
}
