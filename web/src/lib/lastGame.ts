/**
 * The tournament this browser started without signing in, so there is a way back to it.
 *
 * Only a convenience: the right to enter scores is the session cookie, and forgetting this
 * loses the shortcut and the typed names, never the tournament.
 */

const KEY = 'padel:last-game'

export interface LastGame {
  id: string
  names: string[]
}

export function rememberGame(game: LastGame, storage: Storage = localStorage): void {
  try {
    storage.setItem(KEY, JSON.stringify(game))
  } catch {
    // Storage switched off: the page they are on still works, and its address can be kept.
  }
}

export function lastGame(storage?: Storage): LastGame | null {
  try {
    // Reached for inside the `try`: there is no storage at all while the build renders pages.
    const raw: unknown = JSON.parse((storage ?? localStorage).getItem(KEY) ?? 'null')
    return isGame(raw) ? raw : null
  } catch {
    return null
  }
}

function isGame(raw: unknown): raw is LastGame {
  return (
    typeof raw === 'object' &&
    raw !== null &&
    'id' in raw &&
    typeof raw.id === 'string' &&
    'names' in raw &&
    Array.isArray(raw.names) &&
    raw.names.every((name) => typeof name === 'string')
  )
}
