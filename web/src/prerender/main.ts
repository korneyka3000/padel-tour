/** Runs after `vite build`, from `web/`: turns `dist/index.html` into the pages of the site. */

import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'

import { LOCALES } from '../lib/i18n'
import { PUBLIC_PAGES, localized } from '../lib/publicPages'
import { pageDocument, shellDocument } from './document'

const DIST = 'dist'

const template = readFileSync(join(DIST, 'index.html'), 'utf8')

// `app.html` is where vercel.json sends the app's own addresses. `404.html` is what Vercel
// answers with, and a 404 status, when there is nothing at the address: the same app, which
// says so in words.
const shell = shellDocument(template)
writeFileSync(join(DIST, 'app.html'), shell)
writeFileSync(join(DIST, '404.html'), shell)

for (const page of PUBLIC_PAGES) {
  for (const locale of LOCALES) {
    const folder = join(DIST, localized(page.path, locale))
    mkdirSync(folder, { recursive: true })
    writeFileSync(join(folder, 'index.html'), pageDocument(template, page, locale))
  }
}
