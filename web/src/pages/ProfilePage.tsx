/**
 * Who the site thinks you are.
 *
 * Signing in by email and through the bot makes two accounts, and from the inside they look
 * alike: an empty list of tournaments is the only symptom. So this names the way in as well
 * as the person, and says what to do when it is the wrong one.
 */

import { useState } from 'react'
import { Link, useNavigate } from 'react-router'

import { Failed, Loading, useAsync } from '../components/Async'
import { useT } from '../components/Locale'
import { api, type Profile } from '../lib/api'
import { rememberDestination, useSession } from '../lib/auth'
import { localized } from '../lib/publicPages'
import { useTitle } from '../lib/title'

export function ProfilePage() {
  const t = useT()
  const { me, loading } = useSession()

  useTitle(t('nav.profile'))

  if (loading) return <Loading />
  return me ? <SignedIn key={me.id} /> : <SignedOut />
}

function SignedOut() {
  const t = useT()

  return (
    <>
      <header>
        <p className="eyebrow">{t('nav.profile')}</p>
        <h1 className="title">{t('profile.signedOut')}</h1>
        <p className="subtitle">{t('profile.signedOutBody')}</p>
      </header>
      <div className="actions">
        <Link className="button" to="/sign-in" onClick={() => rememberDestination('/me')}>
          {t('nav.signIn')}
        </Link>
      </div>
    </>
  )
}

function SignedIn() {
  const t = useT()
  const { data, error, loading } = useAsync(() => api.profile(), [])

  if (loading) return <Loading />
  if (error) return <Failed failure={error} />
  if (!data) return null

  return (
    <>
      <header>
        <p className="eyebrow">{t('profile.eyebrow')}</p>
        <h1 className="title profile-name">
          {data.display_name ?? data.email ?? t('profile.unnamed')}
        </h1>
      </header>

      <WaysIn profile={data} />
      <PlaysAs players={data.plays_as} />
      <SignOut />
    </>
  )
}

function WaysIn({ profile }: { profile: Profile }) {
  const t = useT()

  return (
    <section className="section" aria-labelledby="ways-heading">
      <div className="section-head">
        <h2 id="ways-heading">{t('profile.waysIn')}</h2>
      </div>
      <div className="cards">
        {profile.telegram_id !== null && (
          <div className="card">
            <span className="card-title">Telegram</span>
            <span className="card-meta">ID {profile.telegram_id}</span>
          </div>
        )}
        {profile.email !== null && (
          <div className="card">
            <span className="card-title">{t('signIn.emailLabel')}</span>
            <span className="card-meta profile-email">{profile.email}</span>
          </div>
        )}
      </div>
      {profile.telegram_id === null && <p className="subtitle">{t('profile.emailOnly')}</p>}
    </section>
  )
}

function PlaysAs({ players }: { players: Profile['plays_as'] }) {
  const t = useT()

  return (
    <section className="section" aria-labelledby="plays-heading">
      <div className="section-head">
        <h2 id="plays-heading">{t('profile.playsAs')}</h2>
      </div>
      {players.length === 0 ? (
        <p className="subtitle">{t('profile.playsAsNobody')}</p>
      ) : (
        <div className="cards">
          {players.map((player) => (
            <Link className="card" key={player.id} to={`/p/${player.id}`}>
              <span className="card-title">{player.name}</span>
              <span className="card-meta">{player.group_name}</span>
            </Link>
          ))}
        </div>
      )}
    </section>
  )
}

function SignOut() {
  const t = useT()
  const navigate = useNavigate()
  const { refresh } = useSession()
  const [error, setError] = useState<string | null>(null)

  async function signOut() {
    setError(null)
    try {
      await api.signOut()
      await refresh()
      await navigate(localized('/', t.locale))
    } catch (failure) {
      setError(t.say(failure))
    }
  }

  return (
    <>
      <div className="actions">
        <button className="button button-quiet" type="button" onClick={() => void signOut()}>
          {t('nav.signOut')}
        </button>
      </div>
      {error && <p className="field-error">{error}</p>}
    </>
  )
}
