/**
 * Where a launch goes.
 *
 * `?startapp=` is the only thing Telegram passes through, so destinations are encoded into
 * it. A malformed one has to land somewhere sensible rather than on a broken route — the
 * value comes from a chat message, and chat messages get edited by hand.
 */

import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'

import { describe, expect, it } from 'vitest'

import { launchDestination } from './telegram'

const ID = '019fed76-5a59-7756-bb84-f7fbc06049f6'

describe('launchDestination', () => {
  it('opens a tournament', () => {
    expect(launchDestination(`t_${ID}`)).toBe(`/t/${ID}`)
  })

  it('opens a group', () => {
    expect(launchDestination(`g_${ID}`)).toBe(`/g/${ID}`)
  })

  it('falls back home when there is no parameter', () => {
    expect(launchDestination(undefined)).toBe('/')
    expect(launchDestination('')).toBe('/')
  })

  it('falls back home rather than routing to nonsense', () => {
    expect(launchDestination('nonsense')).toBe('/')
    expect(launchDestination('t_')).toBe('/')
    expect(launchDestination('x_' + ID)).toBe('/')
  })
})

/** The check in `index.html`, run against a pretend browser. Says whether it left its mark. */
function marked(browser: { hash?: string; kept?: string; proxy?: object }): boolean {
  const html = readFileSync(new URL('../../index.html', import.meta.url), 'utf8')
  const check = /<script>([\s\S]*?)<\/script>/.exec(html)?.[1] ?? ''
  let mark = false
  runInNewContext(check, {
    location: { hash: browser.hash ?? '' },
    window: { TelegramWebviewProxy: browser.proxy },
    sessionStorage: { getItem: () => browser.kept ?? null },
    document: { documentElement: { setAttribute: () => (mark = true) } },
  })
  return mark
}

describe('telling a Mini App from a browser', () => {
  it('knows a launch by its address', () => {
    expect(marked({ hash: '#tgWebAppData=user%3D1&tgWebAppVersion=9.1' })).toBe(true)
  })

  it('still knows after the address has changed and the page is reloaded', () => {
    expect(marked({ kept: '{"tgWebAppPlatform":"ios"}' })).toBe(true)
    expect(marked({ proxy: {} })).toBe(true)
  })

  it('leaves an ordinary visitor alone', () => {
    expect(marked({})).toBe(false)
    expect(marked({ hash: '#guide.scoring' })).toBe(false)
    // What the script left behind while it was still loaded for everybody.
    expect(marked({ kept: '{}' })).toBe(false)
  })
})

it('no page loads anything from telegram.org by itself', () => {
  const html = readFileSync(new URL('../../index.html', import.meta.url), 'utf8')
  expect(html).not.toMatch(/src="https:\/\/telegram\.org/)
})
