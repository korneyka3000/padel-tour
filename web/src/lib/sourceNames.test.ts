import { describe, expect, it } from 'vitest'

import { translator } from './i18n'
import { sourceName } from './sourceNames'

const t = translator('en', () => '')

describe('a source in the Growth panel', () => {
  it('names our own links in words', () => {
    expect(sourceName('site', t)).toBe('Our website')
    expect(sourceName('podium', t)).toBe('Winners card in a chat')
    expect(sourceName('results', t)).toBe('Final table in a chat')
    expect(sourceName(null, t)).toBe('Unknown')
  })

  it('keeps the channel of a tournament started without signing in', () => {
    expect(sourceName('guest', t)).toBe('Website, without sign-in')
    expect(sourceName('guest_podium', t)).toBe('Website, without sign-in · Winners card in a chat')
  })

  it('shows any other tag as it was written', () => {
    expect(sourceName('tlgme', t)).toBe('tlgme')
  })
})
