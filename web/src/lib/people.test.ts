import { describe, expect, it } from 'vitest'

import type { AccountRow } from './api'
import { everyone, matching, signsInWith } from './people'

function person(id: string, changes: Partial<AccountRow> = {}): AccountRow {
  return {
    id,
    display_name: null,
    created_at: '2026-12-01T10:00:00Z',
    identities: [],
    players: [],
    last_seen: null,
    is_admin: false,
    ...changes,
  }
}

const anna = person('a', {
  display_name: 'Anna',
  identities: [{ provider: 'telegram', external_id: '1001' }],
  players: [{ id: 'p', name: 'Анюта', group_name: 'Friday padel' }],
})
const boris = person('b', { identities: [{ provider: 'email', external_id: 'boris@example.com' }] })

describe('searching people', () => {
  it.each(['ann', ' ANNA ', '1001', 'аНЮта', 'friday'])('finds Anna by "%s"', (query) => {
    expect(matching([anna, boris], query)).toEqual([anna])
  })

  it('finds somebody with no name by their address', () => {
    expect(matching([anna, boris], 'boris@')).toEqual([boris])
  })

  it('shows everyone until something is typed, and nobody when nothing fits', () => {
    expect(matching([anna, boris], ' ')).toEqual([anna, boris])
    expect(matching([anna, boris], 'zzz')).toEqual([])
  })
})

describe('how somebody signs in', () => {
  it('names Telegram and leaves an address as it is', () => {
    expect(signsInWith(anna)).toBe('Telegram 1001')
    expect(signsInWith(boris)).toBe('boris@example.com')
  })
})

describe('loading everyone', () => {
  const many = Array.from({ length: 230 }, (_, index) => person(String(index)))

  it('goes on until the pages run out', async () => {
    const all = await everyone((limit, offset) =>
      Promise.resolve(many.slice(offset, offset + limit)),
    )

    expect(all).toHaveLength(230)
  })

  it('stops, without repeats, when a page brings nobody new', async () => {
    const all = await everyone(() => Promise.resolve(many.slice(0, 100)))

    expect(all).toHaveLength(100)
  })
})
