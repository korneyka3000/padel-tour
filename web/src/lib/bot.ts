/**
 * The way from the site to the bot.
 *
 * Two links, because Telegram has two: `startgroup` opens the chat picker and adds the bot to
 * the chosen chat, `start` opens a private conversation. Both carry `src_<tag>`, which the
 * bot puts on the group it creates, so the Growth panel can tell the site from the other
 * channels. Somebody who reached the site through a tagged link keeps that tag: the channel
 * that found them is the answer worth having, not the page they passed through.
 */

export const BOT_HANDLE = 'YoPadelTourBot'

/** The tag for people who came to the site with no tag of their own. */
const SITE_TAG = 'site'

/**
 * A stored tag comes from a URL anybody can edit, and Telegram silently drops a start payload
 * with anything but these characters in it. Same rule as `clean_source` on the server.
 */
function payload(tag: string | null): string {
  const clean = (tag ?? '').toLowerCase().replace(/[^a-z0-9_-]/g, '')
  return `src_${clean || SITE_TAG}`
}

/** Pick a chat and add the bot to it. */
export function addToChatUrl(tag: string | null): string {
  return `https://t.me/${BOT_HANDLE}?startgroup=${payload(tag)}`
}

/** Open the bot in private. */
export function openBotUrl(tag: string | null): string {
  return `https://t.me/${BOT_HANDLE}?start=${payload(tag)}`
}
