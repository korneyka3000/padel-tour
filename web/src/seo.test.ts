/**
 * The files a search engine reads before it ever runs the app.
 *
 * None of them is part of the bundle, so nothing else checks them: a sitemap entry that
 * points at a page that is gone, or a landing link that lost its source tag, fails only as
 * a quiet zero in the Growth panel weeks later.
 */

import { existsSync, readFileSync } from 'node:fs'

import { describe, expect, it } from 'vitest'

import { LOCALES } from './lib/i18n'
import { PUBLIC_PAGES, SITE_URL, localized } from './lib/publicPages'

const SITE = SITE_URL

/** The hand-written pages, each in both languages. */
const LANDINGS = ['/americano', '/mexicano', '/en/americano', '/en/mexicano']

function publicFile(path: string): string {
  return readFileSync(new URL(`../public/${path}`, import.meta.url), 'utf8')
}


/** Paths listed in the sitemap, as served. */
function sitemapPaths(): string[] {
  const xml = publicFile('sitemap.xml')
  return [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map(([, loc = '']) => {
    expect(loc.startsWith(SITE)).toBe(true)
    return loc.slice(SITE.length)
  })
}

describe('robots.txt', () => {
  it('points crawlers at the sitemap', () => {
    expect(publicFile('robots.txt')).toContain(`Sitemap: ${SITE}/sitemap.xml`)
  })
})

describe('the proof of ownership', () => {
  // Losing it is silent: the search consoles just stop showing the site a while later.
  it('is on the front page and in the Yandex file', () => {
    const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8')
    expect(html).toMatch(/<meta name="google-site-verification" content="[\w-]{43}" \/>/)

    const code = /<meta name="yandex-verification" content="(\w{16})" \/>/.exec(html)?.[1] ?? ''
    expect(publicFile(`yandex_${code}.html`)).toContain(`Verification: ${code}`)
  })
})

describe('sitemap.xml', () => {
  it('lists every page there is, and nothing else', () => {
    const pages = PUBLIC_PAGES.flatMap((page) => LOCALES.map((one) => localized(page.path, one)))
    expect(sitemapPaths().toSorted()).toEqual([...pages, ...LANDINGS].toSorted())
    const missing = LANDINGS.filter(
      (path) => !existsSync(new URL(`../public${path}/index.html`, import.meta.url)),
    )
    expect(missing).toEqual([])
  })
})

describe.each(LANDINGS)('the landing page %s', (path) => {
  const landing = publicFile(`${path.slice(1)}/index.html`)
  const russian = path.replace('/en/', '/')
  it('has what a result snippet is built from', () => {
    expect(landing).toMatch(/<title>[^<]*(американо|мексикано|americano|mexicano)[^<]*<\/title>/i)
    expect(landing).toMatch(/<meta\s+name="description"\s+content="[^"]{50,}"/)
    expect(landing).toContain(`<link rel="canonical" href="${SITE}${path}" />`)
    expect(landing).toContain(`<html lang="${path === russian ? 'ru' : 'en'}">`)
    expect(landing).toMatch(/<h1>[^<]+<\/h1>/)
  })

  it('names its twin in the other language', () => {
    expect(landing).toContain(`hreflang="ru" href="${SITE}${russian}"`)
    expect(landing).toContain(`hreflang="en" href="${SITE}/en${russian}"`)
  })

  it('tags every way out so the Growth panel can count search', () => {
    const links = [...landing.matchAll(/href="([^"]+)"/g)].map(([, href = '']) => href)
    const outbound = links.filter((href) => href.startsWith('https://t.me/') || href.startsWith('/'))
    const untagged = outbound.filter(
      (href) =>
        href !== '/seo.css' && !href.startsWith('/icon') && !href.startsWith('/apple') && !/src(=|_)seo/.test(href),
    )
    expect(outbound.length).toBeGreaterThan(0)
    expect(untagged).toEqual([])
  })

  it('carries structured data that parses', () => {
    const blocks = [...landing.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)]
    expect(blocks.length).toBeGreaterThan(0)
    for (const [, json = ''] of blocks) {
      expect(() => JSON.parse(json) as unknown).not.toThrow()
    }
  })
})
