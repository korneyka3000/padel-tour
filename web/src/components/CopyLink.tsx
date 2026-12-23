/** A link to hand to somebody: visible, selectable, and copied with one press. */

import { useState } from 'react'

import { useT } from './Locale'

export function CopyLink({ link, label }: { link: string; label: string }) {
  const t = useT()
  const [copied, setCopied] = useState(false)

  async function copy() {
    try {
      await navigator.clipboard.writeText(link)
      setCopied(true)
    } catch {
      // Clipboard access can be refused, and on a page where the link is already visible
      // and selectable that is not worth an error message.
      setCopied(false)
    }
  }

  return (
    <span className="invite-row">
      <input
        className="field-input field-copy"
        readOnly
        value={link}
        aria-label={label}
        onFocus={(event) => event.target.select()}
      />
      <button className="button button-small" type="button" onClick={() => void copy()}>
        {copied ? t('roster.copied') : t('roster.copy')}
      </button>
    </span>
  )
}
