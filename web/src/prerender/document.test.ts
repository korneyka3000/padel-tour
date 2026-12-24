/** What a reader that does not run the app gets, made from the real `index.html`. */

import { readFileSync } from 'node:fs'

import { describe, expect, it } from 'vitest'

import { LOCALES } from '../lib/i18n'
import { PUBLIC_PAGES, SITE_URL, localized } from '../lib/publicPages'
import { pageDocument, shellDocument } from './document'

const template = readFileSync(new URL('../../index.html', import.meta.url), 'utf8')

const CASES = PUBLIC_PAGES.flatMap((page) =>
  LOCALES.map((locale) => ({ page, locale, address: localized(page.path, locale) })),
)

describe.each(CASES)('$address without JavaScript', ({ page, locale, address }) => {
  const html = pageDocument(template, page, locale)

  it('has its text, in its language', () => {
    expect(html).toMatch(/<h1[^>]*>[^<]+<\/h1>/)
    expect(html).toContain(`<html lang="${locale}">`)
    expect(html).toContain(locale === 'ru' ? 'Написать нам' : 'Write to us')
  })

  it('has a head of its own', () => {
    expect(html).toContain(`<title>${page.title[locale]}</title>`)
    expect(html).toContain(`<link rel="canonical" href="${SITE_URL}${address}" />`)
    expect(html).toContain(`hreflang="ru" href="${SITE_URL}${localized(page.path, 'ru')}"`)
    expect(html).toContain(`hreflang="en" href="${SITE_URL}${localized(page.path, 'en')}"`)
    expect(html).not.toContain('noindex')
  })
})

describe('the front page in English', () => {
  it('links to English pages', () => {
    const [home] = PUBLIC_PAGES
    if (!home) throw new Error('no pages')
    const html = pageDocument(template, home, 'en')
    expect(html).toContain('href="/en/guide"')
    expect(html).toContain('href="/en/play"')
    expect(html).not.toContain('href="/guide"')
  })
})

describe('the shell for everything else', () => {
  it('is empty and stays out of search', () => {
    const html = shellDocument(template)
    expect(html).toContain('<div id="root"></div>')
    expect(html).toContain('<meta name="robots" content="noindex" />')
    expect(html).not.toContain('rel="canonical"')
  })
})

it('refuses an index.html it no longer understands', () => {
  expect(() => shellDocument('<html></html>')).toThrow('exactly once')
})
