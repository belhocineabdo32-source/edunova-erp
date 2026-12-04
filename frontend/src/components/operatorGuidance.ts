// REPAIR-04 — operator guidance for the Admission → Student → Enrollment →
// Guardian workflow.
//
// This module holds no rules. Every answer below is read off state and
// capability tables that already existed — `admissionFollowUp.ts` for the
// §19.4 source states, `permissionMessages.ts` for authorization wording — and
// turned into the three things a receptionist needs in front of them:
//
//   * **where the request stands**, in words;
//   * **why the next thing is unavailable**, when it is;
//   * **what to do next**, and only where the existing UI actually offers it.
//
// The last clause is the load-bearing one. The screens used to tell every
// unconfirmed admission to "confirm it first", which is wrong for four of the
// eight non-confirmed states: the transition matrix gives CONTACT_SCHEDULED and
// DEFERRED no edge to CONFIRMED, and DECLINED/CANCELLED no edge at all. A
// sentence naming an action the server would refuse is worse than no sentence,
// so the next step here is derived from the same tables the controls are gated
// on, and is `null` whenever there is nothing legitimate to name.
//
// Nothing here changes what is possible: no request is made, no state is
// inferred from anything but `status`, and no capability is granted or withheld
// — the caller passes the claims it already read, because a state check is not
// authorization and authorization is not a legal edge.

import type { AdmissionStatusValue } from '../api/client'
import {
  CONFIRM_SOURCE_STATES,
  QUEUE_SOURCE_STATES,
  RECORD_CONTACT_SOURCE_STATES,
  isTerminalAdmission,
} from '../api/admissionFollowUp'
import { STATUS_LABELS } from './ui'

/** The `[Current state] [Why] [Next action]` shape, with the last part
 *  optional: a closed request has no next action, and inventing one would be a
 *  promise the pipeline cannot keep. */
export interface WorkflowGuidance {
  /** A short heading an operator can scan — "Student record required". */
  state: string
  /** One sentence of why, about this request rather than about the domain. */
  why: string
  /** What to do next, or `null` when the workflow offers nothing. */
  next: string | null
}

/** The human label for a status, never the token. Falls back to the token only
 *  if an unlabelled state ever appears, on the P-06 rule that an honest oddity
 *  beats a blank. */
export function statusText(status: string | null | undefined): string {
  if (!status) return 'unknown'
  return STATUS_LABELS[status] ?? status
}

/**
 * Why this admission can or cannot be enrolled, and what the desk does about it.
 *
 * `caps` carries the two claims that decide whether a next step exists as a
 * control the operator can actually reach: `canDecide` gates Confirm on the
 * admission screen, `canNote` gates the contact and follow-up writes. When a
 * claim is missing the state and the why still print — the operator is told
 * where the request stands — and the next step is withheld rather than
 * pointing at a button that is not there.
 */
export function admissionEnrollmentGuidance(
  status: AdmissionStatusValue,
  caps: { canDecide?: boolean; canNote?: boolean } = {},
): WorkflowGuidance {
  const label = statusText(status).toLowerCase()

  if (status === 'ENROLLED') {
    return {
      state: 'Already enrolled',
      why: 'This applicant has already been enrolled from this request.',
      next: null,
    }
  }

  // Closed, and closed for good: the matrix leaves DECLINED and CANCELLED with
  // no outgoing edge, so there is no reopen to offer and none is implied.
  if (isTerminalAdmission(status)) {
    return {
      state: 'Enrollment unavailable',
      why: `This request is ${label} and is closed, so it cannot be enrolled.`,
      next: 'A family who comes back is recorded as a new admission request.',
    }
  }

  if (status === 'CONFIRMED') {
    return {
      state: 'Ready for enrollment',
      why: 'This request is confirmed, so the enrollment can be created from it.',
      next: null,
    }
  }

  // Confirmation is the missing step, and it is legitimately available from
  // here — the same three source states the Confirm button is offered from.
  if (CONFIRM_SOURCE_STATES.includes(status)) {
    return {
      state: 'Not confirmed yet',
      why: `This request is ${label}. Enrolling becomes available once the request is confirmed.`,
      next: caps.canDecide
        ? 'Confirm the request on the admission page, then come back to enroll.'
        : null,
    }
  }

  // A scheduled call has to be logged before the request can be confirmed:
  // §19.4 gives CONTACT_SCHEDULED an edge to CONTACTED, and none to CONFIRMED.
  if (RECORD_CONTACT_SOURCE_STATES.includes(status)) {
    return {
      state: 'Not confirmed yet',
      why: `A call is scheduled for this request and has not been logged yet, so it cannot be confirmed or enrolled yet.`,
      next: caps.canNote
        ? 'Log what happened on the call from the admission page. The request can be confirmed after that.'
        : null,
    }
  }

  // Deferred: back into the follow-up queue first, which is what the Defer
  // decision left as the only way on.
  if (QUEUE_SOURCE_STATES.includes(status)) {
    return {
      state: 'Not confirmed yet',
      why: `This request is ${label}, so it cannot be confirmed or enrolled while it is set aside.`,
      next: caps.canNote
        ? 'Add the request back to the follow-up queue from the admission page when the family is ready.'
        : null,
    }
  }

  // Unreachable against today's nine states, and deliberately mute rather than
  // guessing if a tenth ever arrives.
  return {
    state: 'Not confirmed yet',
    why: `This request is ${label} and cannot be enrolled from that stage.`,
    next: null,
  }
}

/**
 * The one-line version, for a table cell where a heading and two sentences will
 * not fit. Same source, same silences.
 */
export function admissionEnrollmentSummary(
  status: AdmissionStatusValue,
  caps: { canDecide?: boolean; canNote?: boolean } = {},
): string {
  const g = admissionEnrollmentGuidance(status, caps)
  return g.next ? `${g.why} ${g.next}` : g.why
}

// ---------------------------------------------------------------------------
// PILOT-HARDENING-F1 — the step after creating an enrollment that has no group.
//
// One helper, because one business condition must not be explained two
// different ways on two screens. Both EnrollmentForm and AdmissionEnroll can
// finish with a group-less enrollment, and the operator's next move is the same
// in both: reach the student's Enrollments tab, where Assign group already
// lives. What differed before was that neither screen said so — one navigated
// away silently, the other pointed at "the group screens", which is not where
// the action is.
//
// Two rules this helper is careful about:
//
//   * IT NAVIGATES, IT DOES NOT ACT. Nothing here assigns a group or activates
//     an enrollment. Group assignment and activation stay the two separate
//     commands they already are, reached by the operator on the tab that owns
//     them. A group is never chosen automatically and never created.
//
//   * IT PROMISES NOTHING THE CALLER CANNOT DO. `next` follows the same
//     convention as `admissionEnrollmentGuidance` above: when the capability is
//     absent the state and the why still print — the operator is told where the
//     enrollment stands — and the next step is withheld rather than pointing at
//     a control that is not there. Withholding is not a workaround for the
//     missing permission and does not grant it; naming the gap is the screen's
//     job, in the permission language it already uses.
//
// The "why" states a rule the domain already enforces, not a new one:
// `Enrollment.activate()` refuses with "A group must be assigned before
// activating the enrollment" (domains/enrollment/entities/enrollment.py).
// ---------------------------------------------------------------------------

/**
 * The next step after a successful enrollment creation, or `null` when the
 * enrollment already has a group and there is therefore nothing to guide.
 *
 * `hasGroup` is the switch, so the "group already assigned, say nothing" rule
 * lives in exactly one place and both screens inherit it identically.
 */
export function enrollmentGroupGuidance(
  hasGroup: boolean,
  caps: { canAssignGroup?: boolean } = {},
): WorkflowGuidance | null {
  if (hasGroup) return null
  return {
    state: 'Enrollment created — no group yet',
    // Opens with the same three words the admission outcome card has always
    // used, because the thing that must not be lost is the plain statement that
    // this enrollment has no group. What changes is the second half: it used to
    // send the operator to "the group screens", which is not where Assign group
    // lives.
    why: 'No group yet — a group must be assigned before this enrollment can be activated.',
    next: caps.canAssignGroup
      ? 'Assign a group on the student’s Enrollments tab to continue.'
      : null,
  }
}

/**
 * The existing Student 360 deep link for a student's enrollments.
 *
 * Not a new route and not a new screen: `/students/:studentId` already hosts the
 * tabbed workspace and already reads the tab from `?tab=` (P-10, "route is
 * state"), where `enrollments` is the registered tab id. Spelled out here once
 * so both flows hand off to the same address instead of each inventing one —
 * and so neither relies on `enrollments` merely happening to be the default.
 */
export function studentEnrollmentsPath(studentId: string): string {
  return `/students/${encodeURIComponent(studentId)}?tab=enrollments`
}

// ---------------------------------------------------------------------------
// Failure states (§7): five different problems, five different sentences.
//
// The category comes from the HTTP status and the platform's own error code —
// both of which the API already returns — never from reading the message text.
// `_fail` on the backend maps NOT_FOUND→404, INVALID_STATE→422, CONFLICT→409,
// VALIDATION→400, so the split below is a reading of the contract rather than a
// guess about wording, and no field was added to obtain it.

export type FailureCategory =
  /** The request never left the building. */
  | 'NETWORK'
  /** 401/403 — already in operator language by REPAIR-03. */
  | 'PERMISSION'
  /** 404 — the thing being acted on is not there. */
  | 'NOT_FOUND'
  /** 409/422 — the workflow refuses this from where the record stands. */
  | 'STATE'
  /** 400 — something the command needs is missing or disagrees. */
  | 'VALIDATION'
  /** Anything else, including a 5xx. */
  | 'UNEXPECTED'

export function failureCategory(
  status: number,
  code?: string | null,
): FailureCategory {
  if (status === 0 || code === 'NETWORK') return 'NETWORK'
  if (status === 401 || status === 403) return 'PERMISSION'
  if (status === 404) return 'NOT_FOUND'
  if (status === 409 || status === 422) return 'STATE'
  if (status === 400) return 'VALIDATION'
  return 'UNEXPECTED'
}

export interface FailureDescription {
  category: FailureCategory
  /** The house sentence: what did not happen, and what the operator does. */
  message: string
  /** The server's own reason, kept as a second line where it adds something.
   *  Never parsed, never rewritten — and dropped where it would only repeat
   *  the house sentence or name plumbing. */
  detail: string | null
}

/**
 * Turn one failed `ApiResult` into an operator-facing explanation.
 *
 * `action` names the thing that did not happen, as a noun phrase the sentence
 * can carry — "the enrollment", "the guardian search". It is the caller's job
 * to say what it was doing, because only the caller knows.
 */
export function describeFailure(
  status: number,
  error: { code?: string | null; message?: string | null } | null | undefined,
  action: string,
): FailureDescription {
  const category = failureCategory(status, error?.code)
  const raw = (error?.message ?? '').trim()
  const detail = raw === '' ? null : raw

  switch (category) {
    case 'NETWORK':
      // The wire message names a backend, which is not the operator's concern.
      return {
        category,
        message: `We couldn't reach the school system, so ${action} did not go through. Check the connection and try again.`,
        detail: null,
      }
    case 'PERMISSION':
      // REPAIR-03 already rewrote this one at the client boundary. Repeating
      // that work here would give the operator two different sentences for the
      // same refusal, so the message is passed through untouched.
      return {
        category,
        message: detail ?? `You don't have permission to complete ${action}.`,
        detail: null,
      }
    case 'NOT_FOUND':
      return {
        category,
        message: `${capitalize(action)} could not be completed because a record it refers to was not found. Reload the page — it may have changed since it was opened.`,
        detail,
      }
    case 'STATE':
      return {
        category,
        message: `${capitalize(action)} cannot continue from where this record currently stands.`,
        detail,
      }
    case 'VALIDATION':
      return {
        category,
        message: `${capitalize(action)} needs something that is missing or does not match.`,
        detail,
      }
    default:
      return {
        category,
        message: `${capitalize(action)} did not go through. Try again, and tell a School Admin if it keeps failing.`,
        detail,
      }
  }
}

/** The same explanation as one string, for the many call sites that hold a
 *  single `string | null` of error state and render it through `<ErrorState>`. */
export function failureText(
  status: number,
  error: { code?: string | null; message?: string | null } | null | undefined,
  action: string,
): string {
  const d = describeFailure(status, error, action)
  return d.detail ? `${d.message} The system reported: ${d.detail}` : d.message
}

/**
 * The read-failure counterpart. A failed GET is not a refused command: nothing
 * was attempted, so nothing was lost, and the sentence says "we couldn't show
 * you this" rather than "your action did not go through". `subject` names what
 * failed to arrive — "this admission", "the guardians on this student".
 */
export function describeLoadFailure(
  status: number,
  error: { code?: string | null; message?: string | null } | null | undefined,
  subject: string,
): FailureDescription {
  const category = failureCategory(status, error?.code)
  const raw = (error?.message ?? '').trim()
  const detail = raw === '' ? null : raw

  switch (category) {
    case 'NETWORK':
      return {
        category,
        message: `We couldn't load ${subject}. Check the connection and try again.`,
        detail: null,
      }
    case 'PERMISSION':
      return { category, message: detail ?? `You don't have permission to view ${subject}.`, detail: null }
    case 'NOT_FOUND':
      return {
        category,
        message: `${capitalize(subject)} could not be found. It may have been removed, or this link may be out of date.`,
        detail: null,
      }
    default:
      return {
        category,
        message: `We couldn't load ${subject}. Try again, and tell a School Admin if it keeps failing.`,
        detail,
      }
  }
}

/** `describeLoadFailure` as one string, for `<ErrorState message>`. */
export function loadFailureText(
  status: number,
  error: { code?: string | null; message?: string | null } | null | undefined,
  subject: string,
): string {
  const d = describeLoadFailure(status, error, subject)
  return d.detail ? `${d.message} The system reported: ${d.detail}` : d.message
}

function capitalize(s: string): string {
  return s.length === 0 ? s : s[0].toUpperCase() + s.slice(1)
}

// ---------------------------------------------------------------------------
// Guardian (§6).
//
// One shared sentence, because the three screens that mention a guardian on the
// enrollment path were each saying something slightly different about whether
// one is needed. Nothing in the product requires a guardian to enrol — the
// enroll command asks for a student and a subject and nothing else — so the
// wording says "optional" plainly rather than hinting at a rule that does not
// exist. And it says what enrolling does NOT do, because the operator's real
// question at that moment is whether pressing the button will change the
// guardian: it will not.
export const GUARDIAN_LINK_OPTIONAL =
  'A guardian is optional here: enrolling does not require one, and enrolling never adds or changes a guardian.'
