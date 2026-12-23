/** What a tournament is played by: the format, the match total, and how a Mexicano pairs up. */

import type { Format, PairingPattern, Rules as RuleValues } from '../lib/api'
import type { Key } from '../lib/i18n'
import { useT } from './Locale'

const POINTS = [16, 21, 24, 32]

interface Option<T> {
  value: T
  /** Keyed rather than worded. Absent for numbers, which read the same in every language. */
  label?: Key
  hint?: Key
}

const FORMATS: Option<Format>[] = [
  { value: 'americano', label: 'format.americano', hint: 'draw.americanoHint' },
  { value: 'mexicano', label: 'format.mexicano', hint: 'draw.mexicanoHint' },
]

const PATTERNS: Option<PairingPattern>[] = [
  { value: 'crossover', label: 'draw.crossover', hint: 'draw.crossoverHint' },
  { value: 'split', label: 'draw.split', hint: 'draw.splitHint' },
  { value: 'top_heavy', label: 'draw.topHeavy', hint: 'draw.topHeavyHint' },
]

export const DEFAULT_RULES: RuleValues = {
  format: 'americano',
  points_per_match: 24,
  pairing_pattern: 'crossover',
  rounds: 5,
}

export function Rules({
  value,
  onChange,
}: {
  value: RuleValues
  onChange: (value: RuleValues) => void
}) {
  const t = useT()
  return (
    <section className="section" aria-labelledby="rules-heading">
      <div className="section-head">
        <h2 id="rules-heading">{t('draw.rules')}</h2>
      </div>

      <Choice
        label="draw.format"
        options={FORMATS}
        value={value.format}
        onChange={(format) => onChange({ ...value, format })}
      />

      <Choice
        label="draw.matchTo"
        options={POINTS.map((points) => ({ value: points }))}
        value={value.points_per_match}
        onChange={(points) => onChange({ ...value, points_per_match: points })}
      />

      {value.format === 'mexicano' && (
        <>
          <Choice
            label="draw.pairs"
            options={PATTERNS}
            value={value.pairing_pattern}
            onChange={(pattern) => onChange({ ...value, pairing_pattern: pattern })}
          />
          <label className="field">
            <span className="field-label">{t('draw.rounds')}</span>
            <input
              className="field-input"
              type="number"
              inputMode="numeric"
              min={1}
              max={40}
              value={value.rounds}
              onChange={(event) => onChange({ ...value, rounds: Number(event.target.value) })}
            />
          </label>
        </>
      )}
    </section>
  )
}

function Choice<T extends string | number>({
  label,
  options,
  value,
  onChange,
}: {
  label: Key
  options: Option<T>[]
  value: T
  onChange: (value: T) => void
}) {
  const t = useT()
  return (
    <fieldset className="choice">
      <legend className="field-label">{t(label)}</legend>
      <div className="choice-options">
        {options.map((option) => (
          <button
            className={`pick${option.value === value ? ' is-picked' : ''}`}
            key={String(option.value)}
            type="button"
            aria-pressed={option.value === value}
            onClick={() => onChange(option.value)}
          >
            {option.label ? t(option.label) : option.value}
            {option.hint && <span className="pick-hint">{t(option.hint)}</span>}
          </button>
        ))}
      </div>
    </fieldset>
  )
}
