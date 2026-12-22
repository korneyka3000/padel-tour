import { describe, expect, it } from 'vitest'

import { lastGame, rememberGame } from './lastGame'
import { memory } from './memory'

describe('lastGame', () => {
  it('gives back what was remembered', () => {
    const storage = memory()
    rememberGame({ id: 'one', names: ['Аня'] }, storage)
    rememberGame({ id: 'two', names: ['Боря'] }, storage)
    expect(lastGame(storage)).toEqual({ id: 'two', names: ['Боря'] })
  })

  it.each([null, 'not json', '{}', '{"id":1,"names":[]}', '{"id":"a","names":[1]}'])(
    'treats %s as nothing',
    (stored) => {
      const storage = memory()
      if (stored !== null) storage.setItem('padel:last-game', stored)
      expect(lastGame(storage)).toBeNull()
    },
  )
})
