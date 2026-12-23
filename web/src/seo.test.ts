/**
 * The files a search engine reads before it ever runs the app.
 *
 * None of them is part of the bundle, so nothing else checks them: a sitemap entry that
 * points at a page that is gone, or a landing link that lost its source tag, fails only as
 * a quiet zero in the Growth panel weeks later.
 */

import { existsSync, readFileSync } from 'node:fs'

import { describe, expect, it } from 'vitest'

const SITE = 'https://padel-tour.tinyoakslabs.com'

function publicFile(path: string): string {
  return readFileSync(new URL(`../public/${path}`, import.meta.url), 'utf8')
}

const app = readFileSync(new URL('./App.tsx', import.meta.url), 'utf8')
const landing = publicFile('americano/index.html')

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

describe('sitemap.xml', () => {
  it('lists only paths that exist as a static page or an app route', () => {
    const paths = sitemapPaths()
    expect(paths).toContain('/americano')
    for (const path of paths) {
      const asStatic = new URL(`../public${path}/index.html`, import.meta.url)
      const asRoute = app.includes(`path="${path}"`)
      expect(existsSync(asStatic) || asRoute, `${path} is neither a file nor a route`).toBe(true)
    }
  })
})

describe('the americano landing page', () => {
  it('has what a result snippet is built from', () => {
    expect(landing).toMatch(/<title>[^<]*американо[^<]*<\/title>/i)
    expect(landing).toMatch(/<meta\s+name="description"\s+content="[^"]{50,}"/)
    expect(landing).toContain(`<link rel="canonical" href="${SITE}/americano" />`)
    expect(landing).toMatch(/<h1>[^<]+<\/h1>/)
  })

  it('tags every way out so the Growth panel can count search', () => {
    const links = [...landing.matchAll(/href="([^"]+)"/g)].map(([, href = '']) => href)
    const outbound = links.filter((href) => href.startsWith('https://t.me/') || href.startsWith('/'))
    const untagged = outbound.filter(
      (href) => !href.startsWith('/icon') && !href.startsWith('/apple') && !/src(=|_)seo/.test(href),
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
