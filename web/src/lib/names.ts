/**
 * Reading a list of players the way people already have one: a message copied from a chat.
 *
 * One per line, or separated by commas, with or without "1." and dashes in front.
 */

export interface Names {
  names: string[]
  /** The first name that is there twice, ignoring case. The server refuses those. */
  repeated: string | null
}

const BULLET = /^\s*(?:\d+\s*[.)]|[-–—•*])\s*/

export function parseNames(text: string): Names {
  const names = text
    .split(/[\n,;]/)
    .map((piece) => piece.replace(BULLET, '').trim())
    .filter((name) => name !== '')

  const seen = new Set<string>()
  let repeated: string | null = null
  for (const name of names) {
    const key = name.toLowerCase()
    if (seen.has(key)) repeated ??= name
    seen.add(key)
  }
  return { names, repeated }
}
