/**
 * The dictionary, and the parts of it a type cannot check.
 *
 * TypeScript already guarantees that `en` has every key `ru` does. What it cannot see is
 * whether the placeholders inside a phrase match between the two — swap `{name}` for
 * `{who}` in one language and that language quietly renders the braces.
 */

import { describe, expect, it } from 'vitest'

import { en, ru, translator } from './i18n'
import type { Key } from './i18n'

const say = (failure: unknown) => (failure instanceof Error ? failure.message : 'unknown')

function placeholders(phrase: string): string[] {
  return [...phrase.matchAll(/\{(\w+)\}/g)].map((found) => found[1] ?? '').toSorted()
}

describe('the dictionaries', () => {
  it('agree on which values each phrase expects', () => {
    const disagreeing = (Object.keys(ru) as Key[]).filter(
      (key) => placeholders(ru[key]).join() !== placeholders(en[key]).join(),
    )

    expect(disagreeing).toEqual([])
  })

  it('leave no phrase empty', () => {
    const blank = (Object.keys(ru) as Key[]).filter(
      (key) => ru[key].trim() === '' || en[key].trim() === '',
    )

    expect(blank).toEqual([])
  })
})

describe('counting', () => {
  it('picks the Russian category, of which there are three', () => {
    const t = translator('ru', say)

    expect(t.count('players', 1)).toBe('1 игрок')
    expect(t.count('players', 3)).toBe('3 игрока')
    expect(t.count('players', 8)).toBe('8 игроков')
    // The teens exception, which is where a hand-rolled rule usually goes wrong.
    expect(t.count('players', 11)).toBe('11 игроков')
    expect(t.count('players', 21)).toBe('21 игрок')
  })

  it('picks the English one, of which there are two', () => {
    const t = translator('en', say)

    expect(t.count('players', 1)).toBe('1 player')
    expect(t.count('players', 3)).toBe('3 players')
  })
})

/**
 * Facts the guide states about the engine. Each of these was once wrong on the page while the
 * code was right, and no type notices that.
 */
describe('what the guide promises', () => {
  it.each([ru, en])('does not list the point difference as a tie-break (Р-001)', (words) => {
    expect(words['guide.tieBreak']).not.toMatch(/разниц|difference/i)
  })
})
