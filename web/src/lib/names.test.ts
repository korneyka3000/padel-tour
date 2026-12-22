import { describe, expect, it } from 'vitest'

import { parseNames } from './names'

describe('parseNames', () => {
  it('takes a name per line, or a line with commas', () => {
    expect(parseNames('Аня\nБоря, Вика;Гена').names).toEqual(['Аня', 'Боря', 'Вика', 'Гена'])
  })

  it('drops the numbering a chat list comes with', () => {
    expect(parseNames('1. Аня\n2) Боря\n- Вика\n• Гена').names).toEqual([
      'Аня',
      'Боря',
      'Вика',
      'Гена',
    ])
  })

  it('leaves digits and dashes inside a name alone', () => {
    expect(parseNames('Анна-Мария\nСаша 2').names).toEqual(['Анна-Мария', 'Саша 2'])
  })

  it('ignores blank lines and trailing commas', () => {
    expect(parseNames('\nАня,\n\n  \n').names).toEqual(['Аня'])
  })

  it('points at a name that is there twice, whatever its case', () => {
    expect(parseNames('Аня\nБоря\nаня').repeated).toBe('аня')
    expect(parseNames('Аня\nБоря').repeated).toBeNull()
  })
})
