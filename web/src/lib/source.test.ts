import { describe, expect, it } from 'vitest'

import { rememberSource, source } from './source'

function memory(): Storage {
  const data = new Map<string, string>()
  return {
    get length() {
      return data.size
    },
    clear: () => data.clear(),
    getItem: (key) => data.get(key) ?? null,
    key: (index) => [...data.keys()][index] ?? null,
    removeItem: (key) => void data.delete(key),
    setItem: (key, value) => void data.set(key, value),
  }
}

describe('source', () => {
  it('remembers the tag of the first link', () => {
    const storage = memory()
    rememberSource('?src=story', storage)
    rememberSource('?src=podium', storage)
    expect(source(storage)).toBe('story')
  })

  it('ignores a visit without a tag', () => {
    const storage = memory()
    rememberSource('?x=1', storage)
    rememberSource('?src=%20%20', storage)
    expect(source(storage)).toBeNull()
  })

  it('cuts a long tag', () => {
    const storage = memory()
    rememberSource(`?src=${'a'.repeat(100)}`, storage)
    expect(source(storage)).toHaveLength(32)
  })
})
