/**
 * What the browser tab, the bookmark and the history entry say.
 *
 * Every page used to say "Padel Tour" and nothing else, which makes a bookmarked tournament
 * indistinguishable from a bookmarked roster, and a browser full of tabs unusable during a
 * tournament — which is exactly when several are open.
 *
 * Set from the page rather than from the router, because only the page knows what it ended
 * up showing: the route has an id in it, and an id is not a name.
 */

import { useEffect } from 'react'

const SITE = 'Padel Tour'

/**
 * Name this page. `null` while the name is still loading, which leaves the previous title
 * alone rather than flashing the bare site name between two real ones.
 */
export function useTitle(name: string | null): void {
  useEffect(() => {
    if (name === null) return
    document.title = name ? `${name} · ${SITE}` : SITE
    return () => {
      document.title = SITE
    }
  }, [name])
}
