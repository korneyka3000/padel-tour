/**
 * What this is and how it works, for somebody who has just been handed a link.
 *
 * The bot's `/help` answers what to press while standing on a court. This answers the things
 * that need more than a chat message and a spare hand: what the two formats actually differ
 * in, why the table is won on points rather than wins, and who is allowed to do what.
 *
 * Reachable without signing in, on purpose: the front page points at it, and it ends with the
 * same way into the bot, because whoever reads this far has decided.
 */

import { Link } from 'react-router'

import { BotLinks } from '../components/BotLinks'
import { useT } from '../components/Locale'
import type { Key } from '../lib/i18n'
import { localized } from '../lib/publicPages'

/** A heading and its paragraphs. Flat on purpose — a guide with nested sections is a manual. */
const SECTIONS: { heading: Key; body: Key[] }[] = [
  { heading: 'guide.flow', body: ['guide.flow1', 'guide.flow2', 'guide.flow3', 'guide.flow4'] },
  { heading: 'guide.formats', body: ['guide.americano', 'guide.mexicano'] },
  { heading: 'guide.scoring', body: ['guide.scoringBody', 'guide.tieBreak'] },
  { heading: 'guide.who', body: ['guide.whoOwner', 'guide.whoOrganiser', 'guide.whoPlayer', 'guide.whoAway', 'guide.whoGuest'] },
  { heading: 'guide.invites', body: ['guide.invitesBody'] },
  { heading: 'guide.data', body: ['guide.dataBody', 'guide.dataContact'] },
]

/** Numbered, because these four happen in order and the order is the whole answer. */
const NUMBERED: Key = 'guide.flow'

export function GuidePage() {
  const t = useT()

  return (
    <>
      <Link className="back" to={localized('/', t.locale)}>
        {t('nav.home')}
      </Link>

      <header>
        <p className="eyebrow">Padel Tour</p>
        <h1 className="title">{t('guide.title')}</h1>
        <p className="subtitle">{t('guide.lede')}</p>
      </header>

      {SECTIONS.map((section) => (
        <section className="section prose" key={section.heading} aria-labelledby={section.heading}>
          <div className="section-head">
            <h2 id={section.heading}>{t(section.heading)}</h2>
          </div>
          {section.heading === NUMBERED ? (
            <ol className="steps">
              {section.body.map((line) => (
                <li key={line}>{t(line)}</li>
              ))}
            </ol>
          ) : (
            section.body.map((line) => <p key={line}>{t(line)}</p>)
          )}
          {section.heading === 'guide.formats' && <FormatPages />}
        </section>
      ))}

      <div className="section">
        <BotLinks />
      </div>
    </>
  )
}

/** Plain links, not `Link`: these two are files of their own, outside the app. */
function FormatPages() {
  const t = useT()
  const folder = t.locale === 'en' ? '/en' : ''
  return (
    <p>
      <a className="text-link" href={`${folder}/americano`}>
        {t('guide.moreAmericano')}
      </a>
      <br />
      <a className="text-link" href={`${folder}/mexicano`}>
        {t('guide.moreMexicano')}
      </a>
    </p>
  )
}
