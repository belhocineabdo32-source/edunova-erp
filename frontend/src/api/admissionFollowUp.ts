// Admission V2 — the follow-up reading of an admission request.
//
// ADR-033 §19.5 ships ONE follow-up read: `GET /admission-requests/follow-ups
// ?due_on=<YYYY-MM-DD>`, an indexed **equality** on
// `admission_requests.next_follow_up_date`. §19.6 is explicit that an overdue
// bucket is Operations Center vocabulary, blocked by GOV-07, so the server has
// no "overdue" filter, no "on or before" mode and no bucket name — and none is
// added to it here.
//
// What this module does instead is read the date the list endpoint already
// returns and say which side of today it falls on. That is not a new business
// rule: `next_follow_up_date` is a stored projection of the latest contact
// attempt (§19.5), and comparing a date to today is arithmetic the reception desk
// does out loud anyway. Nothing derived here is written back, nothing changes a
// status, and no request is auto-deferred — §29 OD-1 leaves the 90-day
// expiration NOT_DECIDED, so a date in the past means "you have not called them
// yet", never "this expired".
//
// The distinction that matters for honesty: OVERDUE and UPCOMING are computed
// **client-side over the requests the operator can already see**, so the queue
// says "scanned the open requests" rather than implying a server-side overdue
// index exists. DUE_TODAY is the one bucket that also has an authoritative
// server read (`listAdmissionFollowUps`), and the workspace uses it for the
// today count so that number does not depend on how many rows the list returned.

import type { AdmissionRequest, AdmissionStatusValue } from './client'

export type FollowUpBucket = 'OVERDUE' | 'DUE_TODAY' | 'UPCOMING' | 'NONE'

/** The local business day, built from LOCAL date parts — never
 *  `toISOString()`, which is UTC and would name the wrong day near midnight.
 *  The server refuses to guess "today" for the same reason (§19.5: no school
 *  timezone is ratified), so the caller states the day it means. */
export function localDayKey(d: Date = new Date()): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(
    d.getDate(),
  ).padStart(2, '0')}`
}

/** Which side of `today` a request's open follow-up date falls on.
 *
 *  String comparison, deliberately: both values are `YYYY-MM-DD`, which sorts
 *  lexicographically, so no Date is constructed and no timezone can shift the
 *  answer by a day. A request with no open follow-up date is `NONE` — it is
 *  never defaulted into a bucket, matching the server, which simply omits it. */
export function admissionFollowUpBucket(
  request: Pick<AdmissionRequest, 'next_follow_up_date'>,
  today: string = localDayKey(),
): FollowUpBucket {
  const due = request.next_follow_up_date
  if (!due) return 'NONE'
  if (due < today) return 'OVERDUE'
  if (due === today) return 'DUE_TODAY'
  return 'UPCOMING'
}

/** How many days late, for the operator's benefit. Positive only for OVERDUE;
 *  0 for anything else. Uses UTC midnights of two calendar dates, so the span
 *  is a whole number of days and daylight-saving cannot make it 0.999. */
export function daysOverdue(
  request: Pick<AdmissionRequest, 'next_follow_up_date'>,
  today: string = localDayKey(),
): number {
  const due = request.next_follow_up_date
  if (!due || due >= today) return 0
  const ms = Date.parse(`${today}T00:00:00Z`) - Date.parse(`${due}T00:00:00Z`)
  return Number.isFinite(ms) ? Math.round(ms / 86_400_000) : 0
}

// ADR-033 §19.3 — the three terminal states. §19.4's matrix has no edge out of
// any of them and there is no reopen edge (OD-1 item 5), so a terminal request
// is not "still open" no matter what date it carries. DEFERRED is deliberately
// absent: OD-1 item 4 makes it non-terminal, and a deferred applicant is exactly
// the person a follow-up queue exists to bring back.
export const TERMINAL_ADMISSION_STATES: readonly AdmissionStatusValue[] = [
  'ENROLLED',
  'DECLINED',
  'CANCELLED',
]

export function isTerminalAdmission(status: AdmissionStatusValue): boolean {
  return TERMINAL_ADMISSION_STATES.includes(status)
}

export interface FollowUpBuckets {
  overdue: AdmissionRequest[]
  dueToday: AdmissionRequest[]
  upcoming: AdmissionRequest[]
  /** Open requests carrying no follow-up date at all. Not a fourth bucket of
   *  the same kind — these are the ones nobody has scheduled a call for, which
   *  is a different operational fact from "not due yet". */
  unscheduled: AdmissionRequest[]
}

/** Split the open requests into the three follow-up buckets plus the
 *  unscheduled remainder.
 *
 *  Terminal requests are excluded outright: they cannot be worked, so listing
 *  an enrolled applicant as "overdue" because an old attempt left a date behind
 *  would be a false task. Each bucket is sorted by its own date, oldest first,
 *  so the longest-waiting parent is at the top of the overdue list. */
export function bucketAdmissions(
  requests: readonly AdmissionRequest[],
  today: string = localDayKey(),
): FollowUpBuckets {
  const buckets: FollowUpBuckets = {
    overdue: [],
    dueToday: [],
    upcoming: [],
    unscheduled: [],
  }
  for (const request of requests) {
    if (isTerminalAdmission(request.status)) continue
    switch (admissionFollowUpBucket(request, today)) {
      case 'OVERDUE':
        buckets.overdue.push(request)
        break
      case 'DUE_TODAY':
        buckets.dueToday.push(request)
        break
      case 'UPCOMING':
        buckets.upcoming.push(request)
        break
      default:
        buckets.unscheduled.push(request)
    }
  }
  const byDate = (a: AdmissionRequest, b: AdmissionRequest) =>
    (a.next_follow_up_date ?? '').localeCompare(b.next_follow_up_date ?? '')
  buckets.overdue.sort(byDate)
  buckets.dueToday.sort(byDate)
  buckets.upcoming.sort(byDate)
  return buckets
}

// ---------------------------------------------------------------------------
// The §19.4 transition matrix, as the UI is allowed to read it.
//
// Copied from the exhaustive matrix rather than inferred, so the workspace
// offers no edge the backend does not have. The rule these tables encode: a
// control that would 409 must not be rendered, and a control the matrix allows
// must not be hidden on a guess.
// ---------------------------------------------------------------------------

/** Confirm — NEW/WAITING/CONTACTED → CONFIRMED. Not from CONTACT_SCHEDULED and
 *  not from DEFERRED: those requests go back through WAITING or a recorded
 *  contact first. `admission.decide`. */
export const CONFIRM_SOURCE_STATES: readonly AdmissionStatusValue[] = [
  'NEW',
  'WAITING',
  'CONTACTED',
]

/** Queue for follow-up — NEW/CONTACT_SCHEDULED/CONTACTED/DEFERRED → WAITING.
 *  This is the edge that brings a deferred applicant back (OD-1 item 4). Absent
 *  from WAITING itself: the matrix has no self-edge, so requeueing a request
 *  that is already waiting is a 409. `admission.create`. */
export const QUEUE_SOURCE_STATES: readonly AdmissionStatusValue[] = [
  'NEW',
  'CONTACT_SCHEDULED',
  'CONTACTED',
  'DEFERRED',
]

/** Schedule a contact — NEW/WAITING/CONTACTED/DEFERRED → CONTACT_SCHEDULED.
 *  Legal from CONTACTED, which is how BR-109's "a person may be contacted
 *  multiple times" cycles, and legal from DEFERRED, which is the second way back
 *  from a deferral. `admission.create`. */
export const SCHEDULE_CONTACT_SOURCE_STATES: readonly AdmissionStatusValue[] = [
  'NEW',
  'WAITING',
  'CONTACTED',
  'DEFERRED',
]

/** Record a contact — WAITING/CONTACT_SCHEDULED → CONTACTED.
 *
 *  Two absences, both deliberate. **NEW is not a source**: §19.4 gives NEW no
 *  edge to CONTACTED, so a brand-new request is queued or has a call scheduled
 *  before an outcome can be recorded against it. **CONTACTED is not a source**:
 *  there is no self-edge, so recording twice in a row is a 409 and the desk
 *  schedules the next call instead. `admission.create`. */
export const RECORD_CONTACT_SOURCE_STATES: readonly AdmissionStatusValue[] = [
  'WAITING',
  'CONTACT_SCHEDULED',
]

/** Defer — NEW/WAITING/CONTACT_SCHEDULED/CONTACTED → DEFERRED. **Not from
 *  CONFIRMED**: §19.4 gives CONFIRMED exactly two targets, ENROLLED and
 *  CANCELLED, so a confirmed request is cancelled rather than deferred. Not from
 *  DEFERRED either (no self-edge). `admission.decide`. */
export const DEFER_SOURCE_STATES: readonly AdmissionStatusValue[] = [
  'NEW',
  'WAITING',
  'CONTACT_SCHEDULED',
  'CONTACTED',
]

/** Decline — NEW/WAITING/CONTACT_SCHEDULED/CONTACTED/DEFERRED → DECLINED.
 *  Terminal, with no reopen edge, which is why the workspace confirms before
 *  calling it. **Not from CONFIRMED**, for the reason above.
 *  `admission.decide`. */
export const DECLINE_SOURCE_STATES: readonly AdmissionStatusValue[] = [
  'NEW',
  'WAITING',
  'CONTACT_SCHEDULED',
  'CONTACTED',
  'DEFERRED',
]

/** Cancel — every non-terminal state, CONFIRMED included. `admission.cancel`. */
export const CANCEL_SOURCE_STATES: readonly AdmissionStatusValue[] = [
  'NEW',
  'WAITING',
  'CONTACT_SCHEDULED',
  'CONTACTED',
  'DEFERRED',
  'CONFIRMED',
]

/** The one operational next step, in words the desk uses. Derived from status
 *  and the follow-up date only — it names the step §19.4 makes available, and
 *  never promises a capability the matrix withholds. */
export function admissionNextStep(
  request: Pick<AdmissionRequest, 'status' | 'next_follow_up_date' | 'enrollment_id'>,
  today: string = localDayKey(),
): string {
  const bucket = admissionFollowUpBucket(request, today)
  switch (request.status) {
    case 'NEW':
      // Not "record the call": §19.4 gives NEW no edge to CONTACTED, so the
      // first move is always to schedule one or to queue the request.
      return 'Schedule the first call, or add the request to the follow-up queue'
    case 'WAITING':
      return bucket === 'OVERDUE'
        ? 'Overdue — call the family and record the contact'
        : 'Schedule the call, or record it once it happens'
    case 'CONTACT_SCHEDULED':
      return bucket === 'OVERDUE'
        ? 'The scheduled call is past due — record what happened'
        : 'Record the call once it happens'
    case 'CONTACTED':
      return 'Confirm, defer, decline, or schedule another call'
    case 'DEFERRED':
      return 'Queue for follow-up when the family is ready'
    case 'CONFIRMED':
      return 'Request the enrollment'
    case 'ENROLLED':
      return request.enrollment_id
        ? 'Enrolled — continue in Enrollments'
        : 'Enrolled'
    case 'DECLINED':
      return 'Declined — a returning applicant is a new request'
    case 'CANCELLED':
      return 'Cancelled'
    default:
      return '—'
  }
}
