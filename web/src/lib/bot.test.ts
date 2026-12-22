/** A wrong bot link fails silently: Telegram opens, and the visitor is simply lost. */

import { readFileSync } from 'node:fs'

import { describe, expect, it } from 'vitest'

import { BOT_HANDLE, addToChatUrl, openBotUrl } from './bot'

describe('links to the bot', () => {
  it('say the visitor came from the site when nothing else is known', () => {
    expect(addToChatUrl(null)).toBe('https://t.me/YoPadelTourBot?startgroup=src_site')
    expect(openBotUrl(null)).toBe('https://t.me/YoPadelTourBot?start=src_site')
  })

  it('keep the tag of the channel that brought them', () => {
    expect(addToChatUrl('podium')).toContain('startgroup=src_podium')
  })

  it('never carry characters Telegram would drop the payload for', () => {
    expect(addToChatUrl('Story & more')).toContain('startgroup=src_storymore')
    expect(addToChatUrl('история')).toContain('startgroup=src_site')
  })

  it('name the same bot as the static landing page', () => {
    const page = readFileSync(new URL('../../public/americano/index.html', import.meta.url), 'utf8')
    const handles = [...page.matchAll(/https:\/\/t\.me\/(\w+)/g)].map(([, handle]) => handle)
    expect(new Set(handles)).toEqual(new Set([BOT_HANDLE]))
  })
})
