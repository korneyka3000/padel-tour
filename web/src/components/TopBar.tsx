/** The one place on every page that says whether anybody is signed in. */

import { Link, useLocation, useNavigate } from 'react-router'

import { api } from '../lib/api'
import { useLocaleChoice, useT } from './Locale'
import { LOCALES, LOCALE_LABEL, type Locale } from '../lib/i18n'
import { rememberDestination, useSession } from '../lib/auth'
import { localized, publicPageAt } from '../lib/publicPages'

export function TopBar() {
  const { me, loading, refresh } = useSession()
  const t = useT()

  async function signOut() {
    await api.signOut()
    await refresh()
  }

  return (
    <nav className="topbar">
      <Link className="brand" to={localized('/', t.locale)}>
        Padel<span>Tour</span>
      </Link>
      {loading ? null : me ? (
        <>
          {/* Only for the people it will let in. An entry that leads to a wall of
              refusals is worse than no entry. */}
          {me.is_admin && (
            <Link className="link-button" to="/admin">
              {t('nav.admin')}
            </Link>
          )}
          <button className="link-button" type="button" onClick={() => void signOut()}>
            {t('nav.signOut')}
          </button>
        </>
      ) : (
        <Link
          className="link-button"
          to="/sign-in"
          onClick={() => rememberDestination(window.location.pathname)}
        >
          {t('nav.signIn')}
        </Link>
      )}
      <LanguageSwitch />
    </nav>
  )
}

/**
 * Two buttons rather than a select. With two languages a dropdown hides the choice behind
 * a click, and the whole thing fits in the space the arrow would have taken.
 */
function LanguageSwitch() {
  const { locale, choose } = useLocaleChoice()
  const t = useT()
  const { pathname } = useLocation()
  const navigate = useNavigate()

  function pick(next: Locale) {
    choose(next)
    // A public page has an address per language; staying on the old one would undo the
    // choice on the next reload.
    const found = publicPageAt(pathname)
    if (found) void navigate(localized(found.page.path, next), { replace: true })
  }

  return (
    <span className="langs" role="group" aria-label={t('nav.language')}>
      {LOCALES.map((one) => (
        <button
          className="link-button"
          key={one}
          type="button"
          aria-pressed={one === locale}
          onClick={() => pick(one)}
        >
          {LOCALE_LABEL[one]}
        </button>
      ))}
    </span>
  )
}
