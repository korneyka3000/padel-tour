/** A small finished tournament to step through, so a stranger sees the thing before joining it. */

import { useState } from 'react'

import { DEMO_ROUNDS, demoTable } from '../lib/demo'
import { CourtBox } from './Court'
import { useT } from './Locale'

export function Demo() {
  const t = useT()
  const [index, setIndex] = useState(0)
  const round = DEMO_ROUNDS[index]
  if (!round) return null

  const names = [t('demo.player1'), t('demo.player2'), t('demo.player3'), t('demo.player4')]
  const named = ([one, other]: [number, number]): [string, string] => [
    names[one] ?? '',
    names[other] ?? '',
  ]

  return (
    <section className="section" aria-labelledby="demo-heading">
      <h2 className="landing-heading" id="demo-heading">
        {t('demo.title')}
      </h2>
      <p className="subtitle">{t('demo.body')}</p>

      <div className="demo-rounds">
        {DEMO_ROUNDS.map((_, at) => (
          <button
            className="demo-round"
            // The rounds are a constant list that never reorders.
            key={`round-${at + 1}`}
            type="button"
            aria-pressed={at === index}
            onClick={() => setIndex(at)}
          >
            {t('demo.round', { round: at + 1 })}
          </button>
        ))}
      </div>

      <div className="demo">
        <CourtBox
          key={index}
          index={0}
          match={{
            court: 1,
            team_a: named(round.teamA),
            team_b: named(round.teamB),
            score_a: round.scoreA,
            score_b: round.scoreB,
            team_a_ids: ['', ''],
            team_b_ids: ['', ''],
          }}
        />
        <table className="table" aria-live="polite">
          <caption className="demo-caption">{t('demo.after', { round: index + 1 })}</caption>
          <thead className="visually-hidden">
            <tr>
              <th scope="col">{t('standings.place')}</th>
              <th scope="col">{t('standings.player')}</th>
              <th scope="col">{t('standings.points')}</th>
            </tr>
          </thead>
          <tbody>
            {demoTable(index + 1).map((row, at) => (
              <tr key={row.seat}>
                <td className="rank">{at + 1}</td>
                <td className="name">{names[row.seat]}</td>
                <td className="points">{row.points}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
