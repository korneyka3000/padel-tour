/**
 * A public page as finished HTML, for readers that do not run the app.
 *
 * The same components the browser runs, rendered once at build time into a copy of
 * `index.html` whose head is about this page. The bundle then renders over it as usual.
 */

import { renderToString } from 'react-dom/server'
import { StaticRouter } from 'react-router'

import { Frame } from '../App'
import { LocaleProvider } from '../components/Locale'
import { SessionProvider } from '../components/SessionProvider'
import type { Locale } from '../lib/i18n'
import { SITE_URL, localized, type PublicPage } from '../lib/publicPages'

const ROOT = '<div id="root"></div>'

const OG_LOCALE: Record<Locale, string> = { ru: 'ru_RU', en: 'en_US' }

/**
 * Hides the ready-made page from somebody about to see a different one: signed in, inside
 * Telegram, or with the other language chosen. They get the blank moment they always had
 * instead of a flash of the wrong page. The keys are those of `lib/auth` and `Locale`.
 */
function boot(page: PublicPage, locale: Locale): string {
  // Only the front page is a different page for somebody signed in.
  const signedIn = page.path === '/' ? `localStorage.getItem('padel:signed-in')` : 'false'
  const otherLanguage = locale === 'ru' ? `localStorage.getItem('pt_locale') === 'en'` : 'false'
  return `<style>.is-booting [data-prerendered]{display:none}</style>
    <script>
      try {
        var telegram = document.documentElement.hasAttribute('data-telegram')
        if (telegram || ${signedIn} || ${otherLanguage})
          document.documentElement.classList.add('is-booting')
      } catch (e) {}
    </script>`
}

/** Fails the build rather than quietly shipping a page with somebody else's title. */
function swap(html: string, found: RegExp | string, put: string): string {
  const parts = html.split(found)
  if (parts.length !== 2) throw new Error(`index.html: expected ${String(found)} exactly once`)
  return parts.join(put)
}

function attribute(text: string): string {
  return text.replaceAll('&', '&amp;').replaceAll('"', '&quot;').replaceAll('<', '&lt;')
}

export function pageDocument(template: string, page: PublicPage, locale: Locale): string {
  const address = localized(page.path, locale)
  const url = `${SITE_URL}${address}`
  const title = attribute(page.title[locale])
  const description = attribute(page.description[locale])
  const body = renderToString(
    <StaticRouter location={address}>
      <LocaleProvider initial={locale}>
        <SessionProvider>
          <Frame />
        </SessionProvider>
      </LocaleProvider>
    </StaticRouter>,
  )

  const head = [
    `<link rel="canonical" href="${url}" />`,
    `<link rel="alternate" hreflang="ru" href="${SITE_URL}${localized(page.path, 'ru')}" />`,
    `<link rel="alternate" hreflang="en" href="${SITE_URL}${localized(page.path, 'en')}" />`,
    `<meta property="og:locale" content="${OG_LOCALE[locale]}" />`,
    boot(page, locale),
  ].join('\n    ')

  let html = swap(template, /<html lang="[^"]*">/, `<html lang="${locale}">`)
  html = swap(html, /<title>[^<]*<\/title>/, `<title>${title}</title>`)
  html = swap(
    html,
    /<meta\s+name="description"\s+content="[^"]*"\s*\/>/,
    `<meta name="description" content="${description}" />`,
  )
  html = swap(
    html,
    /<meta\s+property="og:title"\s+content="[^"]*"\s*\/>/,
    `<meta property="og:title" content="${title}" />`,
  )
  html = swap(
    html,
    /<meta\s+property="og:description"\s+content="[^"]*"\s*\/>/,
    `<meta property="og:description" content="${description}" />`,
  )
  html = swap(
    html,
    /<meta\s+property="og:url"\s+content="[^"]*"\s*\/>/,
    `<meta property="og:url" content="${url}" />`,
  )
  html = swap(html, '</head>', `  ${head}\n  </head>`)
  return swap(html, ROOT, `<div id="root"><div data-prerendered>${body}</div></div>`)
}

/**
 * The empty page every other address gets. Not for search engines: what they would find
 * behind it is other people's names and scores.
 */
export function shellDocument(template: string): string {
  swap(template, ROOT, '')
  return swap(template, '</head>', '  <meta name="robots" content="noindex" />\n  </head>')
}
