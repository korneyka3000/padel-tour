import { describe, expect, it } from 'vitest'

import { memory } from './memory'
import { rememberSource, source } from './source'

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
