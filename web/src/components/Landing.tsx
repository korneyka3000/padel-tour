/**
 * The front page for somebody who has never heard of this.
 *
 * In order: what it is and the button that starts it, what it looks like in play, how to
 * begin, and the way in without Telegram. Telegram leads because that is where a group
 * already is, and because the bot needs no sign-up while the site does.
 */

import { Link } from 'react-router'

import { lastGame } from '../lib/lastGame'
import { localized } from '../lib/publicPages'
import { BotLinks } from './BotLinks'
import { Demo } from './Demo'
import { useT } from './Locale'

export function Landing() {
  const t = useT()
  const game = lastGame()
  return (
    <>
      <header>
        <h1 className="title landing-title">{t('landing.title')}</h1>
        <p className="landing-lede">{t('landing.lede')}</p>
        <BotLinks />
        <p className="landing-more">
          {t('landing.orHere')}{' '}
          <Link className="text-link" to={localized('/play', t.locale)}>
            {t('landing.play')}
          </Link>
        </p>
        {game && (
          <p className="landing-more">
            <Link className="text-link" to={`/t/${game.id}`}>
              {t('landing.resume')}
            </Link>
          </p>
        )}
      </header>

      <Demo />

      <section className="section" aria-labelledby="start-heading">
        <h2 className="landing-heading" id="start-heading">
          {t('landing.start')}
        </h2>
        <ol className="steps">
          <li>{t('landing.step1')}</li>
          <li>
            <span>
              {t('landing.step2')} <code>{t('landing.step2Command')}</code>
            </span>
          </li>
          <li>{t('landing.step3')}</li>
        </ol>
        <p className="landing-more">
          <Link className="text-link" to={localized('/guide', t.locale)}>
            {t('landing.guide')}
          </Link>
        </p>
      </section>

      <section className="section" aria-labelledby="web-heading">
        <h2 className="landing-heading" id="web-heading">
          {t('landing.web')}
        </h2>
        <p className="subtitle">{t('landing.webBody')}</p>
        <div className="actions">
          <Link className="button" to={localized('/play', t.locale)}>
            {t('landing.webPlay')}
          </Link>
          <Link className="button button-quiet" to="/sign-in">
            {t('landing.webSignIn')}
          </Link>
        </div>
      </section>
    </>
  )
}
