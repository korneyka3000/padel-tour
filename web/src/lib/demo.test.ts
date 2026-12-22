/** The front page explains the rules by example, so the example has to obey them. */

import { describe, expect, it } from 'vitest'

import { DEMO_POINTS, DEMO_ROUNDS, demoTable } from './demo'

describe('the demo tournament', () => {
  it('is a real Americano: every pair partners exactly once', () => {
    const pairs = DEMO_ROUNDS.flatMap(({ teamA, teamB }) => [teamA, teamB]).map((pair) =>
      pair.toSorted((one, other) => one - other).join('-'),
    )
    expect(pairs.toSorted()).toEqual(['0-1', '0-2', '0-3', '1-2', '1-3', '2-3'])
  })

  it('plays every match to the same total', () => {
    for (const { scoreA, scoreB } of DEMO_ROUNDS) expect(scoreA + scoreB).toBe(DEMO_POINTS)
  })

  it('gives each player the score of their pair, round after round', () => {
    expect(demoTable(1).map((row) => row.points)).toEqual([14, 14, 10, 10])
    expect(demoTable(2)[0]).toEqual({ seat: 1, points: 27 })
    expect(demoTable(3)).toEqual([
      { seat: 0, points: 40 },
      { seat: 3, points: 38 },
      { seat: 1, points: 36 },
      { seat: 2, points: 30 },
    ])
  })
})
