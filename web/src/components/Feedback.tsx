/**
 * "Write to us", at the bottom of every page except the admin section: whoever is there is
 * the one these messages go to.
 *
 * The only way back from people who will never be met in person, so it asks for nothing:
 * no account, no email, one box. A contact is optional — somebody who wants an answer will
 * leave one. Collapsed by default, because a form at the foot of every page is noise to
 * everyone who has nothing to say.
 */

import { useState } from 'react'
import { useLocation } from 'react-router'

import { api } from '../lib/api'
import { useT } from './Locale'

const MAX = 2000

export function Feedback() {
  const t = useT()
  const { pathname } = useLocation()
  const [open, setOpen] = useState(false)
  const [body, setBody] = useState('')
  const [contact, setContact] = useState('')
  const [busy, setBusy] = useState(false)
  const [sent, setSent] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function submit(event: React.FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await api.sendFeedback(body.trim(), contact.trim() || null, pathname)
      setBody('')
      setContact('')
      setSent(true)
      setOpen(false)
    } catch (failure) {
      setError(t.say(failure))
    } finally {
      setBusy(false)
    }
  }

  if (/^\/admin(\/|$)/.test(pathname)) return null

  return (
    <footer className="feedback">
      {sent && !open && <p className="subtitle">{t('feedback.thanks')}</p>}
      {!open ? (
        <button
          className="link-button"
          type="button"
          onClick={() => {
            setOpen(true)
            setSent(false)
          }}
        >
          {t('feedback.open')}
        </button>
      ) : (
        <form className="form" onSubmit={(event) => void submit(event)}>
          <label className="field">
            <span className="field-label">{t('feedback.label')}</span>
            <textarea
              className="field-input"
              rows={4}
              required
              maxLength={MAX}
              placeholder={t('feedback.placeholder')}
              value={body}
              onChange={(event) => setBody(event.target.value)}
            />
          </label>
          <label className="field">
            <span className="field-label">{t('feedback.contact')}</span>
            <input
              className="field-input"
              type="text"
              maxLength={320}
              placeholder={t('feedback.contactPlaceholder')}
              value={contact}
              onChange={(event) => setContact(event.target.value)}
            />
          </label>
          <div className="feedback-actions">
            <button className="button" type="submit" disabled={busy || body.trim().length === 0}>
              {busy ? t('feedback.sending') : t('feedback.send')}
            </button>
            <button className="link-button" type="button" onClick={() => setOpen(false)}>
              {t('feedback.cancel')}
            </button>
          </div>
          {error && <p className="field-error">{error}</p>}
        </form>
      )}
    </footer>
  )
}
