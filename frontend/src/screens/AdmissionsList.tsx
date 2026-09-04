// Admission V2 — the Admission Queue (ADR-033 §19; ACT-17/18/19/21/22).
//
// The reception desk's front door: "who do I have to deal with, and what is the
// next thing to do about them". It is the same single certified read as before —
// GET /admission-requests, admission.view — but presented as work rather than as
// rows of a table.
//
// Two honesty constraints shape everything below.
//
// 1. That read takes NO filters and NO pagination (§19.5 ships neither), so every
//    bucket here is assembled client-side over the requests the operator can
//    already see. The one exception is "due today", which also has an
//    authoritative server read (GET /admission-requests/follow-ups?due_on=), and
//    the count from that read is shown separately so the number does not depend
//    on how this screen grouped anything.
// 2. There is no server-side "overdue" filter, and none is invented: §19.6 puts
//    an overdue queue in the Operations Center, blocked by GOV-07. Overdue here
//    means only "the follow-up date stored on the request is before today" — a
//    reading of a date, never an expiry, never an auto-defer (§29 OD-1 leaves the
//    90-day expiration NOT_DECIDED).
//
// Contextual actions only, and only the ones §19.4 actually allows from the row's
// current state: the row offers Cancel where the matrix has that edge and the user
// holds admission.cancel, and everything else happens on the applicant's own
// screen, where the request has been read in full. A hidden button is not a
// security control — the backend re-checks every one of these codes.
//
// FRONTEND V2 §6, §24 PHASE 4 — presentation only. The buckets, the two reads,
// the sort, the statuses and the `admission.decide` boundary are untouched; what
// changed is that the hand-rolled tablist became the shared <Tabs> (so the queue
// gets the ARIA keyboard pattern and a real tabpanel, §20), the `.toolbar` row
// became <FilterBar>, and the table became <DataTable>. Both honesty paragraphs
// stay on screen, and no bucket, status or filter was added.

import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type AdmissionRequest } from '../api/client'
import { ErrorState, LoadingState, StatusBadge } from '../components/ui'
import PageHeader from '../components/PageHeader'
import DataTable, { type Column } from '../components/DataTable'
import { FilterBar, FilterField } from '../components/FilterBar'
import { Tabs, TabPanel } from '../components/Tabs'
import { useAuth } from '../auth/AuthContext'
import {
  CANCEL_SOURCE_STATES,
  admissionFollowUpBucket,
  admissionNextStep,
  bucketAdmissions,
  daysOverdue,
  isTerminalAdmission,
  localDayKey,
} from '../api/admissionFollowUp'
import { failureText, loadFailureText } from '../components/operatorGuidance'

type QueueTab =
  | 'OPEN'
  | 'FIRST_CONTACT'
  | 'OVERDUE'
  | 'DUE_TODAY'
  | 'UPCOMING'
  | 'AWAITING_DECISION'
  | 'CONFIRMED'
  | 'CLOSED'

const TAB_ORDER: QueueTab[] = [
  'OPEN',
  'FIRST_CONTACT',
  'OVERDUE',
  'DUE_TODAY',
  'UPCOMING',
  'AWAITING_DECISION',
  'CONFIRMED',
  'CLOSED',
]

// Human-readable labels (P-11). None of these is a status name: a request in
// WAITING can be overdue, due today or upcoming, and the operator thinks in the
// second vocabulary while the record keeps the first.
const TAB_LABELS: Record<QueueTab, string> = {
  OPEN: 'All open',
  FIRST_CONTACT: 'Needs first contact',
  OVERDUE: 'Overdue',
  DUE_TODAY: 'Due today',
  UPCOMING: 'Upcoming',
  AWAITING_DECISION: 'Awaiting decision',
  CONFIRMED: 'Confirmed',
  CLOSED: 'Closed',
}

// What each bucket actually is, said plainly — so nobody has to guess whether
// "Awaiting decision" is a status (it is not) or whether "Overdue" came from the
// server (it did not).
const TAB_HINTS: Record<QueueTab, string> = {
  OPEN: 'Every request that is still being worked — nothing enrolled, declined or cancelled.',
  FIRST_CONTACT: 'New requests: nobody has scheduled a call or recorded one yet.',
  OVERDUE: 'The follow-up date stored on the request is before today. Read from that date on this list — the server has no overdue filter.',
  DUE_TODAY: 'The follow-up date is today. This bucket is also confirmed by a server read.',
  UPCOMING: 'A follow-up is scheduled for a later day.',
  AWAITING_DECISION: 'The family has been contacted, so a confirm, defer or decline is available to whoever holds the decision permission.',
  CONFIRMED: 'Confirmed and waiting for the enrollment request to be raised.',
  CLOSED: 'Enrolled, declined or cancelled. Kept in history and never reopened — a returning applicant is a new request.',
}

// The single tabpanel the queue tabs drive, and the prefix their button ids
// share, so <TabPanel> can name itself after the selected tab (§20).
const QUEUE_PANEL_ID = 'admission-queue-panel'
const TAB_ID_PREFIX = 'admission-queue'

/** The Arabic identity line, or nothing. Never derived from the Latin pair
 *  (P-07): a request with no Arabic name renders no second line at all. */
function arabicName(a: AdmissionRequest): string | null {
  const parts = [a.first_name_ar, a.last_name_ar].filter(Boolean)
  return parts.length > 0 ? parts.join(' ') : null
}

/** A stored YYYY-MM-DD rendered in the operator's locale. Parsed at LOCAL
 *  midnight, so the day shown is the day stored — `new Date('2026-08-28')`
 *  would be UTC midnight and can print the previous day west of Greenwich. */
function localDate(day: string): string {
  const d = new Date(`${day}T00:00:00`)
  return Number.isNaN(d.getTime()) ? day : d.toLocaleDateString()
}

/** The free-text filter. Searches what a receptionist would actually type: the
 *  Latin name, the Arabic name, the email, the phone, and the guardian's free-text
 *  name and phone. Never the id — P-06 keeps uuids off the screen, and nobody
 *  searches by one. */
function matchesQuery(a: AdmissionRequest, needle: string): boolean {
  if (!needle) return true
  const haystack = [
    a.first_name,
    a.last_name,
    a.first_name_ar,
    a.last_name_ar,
    a.email,
    a.phone,
    a.guardian_name,
    a.guardian_phone,
  ]
    .filter(Boolean)
    .join(' ')
    .toLowerCase()
  return haystack.includes(needle.toLowerCase())
}

/** Oldest follow-up first, unscheduled last, then oldest request first. The
 *  longest-waiting family ends up at the top, which is the order the desk works
 *  in. */
function sortForQueue(rows: AdmissionRequest[]): AdmissionRequest[] {
  return [...rows].sort((a, b) => {
    const da = a.next_follow_up_date ?? '9999-12-31'
    const db = b.next_follow_up_date ?? '9999-12-31'
    if (da !== db) return da.localeCompare(db)
    return String(a.created_at ?? '').localeCompare(String(b.created_at ?? ''))
  })
}

export default function AdmissionsList() {
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('admission.create') ?? false
  const canCancel = user?.permissions?.includes('admission.cancel') ?? false

  const [items, setItems] = useState<AdmissionRequest[] | null>(null)
  // The server's own answer to "who is due today". Held apart from `items` on
  // purpose: it is a different read, and when it is unavailable the screen says
  // so instead of quietly presenting the client-side count as the server's.
  const [dueTodayServer, setDueTodayServer] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busyId, setBusyId] = useState<string | null>(null)
  const [tab, setTab] = useState<QueueTab>('OPEN')
  const [query, setQuery] = useState('')

  // One business day for the whole render, so a row cannot be bucketed against
  // one date and labelled against another.
  const today = useMemo(() => localDayKey(), [])

  const load = async () => {
    setError(null)
    const [all, due] = await Promise.all([
      api.listAdmissions(),
      api.listAdmissionFollowUps(today),
    ])
    if (!all.ok) {
      setError(loadFailureText(all.status, all.error, 'the admission requests'))
      return
    }
    setItems(all.data ?? [])
    setDueTodayServer(due.ok && Array.isArray(due.data) ? due.data.length : null)
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [today])

  const cancel = async (a: AdmissionRequest) => {
    if (
      !window.confirm(
        `Cancel the admission request for ${a.first_name} ${a.last_name}?`
        + ' Cancelling closes the request permanently — it cannot be reopened,'
        + ' and a family who comes back is a new request.',
      )
    ) return
    setBusyId(a.id); setError(null); setNotice(null)
    const r = await api.cancelAdmission(a.id)
    setBusyId(null)
    if (!r.ok || !r.data) {
      setError(failureText(r.status, r.error, 'cancelling this request'))
      return
    }
    setNotice(`Request for ${a.first_name} ${a.last_name} cancelled.`)
    await load()
  }

  const all = items ?? []
  // Buckets over the whole list, not over the search results: the counts on the
  // tabs are the operational reality, and typing in the filter narrows what is
  // shown without rewriting how much work exists.
  const buckets = useMemo(() => bucketAdmissions(all, today), [all, today])
  const open = useMemo(() => all.filter((a) => !isTerminalAdmission(a.status)), [all])
  const groups: Record<QueueTab, AdmissionRequest[]> = useMemo(
    () => ({
      OPEN: open,
      FIRST_CONTACT: open.filter((a) => a.status === 'NEW'),
      OVERDUE: buckets.overdue,
      DUE_TODAY: buckets.dueToday,
      UPCOMING: buckets.upcoming,
      // Not a status: CONTACTED is the state from which §19.4 offers confirm,
      // defer and decline together, which is what "a decision is available"
      // means. DEFERRED is deliberately excluded — a deferral IS a decision.
      AWAITING_DECISION: open.filter((a) => a.status === 'CONTACTED'),
      CONFIRMED: all.filter((a) => a.status === 'CONFIRMED'),
      CLOSED: all.filter((a) => isTerminalAdmission(a.status)),
    }),
    [all, open, buckets],
  )

  const rows = useMemo(() => {
    const picked = groups[tab].filter((a) => matchesQuery(a, query.trim()))
    return tab === 'CLOSED'
      ? [...picked].sort((a, b) =>
          String(b.created_at ?? '').localeCompare(String(a.created_at ?? '')))
      : sortForQueue(picked)
  }, [groups, tab, query])

  const unscheduledOpen = buckets.unscheduled.length

  // Rebuilt every render on purpose: the Cancel cell has to reflect `busyId`,
  // and the follow-up cell is read against the one `today` fixed above.
  const columns: Column<AdmissionRequest>[] = [
    {
      key: 'applicant',
      header: 'Applicant',
      cell: (a) => {
        const ar = arabicName(a)
        return (
          <>
            <Link to={`/admissions/${a.id}`}>{a.first_name} {a.last_name}</Link>
            {ar ? (
              <div dir="rtl" lang="ar" className="text-muted text-sm">{ar}</div>
            ) : null}
          </>
        )
      },
    },
    {
      key: 'contact',
      header: 'Contact',
      className: 'text-sm',
      // Deliberately not marked `secondary`: calling the family IS the work, so
      // the number has to survive a narrow viewport.
      cell: (a) => (
        <>
          <div>{a.email || a.phone || '—'}</div>
          {a.email && a.phone ? <div className="text-muted">{a.phone}</div> : null}
          {a.guardian_name ? (
            <div className="text-muted">Guardian: {a.guardian_name}</div>
          ) : null}
        </>
      ),
    },
    { key: 'status', header: 'Status', cell: (a) => <StatusBadge status={a.status} /> },
    {
      key: 'followup',
      header: 'Follow-up',
      className: 'col-nowrap',
      cell: (a) => {
        if (!a.next_follow_up_date) return <span className="text-muted">Not scheduled</span>
        const bucket = admissionFollowUpBucket(a, today)
        const late = daysOverdue(a, today)
        return (
          <>
            <div>{localDate(a.next_follow_up_date)}</div>
            <div className="text-muted text-xs">
              {bucket === 'OVERDUE'
                ? `Overdue by ${late} day${late === 1 ? '' : 's'}`
                : bucket === 'DUE_TODAY'
                  ? 'Due today'
                  : 'Scheduled'}
            </div>
          </>
        )
      },
    },
    {
      key: 'next-step',
      header: 'Next step',
      className: 'col-prose',
      cell: (a) => admissionNextStep(a, today),
    },
    {
      key: 'actions',
      header: '',
      align: 'end',
      className: 'row-actions',
      cell: (a) => (
        <>
          <Link to={`/admissions/${a.id}`}>View</Link>
          {canCancel && CANCEL_SOURCE_STATES.includes(a.status) ? (
            <button
              className="btn btn-secondary btn-sm"
              disabled={busyId === a.id}
              onClick={() => void cancel(a)}
            >
              {busyId === a.id ? 'Working…' : 'Cancel'}
            </button>
          ) : null}
        </>
      ),
    },
  ]

  return (
    <div>
      <PageHeader
        title="Admissions"
        subtitle="Inquiry → contact → placement → decision → enrollment. Open a request to work it."
        actions={canCreate ? (
          <Link className="btn btn-primary" to="/admissions/new">+ New Admission</Link>
        ) : null}
      />

      {notice ? <div className="alert alert-success">{notice}</div> : null}
      {error ? <ErrorState message={error} /> : null}
      {!items && !error ? <LoadingState label="Loading admission requests…" /> : null}

      {items ? (
        <>
          <Tabs
            label="Admission queue"
            tabs={TAB_ORDER.map((t) => ({
              id: t,
              // One text node, so the tab's accessible name is exactly
              // "<bucket> (<count>)" — a separate badge element would
              // concatenate without the space.
              label: `${TAB_LABELS[t]} (${groups[t].length})`,
              title: TAB_HINTS[t],
            }))}
            activeId={tab}
            onSelect={(id) => setTab(id as QueueTab)}
            panelId={QUEUE_PANEL_ID}
            idPrefix={TAB_ID_PREFIX}
          />

          <TabPanel id={QUEUE_PANEL_ID} labelledBy={`${TAB_ID_PREFIX}-${tab}`}>
            <p className="text-muted text-sm queue-hint">{TAB_HINTS[tab]}</p>

            <FilterBar
              label="Admission queue search"
              actions={
                <>
                  {query ? (
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() => setQuery('')}
                    >
                      Clear filter
                    </button>
                  ) : null}
                  <span className="text-muted text-sm">
                    {rows.length} shown · {open.length} open · {all.length} in total
                  </span>
                </>
              }
            >
              <FilterField
                label="Find a request"
                wide
                hint="Narrows the requests already on screen — this read takes no server-side filter."
              >
                {(id) => (
                  <input
                    id={id}
                    className="input"
                    placeholder="Name, Arabic name, email or phone"
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                  />
                )}
              </FilterField>
            </FilterBar>

            <p className="text-muted text-xs queue-footnote">
              {dueTodayServer === null
                ? 'Overdue, due today and upcoming are read from the follow-up date stored on each request — this list is the whole tenant’s requests, and the server has no follow-up filter beyond “due on one exact day”.'
                : `The server confirms ${dueTodayServer} follow-up${dueTodayServer === 1 ? '' : 's'} due on ${localDate(today)}. Overdue and upcoming are read from the follow-up date stored on each request — the server has no overdue filter.`}
              {unscheduledOpen > 0
                ? ` ${unscheduledOpen} open request${unscheduledOpen === 1 ? ' has' : 's have'} no follow-up scheduled at all.`
                : ''}
            </p>

            <div className="card card-flush">
              <DataTable
                rows={rows}
                rowKey={(a) => a.id}
                columns={columns}
                caption={`Admission queue — ${TAB_LABELS[tab].toLowerCase()}`}
                emptyTitle={
                  all.length === 0
                    ? 'No admission requests yet'
                    : query
                      ? 'Nothing matches that search'
                      : `Nothing in ${TAB_LABELS[tab].toLowerCase()}`
                }
                emptyHint={
                  all.length === 0
                    ? canCreate
                      ? 'Create the first request to open the queue.'
                      : undefined
                    : query
                      ? 'Clear the filter, or try part of the name or phone number.'
                      : 'Pick another queue above.'
                }
              />
            </div>
          </TabPanel>
        </>
      ) : null}
    </div>
  )
}
