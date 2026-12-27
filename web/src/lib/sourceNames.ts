/**
 * What a source tag is called in the Growth panel.
 *
 * The tag itself is a word from a link, chosen to be short. The ones our own buttons carry
 * get a name here; anything else is a tag somebody put on an ad or a listing, and its own
 * name is the best one there is.
 */

import type { Key } from './i18n'

const KNOWN: ReadonlyMap<string, Key> = new Map([
  ['site', 'growth.from.site'],
  ['podium', 'growth.from.podium'],
  ['results', 'growth.from.results'],
])

/** `GUEST_SOURCE` on the server: a tournament started on the site without signing in. */
const GUEST = 'guest'

export function sourceName(tag: string | null, t: (key: Key) => string): string {
  if (tag === null) return t('growth.noSource')
  if (tag === GUEST) return t('growth.from.guest')
  if (tag.startsWith(`${GUEST}_`)) {
    return `${t('growth.from.guest')} · ${sourceName(tag.slice(GUEST.length + 1), t)}`
  }
  const known = KNOWN.get(tag)
  return known ? t(known) : tag
}
