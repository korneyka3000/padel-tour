/**
 * The pages a stranger can find through a search engine, one address per language.
 *
 * Everywhere else the language is a preference. Here it is part of the address: a crawler has
 * no preference to read, and Google's says it wants English, so a page that picked its language
 * from the browser would be indexed in English under its Russian address.
 */

import type { Locale } from './i18n'
import { isLocale } from './i18n'

export const SITE_URL = 'https://padel-tour.tinyoakslabs.com'

export type PublicPath = '/' | '/guide' | '/play'

export interface PublicPage {
  path: PublicPath
  /** Whole, as a search result shows it: nothing is appended. */
  title: Record<Locale, string>
  description: Record<Locale, string>
}

export const PUBLIC_PAGES: PublicPage[] = [
  {
    path: '/',
    title: {
      ru: 'Padel Tour — турниры по паделу в Telegram',
      en: 'Padel Tour — padel tournaments in Telegram',
    },
    description: {
      ru: 'Бот для турниров по паделу в Telegram-чате: составит пары на каждый раунд, посчитает очки и покажет таблицу. Американо и мексикано, бесплатно.',
      en: 'A bot that runs padel tournaments in your Telegram chat: it draws the pairs for every round, counts the points and keeps the table. Americano and Mexicano, free.',
    },
  },
  {
    path: '/guide',
    title: {
      ru: 'Как провести американо и мексикано: правила и подсчёт очков',
      en: 'Padel Americano and Mexicano: how to play and how points work',
    },
    description: {
      ru: 'Как проходит турнир по паделу: чем американо отличается от мексикано, как считаются очки, что решает при равенстве и кто вводит счёт.',
      en: 'How a padel tournament runs: what sets Americano and Mexicano apart, how points are counted, what breaks a tie and who enters the scores.',
    },
  },
  {
    path: '/play',
    title: {
      ru: 'Турнир по паделу онлайн без регистрации: составить пары',
      en: 'Padel tournament maker online: draw the pairs, no sign-up',
    },
    description: {
      ru: 'Введите имена игроков, и сайт составит пары на каждый раунд американо или мексикано. Счёт и таблица на той же странице. Бесплатно, без входа.',
      en: 'Type the players’ names and get the pairs for every round of an Americano or a Mexicano. Scores and the table on the same page. Free, no account.',
    },
  },
]

/** `/guide` in English is `/en/guide`; Russian has the short addresses. */
export function localized(path: PublicPath, locale: Locale): string {
  if (locale === 'ru') return path
  return path === '/' ? '/en' : `/en${path}`
}

/** Which public page an address is, and in what language. `null` for the rest of the app. */
export function publicPageAt(pathname: string): { page: PublicPage; locale: Locale } | null {
  const address = pathname.replace(/\/+$/, '') || '/'
  for (const page of PUBLIC_PAGES) {
    if (address === page.path) return { page, locale: 'ru' }
    if (address === localized(page.path, 'en')) return { page, locale: 'en' }
  }
  return null
}

/**
 * The language to open an address in.
 *
 * An `/en` address is English whatever else is known. Elsewhere a choice made here or in
 * Telegram wins, and only then the default: Russian on a public page, the browser's language
 * on the rest.
 */
export function openingLocale(
  pathname: string,
  known: { stored: string | null; telegram: string | null; browser: string },
): Locale {
  const found = publicPageAt(pathname)
  if (found?.locale === 'en') return 'en'
  if (isLocale(known.stored)) return known.stored
  const spoken = known.telegram ?? (found ? found.locale : known.browser)
  return spoken.toLowerCase().startsWith('en') ? 'en' : 'ru'
}
