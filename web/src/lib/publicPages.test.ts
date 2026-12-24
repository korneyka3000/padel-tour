import { describe, expect, it } from 'vitest'

import { PUBLIC_PAGES, localized, openingLocale, publicPageAt } from './publicPages'

const NOTHING = { stored: null, telegram: null, browser: 'ru-RU' }

describe('public addresses', () => {
  it('lead back to the page and language they were made from', () => {
    for (const page of PUBLIC_PAGES) {
      for (const locale of ['ru', 'en'] as const) {
        expect(publicPageAt(localized(page.path, locale))).toEqual({ page, locale })
      }
    }
  })

  it('survive a trailing slash', () => {
    expect(publicPageAt('/en/')?.locale).toBe('en')
    expect(publicPageAt('/guide/')?.page.path).toBe('/guide')
  })

  it('do not include the rest of the app', () => {
    expect(publicPageAt('/t/1')).toBeNull()
    expect(publicPageAt('/en/t/1')).toBeNull()
  })
})

describe('the language a page opens in', () => {
  it('is the address, for a crawler that says it wants English', () => {
    const crawler = { ...NOTHING, browser: 'en-US' }
    expect(openingLocale('/', crawler)).toBe('ru')
    expect(openingLocale('/guide', crawler)).toBe('ru')
    expect(openingLocale('/en/guide', crawler)).toBe('en')
  })

  it('is English on an English address even for somebody who chose Russian', () => {
    expect(openingLocale('/en', { ...NOTHING, stored: 'ru', telegram: 'ru' })).toBe('en')
  })

  it('follows a choice, then Telegram, on a Russian address', () => {
    expect(openingLocale('/', { ...NOTHING, stored: 'en' })).toBe('en')
    expect(openingLocale('/', { ...NOTHING, telegram: 'en' })).toBe('en')
    expect(openingLocale('/', { ...NOTHING, stored: 'ru', telegram: 'en' })).toBe('ru')
  })

  it('is the browser’s on a tournament', () => {
    expect(openingLocale('/t/1', { ...NOTHING, browser: 'en-GB' })).toBe('en')
    expect(openingLocale('/t/1', { ...NOTHING, browser: 'fr-FR' })).toBe('ru')
    expect(openingLocale('/t/1', { ...NOTHING, stored: 'klingon', browser: 'en-US' })).toBe('en')
  })
})
