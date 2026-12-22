/** Keeping an open page in step with a game that somebody else is scoring. */

/** How often to look. A round lasts about ten minutes, so this feels immediate courtside. */
export const EVERY_MS = 20_000

/**
 * How long to keep looking when nothing changes.
 *
 * The database sleeps after five idle minutes. Without a limit, one tab left open on an
 * abandoned tournament would keep it awake for good.
 */
export const GIVE_UP_MS = 30 * 60_000

/** The part of `document` this needs. */
type Page = Pick<Document, 'hidden' | 'addEventListener' | 'removeEventListener'>

/**
 * Reload `current` while the page is on screen, and report the first copy that differs.
 *
 * It reports once and stops: the caller now holds something newer and follows that instead.
 * Returns a function that stops it, after which an answer still on its way is ignored. That
 * is what keeps a slow read from overwriting a score entered after it was sent.
 */
export function follow<T>(
  current: T,
  load: () => Promise<T>,
  onNews: (news: T) => void,
  page: Page = document,
): () => void {
  const known = JSON.stringify(current)
  let timer: ReturnType<typeof setTimeout> | undefined
  let looksLeft = GIVE_UP_MS / EVERY_MS
  let loading = false
  let stopped = false

  function schedule() {
    clearTimeout(timer)
    if (!stopped && !page.hidden && looksLeft > 0) timer = setTimeout(() => void look(), EVERY_MS)
  }

  async function look() {
    if (loading) return
    loading = true
    looksLeft -= 1
    try {
      const news = await load()
      if (!stopped && JSON.stringify(news) !== known) {
        stop()
        onNews(news)
      }
    } catch {
      // Courtside signal drops. What is on screen is still true, and the next look may work.
    } finally {
      loading = false
      schedule()
    }
  }

  function onVisibility() {
    clearTimeout(timer)
    if (page.hidden) return
    // Somebody picked the phone up again: they want the score now, not in twenty seconds.
    looksLeft = GIVE_UP_MS / EVERY_MS
    void look()
  }

  function stop() {
    stopped = true
    clearTimeout(timer)
    page.removeEventListener('visibilitychange', onVisibility)
  }

  page.addEventListener('visibilitychange', onVisibility)
  schedule()
  return stop
}
