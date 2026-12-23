/**
 * What somebody running a tournament without an account needs to be told.
 *
 * Two things they cannot guess: the link they send is only for looking, and the right to
 * enter scores lives in this one browser. Signing in is offered as the way to keep it.
 */

import { Link } from 'react-router'

import { rememberDestination } from '../lib/auth'
import { CopyLink } from './CopyLink'
import { useT } from './Locale'

export function GuestPanel({ finished }: { finished: boolean }) {
  const t = useT()
  const link = `${window.location.origin}${window.location.pathname}`

  return (
    <section className="section guest" aria-labelledby="guest-heading">
      <h2 className="landing-heading" id="guest-heading">
        {t(finished ? 'guest.shareResult' : 'guest.share')}
      </h2>
      <CopyLink link={link} label={t('guest.link')} />
      <p className="subtitle">
        {t(finished ? 'guest.keepResult' : 'guest.onlyHere')}{' '}
        <Link
          className="text-link"
          to="/sign-in"
          onClick={() => rememberDestination(window.location.pathname)}
        >
          {t('guest.signIn')}
        </Link>
      </p>
      {finished && (
        <div className="actions">
          <Link className="button" to="/play">
            {t('guest.again')}
          </Link>
        </div>
      )}
    </section>
  )
}
