/** Finding one person among everyone, for the admin list. */

import type { AccountRow } from './api'

/** The most the API gives in one answer. */
const PAGE = 100

type LoadPage = (limit: number, offset: number) => Promise<AccountRow[]>

/** Everyone, however many pages that takes: a search over the first page would miss people. */
export async function everyone(load: LoadPage, found: AccountRow[] = []): Promise<AccountRow[]> {
  const page = await load(PAGE, found.length)
  const known = new Set(found.map((person) => person.id))
  const all = [...found, ...page.filter((person) => !known.has(person.id))]
  // A page with nothing new also ends it: somebody signing up meanwhile shifts the pages.
  return page.length < PAGE || all.length === found.length ? all : everyone(load, all)
}

/** How somebody signs in, in words: the address itself, or which Telegram account. */
export function signsInWith(person: AccountRow): string {
  return person.identities
    .map((way) => (way.provider === 'telegram' ? `Telegram ${way.external_id}` : way.external_id))
    .join(' · ')
}

/** People whose name, way in, or name or group on a roster contains the text. */
export function matching(people: AccountRow[], query: string): AccountRow[] {
  const wanted = query.trim().toLowerCase()
  if (!wanted) return people
  return people.filter((person) =>
    [
      person.display_name ?? '',
      signsInWith(person),
      ...person.players.flatMap((player) => [player.name, player.group_name]),
    ].some((text) => text.toLowerCase().includes(wanted)),
  )
}
