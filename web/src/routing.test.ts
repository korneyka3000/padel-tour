/**
 * The one thing about the SPA rewrite that can be wrong without anybody noticing.
 *
 * Everything that is not `/api/` is rewritten to `index.html`, which is what makes a deep
 * link like `/t/<uuid>` work on a refresh. It also catches paths that were never pages —
 * both beacons post under `/_vercel/`, and without an exclusion they get `index.html` back:
 * a 200, nothing in the console, and no data, ever.
 *
 * The config is read rather than duplicated, because a copy of a rule is a second rule.
 */

import { readFileSync } from 'node:fs'

import { describe, expect, it } from 'vitest'

interface Rewrite {
  source: string
  destination: string
}

interface Redirect {
  source: string
  has: { type: string; value: string }[]
  destination: string
  permanent: boolean
}

const config = JSON.parse(
  readFileSync(new URL('../../vercel.json', import.meta.url), 'utf8'),
) as Record<string, unknown> & { redirects: Redirect[]; rewrites: Rewrite[] }

const catchAll = config.rewrites.find((rule) => rule.destination === '/index.html')

/**
 * Vercel validates this file against a schema and refuses anything it does not recognise —
 * including a key added purely to explain a decision, which is how one deploy died. Prose
 * belongs in docs/INFRASTRUCTURE.md; this keeps the file to properties Vercel accepts.
 */
describe('vercel.json', () => {
  const ALLOWED = new Set([
    '$schema',
    'buildCommand',
    'outputDirectory',
    'regions',
    'framework',
    'redirects',
    'rewrites',
    'git',
  ])

  it('carries no property Vercel would reject', () => {
    const unknown = Object.keys(config).filter((key) => !ALLOWED.has(key))

    expect(unknown).toEqual([])
  })
})

describe('the SPA rewrite', () => {
  it('is there at all', () => {
    expect(catchAll).toBeDefined()
  })

  it('leaves the platform and the API alone', () => {
    const pattern = new RegExp(`^${catchAll?.source ?? ''}$`)

    expect(pattern.test('/_vercel/insights/view')).toBe(false)
    expect(pattern.test('/_vercel/speed-insights/vitals')).toBe(false)
    expect(pattern.test('/api/health')).toBe(false)
  })

  it('still sends every real page to the app', () => {
    const pattern = new RegExp(`^${catchAll?.source ?? ''}$`)

    expect(pattern.test('/')).toBe(true)
    expect(pattern.test('/t/019fed76-5a59-7756-bb84-f7fbc06049f6')).toBe(true)
    expect(pattern.test('/g/019fed76-5a59-7756-bb84-f7fbc06049f6/play')).toBe(true)
    expect(pattern.test('/auth/enter')).toBe(true)
  })
})

/**
 * Links with the first address are already in chats, so pages move people along. The API
 * must not: Telegram does not follow a redirect from its webhook, and the bot would go
 * silent.
 */
describe('the redirect from the first address', () => {
  const [move] = config.redirects
  const source = new RegExp(`^${move?.source ?? ''}$`)
  const moved = (path: string) => path.replace(source, move?.destination ?? '')

  it('applies to the first address only', () => {
    expect(config.redirects).toHaveLength(1)
    expect(move?.has).toEqual([{ type: 'host', value: 'yo-padel-tour\\.vercel\\.app' }])
  })

  it('keeps the path', () => {
    const site = 'https://padel-tour.tinyoakslabs.com'

    expect(moved('/')).toBe(`${site}/`)
    expect(moved('/t/019fed76-5a59-7756-bb84-f7fbc06049f6')).toBe(
      `${site}/t/019fed76-5a59-7756-bb84-f7fbc06049f6`,
    )
    expect(moved('/auth/enter')).toBe(`${site}/auth/enter`)
  })

  it('leaves the bot webhook and the platform alone', () => {
    expect(source.test('/api/telegram/webhook')).toBe(false)
    expect(source.test('/api/health')).toBe(false)
    expect(source.test('/_vercel/insights/view')).toBe(false)
  })
})
