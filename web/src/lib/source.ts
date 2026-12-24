/**
 * Which link brought this visitor: `?src=story`, `?src=podium`, an ad's tag.
 *
 * First touch wins and is kept in `localStorage`. The question it answers is "which channel
 * found this person", and a later visit through some other link — the group's own share link,
 * typically — would otherwise overwrite the answer with the least interesting one. The tag is
 * only ever sent when a group is created; the server cleans it, so nothing here validates
 * beyond length.
 */

const KEY = 'padel:source'
const MAX = 32

export function rememberSource(search: string, storage: Storage = localStorage): void {
  const tag = new URLSearchParams(search).get('src')?.trim()
  if (!tag) return
  try {
    if (!storage.getItem(KEY)) storage.setItem(KEY, tag.slice(0, MAX))
  } catch {
    // Private mode, or storage switched off. Not knowing the source is fine.
  }
}

export function source(storage?: Storage): string | null {
  try {
    // Reached for inside the `try`: there is no storage at all while the build renders pages.
    return (storage ?? localStorage).getItem(KEY)
  } catch {
    return null
  }
}
