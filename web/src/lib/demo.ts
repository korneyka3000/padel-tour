/**
 * A whole Americano small enough to put on the front page.
 *
 * Four people, one court, three rounds: everybody partners everybody once, which is the
 * format itself rather than a picture of it. The scores are chosen so that the lead changes
 * hands every round. Seats are indexes, so each language brings its own names.
 */

export interface DemoRound {
  teamA: [number, number]
  teamB: [number, number]
  scoreA: number
  scoreB: number
}

export const DEMO_POINTS = 24

export const DEMO_ROUNDS: DemoRound[] = [
  { teamA: [0, 1], teamB: [2, 3], scoreA: 14, scoreB: 10 },
  { teamA: [0, 2], teamB: [1, 3], scoreA: 11, scoreB: 13 },
  { teamA: [0, 3], teamB: [1, 2], scoreA: 15, scoreB: 9 },
]

export interface DemoRow {
  seat: number
  points: number
}

/** The table after the first `played` rounds: each player takes their pair's score. */
export function demoTable(played: number): DemoRow[] {
  const points = [0, 0, 0, 0]
  for (const round of DEMO_ROUNDS.slice(0, played)) {
    for (const seat of round.teamA) points[seat] = (points[seat] ?? 0) + round.scoreA
    for (const seat of round.teamB) points[seat] = (points[seat] ?? 0) + round.scoreB
  }
  return points
    .map((total, seat) => ({ seat, points: total }))
    .toSorted((one, other) => other.points - one.points || one.seat - other.seat)
}
