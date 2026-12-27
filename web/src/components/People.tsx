/**
 * Everyone with an account, for an administrator.
 *
 * One short line per person, however many groups they play in. The names they go by in those
 * groups, and everything that changes something, open on a tap and one person at a time: a
 * list is for finding somebody, and a wall of buttons gets in the way of that.
 */

import { useState } from 'react'

import type { AccountRow, Merge } from '../lib/api'
import { api } from '../lib/api'
import type { Key } from '../lib/i18n'
import { everyone, matching, signsInWith } from '../lib/people'
import { Failed, Loading, useAsync } from './Async'
import { useT } from './Locale'

/** People shown before "show more". */
const PEOPLE_AT_ONCE = 20
/** Names shown on an open person before "show more". */
const NAMES_AT_ONCE = 10

export function People() {
  const t = useT()
  const [reload, setReload] = useState(0)
  // Kept across reloads, so that unlinking one name does not throw the reader to the top.
  const [people, setPeople] = useState<AccountRow[] | null>(null)
  const [query, setQuery] = useState('')
  const [openId, setOpenId] = useState<string | null>(null)
  const [limit, setLimit] = useState(PEOPLE_AT_ONCE)
  const { error } = useAsync(async () => setPeople(await everyone(api.admin.accounts)), [reload])

  if (error) return <Failed failure={error} />
  if (!people) return <Loading />

  const found = matching(people, query)

  return (
    <section className="section" aria-labelledby="people-heading">
      <div className="section-head">
        <h2 id="people-heading">{t('admin.people')}</h2>
        <span className="eyebrow">{found.length}</span>
      </div>
      <input
        className="field-input"
        type="search"
        placeholder={t('admin.search')}
        aria-label={t('admin.search')}
        value={query}
        onChange={(event) => {
          setQuery(event.target.value)
          setLimit(PEOPLE_AT_ONCE)
        }}
      />
      {found.length === 0 && <p className="aside">{t('admin.nobodyFound')}</p>}
      <ul className="people">
        {found.slice(0, limit).map((person) => (
          <Person
            key={person.id}
            person={person}
            others={people.filter((one) => one.id !== person.id)}
            open={openId === person.id}
            onToggle={() => setOpenId(openId === person.id ? null : person.id)}
            onChanged={() => setReload((count) => count + 1)}
          />
        ))}
      </ul>
      <ShowMore
        hidden={found.length - limit}
        step={PEOPLE_AT_ONCE}
        onMore={() => setLimit(limit + PEOPLE_AT_ONCE)}
      />
    </section>
  )
}

function ShowMore({
  hidden,
  step,
  onMore,
}: {
  hidden: number
  step: number
  onMore: () => void
}) {
  const t = useT()
  if (hidden <= 0) return null
  return (
    <button className="link-button show-more" type="button" onClick={onMore}>
      {t('admin.showMore', { n: Math.min(hidden, step) })}
    </button>
  )
}

function Person({
  person,
  others,
  open,
  onToggle,
  onChanged,
}: {
  person: AccountRow
  others: AccountRow[]
  open: boolean
  onToggle: () => void
  onChanged: () => void
}) {
  const t = useT()
  const groups = person.players.length
  const seen = person.last_seen
    ? `${t('admin.lastSeen')} ${t.date(person.last_seen)}`
    : t('admin.never')

  return (
    <li className="person">
      <button className="person-head" type="button" aria-expanded={open} onClick={onToggle}>
        <span className="person-name">
          {person.display_name ?? t('admin.noName')}
          {person.is_admin && <span className="admin-badge">{t('admin.badge')}</span>}
        </span>
        <span className="person-groups">{t.count('groups', groups)}</span>
        <span className="person-about">
          {signsInWith(person) || t('admin.noWayIn')} · {seen}
        </span>
      </button>
      {open && (
        <div className="person-body">
          <Names person={person} onChanged={onChanged} />
          {others.length > 0 && (
            <MergeInto person={person} others={others} onChanged={onChanged} />
          )}
          <Rename person={person} onChanged={onChanged} />
        </div>
      )}
    </li>
  )
}

/**
 * A heading with its explanation behind an "i".
 *
 * Opened by a press rather than by hovering: this is read on a phone, inside Telegram.
 */
function Titled({ title, hint }: { title: string; hint: string }) {
  const t = useT()
  const [open, setOpen] = useState(false)

  return (
    <>
      <div className="person-title">
        <h3>{title}</h3>
        <button
          className="info-button"
          type="button"
          aria-label={`${t('admin.whatIsThis')} ${title}`}
          aria-expanded={open}
          onClick={() => setOpen(!open)}
        >
          <span aria-hidden="true">i</span>
        </button>
      </div>
      {open && <p className="card-meta">{hint}</p>}
    </>
  )
}

/** What this person is called on each group's roster, and a way to undo a wrong match. */
function Names({ person, onChanged }: { person: AccountRow; onChanged: () => void }) {
  const t = useT()
  const [limit, setLimit] = useState(NAMES_AT_ONCE)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function unlink(player: AccountRow['players'][number]) {
    const asked = t('admin.confirmDetach', { name: player.name, group: player.group_name })
    if (!window.confirm(asked)) return
    setBusy(true)
    setError(null)
    try {
      await api.admin.detach(player.id)
      onChanged()
    } catch (failure) {
      setError(t.say(failure))
    } finally {
      setBusy(false)
    }
  }

  if (person.players.length === 0) return <p className="card-meta">{t('admin.noPlayers')}</p>

  return (
    <div>
      <Titled title={t('admin.namesHeading')} hint={t('admin.namesHint')} />
      <ul className="person-names">
        {person.players.slice(0, limit).map((player) => (
          <li key={player.id}>
            <span>
              {player.name} <span className="person-group">· {player.group_name}</span>
            </span>
            <button
              className="link-button is-danger"
              type="button"
              disabled={busy}
              aria-label={`${t('admin.detach')}: ${player.name}, ${player.group_name}`}
              onClick={() => void unlink(player)}
            >
              {t('admin.detach')}
            </button>
          </li>
        ))}
      </ul>
      <ShowMore
        hidden={person.players.length - limit}
        step={person.players.length}
        onMore={() => setLimit(person.players.length)}
      />
      {error && <p className="field-error">{error}</p>}
    </div>
  )
}

/** The tables a merge moves rows in, in words. */
const MOVING: ReadonlyMap<string, Key> = new Map([
  ['identities', 'admin.moving.identities'],
  ['players', 'admin.moving.players'],
  ['groups', 'admin.moving.groups'],
  ['tournaments', 'admin.moving.tournaments'],
  ['invites', 'admin.moving.invites'],
])

/**
 * Joining one account to another.
 *
 * One person, two accounts, because the two doors mint different ones — a magic link
 * resolves by address, a bot link by account. Somebody who used both appears twice with
 * their history split down the middle, and nothing else in the app can put it back.
 *
 * This account is the one that disappears. Picking the survivor from a list rather than
 * typing an id, and showing what moves before it moves, because the operation is not
 * reversible and the numbers are the only thing that makes the question answerable.
 */
function MergeInto({
  person,
  others,
  onChanged,
}: {
  person: AccountRow
  others: AccountRow[]
  onChanged: () => void
}) {
  const t = useT()
  const [into, setInto] = useState('')
  const [preview, setPreview] = useState<Merge | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function look(target: string) {
    setInto(target)
    setPreview(null)
    setError(null)
    if (!target) return
    try {
      setPreview(await api.admin.mergePreview(person.id, target))
    } catch (failure) {
      setError(t.say(failure))
    }
  }

  async function join() {
    if (!preview?.possible) return
    const rows = Object.entries(preview.moving)
      .map(([table, n]) => {
        const key = MOVING.get(table)
        return key ? t(key, { n }) : `${table}: ${n}`
      })
      .join(', ')
    if (!window.confirm(t('admin.confirmMerge', { rows: rows || t('admin.nothingToMove') }))) {
      return
    }
    setBusy(true)
    setError(null)
    try {
      await api.admin.merge(person.id, into)
      onChanged()
    } catch (failure) {
      setError(t.say(failure))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div>
      <Titled title={t('admin.mergeHeading')} hint={t('admin.mergeHint')} />
      <div className="admin-merge">
        <select
          className="field-input"
          aria-label={t('admin.mergeHeading')}
          value={into}
          onChange={(event) => void look(event.target.value)}
        >
          <option value="">{t('admin.mergeInto')}</option>
          {others.map((one) => (
            <option value={one.id} key={one.id}>
              {[one.display_name, signsInWith(one)].filter(Boolean).join(' · ') || one.id}
            </option>
          ))}
        </select>
        {preview?.possible && (
          <button
            className="link-button is-danger"
            type="button"
            disabled={busy}
            onClick={() => void join()}
          >
            {busy ? '…' : t('admin.merge')}
          </button>
        )}
      </div>
      {preview && !preview.possible && (
        <p className="field-error">{preview.conflicts.join('; ')}</p>
      )}
      {error && <p className="field-error">{error}</p>}
    </div>
  )
}

/**
 * What an account is called.
 *
 * Most get a name for free — the integrations that know one pass it, and a blank is filled
 * the next time its owner turns up. Email accounts never do: an address is not a name. This
 * is the only way to give one of those a name, and the only way to fix a wrong one.
 */
function Rename({ person, onChanged }: { person: AccountRow; onChanged: () => void }) {
  const t = useT()
  const [editing, setEditing] = useState(false)
  const [name, setName] = useState(person.display_name ?? '')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function save(event: React.FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await api.admin.rename(person.id, name.trim() || null)
      setEditing(false)
      onChanged()
    } catch (failure) {
      setError(t.say(failure))
    } finally {
      setBusy(false)
    }
  }

  if (!editing) {
    return (
      <button className="link-button person-rename" type="button" onClick={() => setEditing(true)}>
        {t('admin.rename')}
      </button>
    )
  }

  return (
    <form className="form-inline" onSubmit={(event) => void save(event)}>
      <input
        className="field-input"
        type="text"
        maxLength={80}
        value={name}
        aria-label={t('admin.nameLabel')}
        onChange={(event) => setName(event.target.value)}
      />
      <button className="button button-small" type="submit" disabled={busy}>
        {busy ? '…' : t('admin.save')}
      </button>
      {error && <p className="field-error">{error}</p>}
    </form>
  )
}
