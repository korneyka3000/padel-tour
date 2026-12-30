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

/** Text as a reader sees it: no tags, no line breaks from the source. */
function visible(html: string): string {
  return html.replaceAll(/<[^>]+>/g, '').replaceAll(/\s+/g, ' ').trim()
}

describe.each(['/americano', '/mexicano'])('the questions on %s', (path) => {
  const landing = publicFile(`${path.slice(1)}/index.html`)

  // Search engines ignore, or penalise, an answer that the reader cannot see on the page.
  it('are the same for a search engine and for a reader', () => {
    const shown = [...landing.matchAll(/<summary>([\s\S]*?)<\/summary>([\s\S]*?)<\/details>/g)].map(
      ([, question = '', answer = '']) => [visible(question), visible(answer)],
    )
    const blocks = [...landing.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)]
    const questions = shown.map(([question, answer]) => ({
      '@type': 'Question',
      name: question,
      acceptedAnswer: { '@type': 'Answer', text: answer },
    }))
    expect(questions.length).toBeGreaterThan(0)
    expect(blocks.map(([, json = '']) => JSON.parse(json) as unknown)).toContainEqual({
      '@context': 'https://schema.org',
      '@type': 'FAQPage',
      inLanguage: 'ru',
      mainEntity: questions,
    })
  })
})

// People print these and play by them, and a typo in one cell spoils somebody's evening.
describe.each([8, 12, 16])('the printed Americano for %i players', (players) => {
  const landing = publicFile('americano/index.html')
  const section = landing.slice(landing.indexOf(`<h3 id="${players}">`))
  const body = /<tbody>([\s\S]*?)<\/tbody>/.exec(section)?.[1] ?? ''
  const rounds = [...body.matchAll(/<tr>([\s\S]*?)<\/tr>/g)].map(([, row = '']) =>
    [...row.matchAll(/<b>(\d+)\+(\d+)<\/b>&nbsp;– <b>(\d+)\+(\d+)<\/b>/g)].map((match) =>
      match.slice(1).map(Number),
    ),
  )
  const everyone = Array.from({ length: players }, (_, index) => index + 1)

  it('puts everybody on a court every round', () => {
    expect(rounds).toHaveLength(players - 1)
    for (const round of rounds) {
      expect(round.flat().toSorted((a, b) => a - b)).toEqual(everyone)
    }
  })

  it('pairs everybody with everybody once and against everybody twice', () => {
    const met = { with: new Map<string, number>(), against: new Map<string, number>() }
    const count = (kind: keyof typeof met, one = 0, other = 0) => {
      const key = [one, other].toSorted((a, b) => a - b).join('-')
      met[kind].set(key, (met[kind].get(key) ?? 0) + 1)
    }
    for (const [a, b, c, d] of rounds.flat()) {
      count('with', a, b)
      count('with', c, d)
      for (const one of [a, b]) for (const other of [c, d]) count('against', one, other)
    }
    const pairs = (players * (players - 1)) / 2
    expect([...met.with.values()]).toEqual(Array.from({ length: pairs }, () => 1))
    expect([...met.against.values()]).toEqual(Array.from({ length: pairs }, () => 2))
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
