import { describe, expect, it } from 'vitest'
import {
  GUARDIAN_LINK_OPTIONAL,
  admissionEnrollmentGuidance,
  admissionEnrollmentSummary,
  describeFailure,
  describeLoadFailure,
  enrollmentGroupGuidance,
  failureCategory,
  failureText,
  loadFailureText,
  statusText,
  studentEnrollmentsPath,
} from './operatorGuidance'
import { CONFIRM_SOURCE_STATES } from '../api/admissionFollowUp'
import type { AdmissionStatusValue } from '../api/client'

// REPAIR-04 — the guidance helper, over all nine admission states and all five
// failure kinds §7 asks to be told apart.
//
// The helper is where the repair's one rule lives: a sentence may name an action
// only if the workflow actually offers it. That makes this suite the exhaustive
// half of the repair — the screen tests below it show the sentences reaching an
// operator, and these show that no state, and no missing claim, produces a
// sentence the server would refuse.

const ALL_STATES: readonly AdmissionStatusValue[] = [
  'NEW', 'WAITING', 'CONTACT_SCHEDULED', 'CONTACTED', 'DEFERRED',
  'CONFIRMED', 'DECLINED', 'CANCELLED', 'ENROLLED',
]

// ADR-033 §19.4 gives these four no edge to CONFIRMED — CONTACT_SCHEDULED and
// DEFERRED route through a recorded contact or the follow-up queue first, and
// the two terminal ones have no outgoing edge at all. Every one of them used to
// be told to "confirm it first" regardless, which is the defect this repair was
// opened for.
const CANNOT_REACH_CONFIRMED: readonly AdmissionStatusValue[] = [
  'CONTACT_SCHEDULED', 'DEFERRED', 'DECLINED', 'CANCELLED',
]

/** The exact imperative the Confirm button answers to. It may appear for the
 *  three source states of that edge, and nowhere else. */
const CONFIRM_IMPERATIVE = 'Confirm the request on the admission page'

const FULL_CAPS = { canDecide: true, canNote: true }

describe('REPAIR-04 — admissionEnrollmentGuidance (state / why / next)', () => {
  it('answers all four operator questions for every one of the nine states', () => {
    for (const status of ALL_STATES) {
      const g = admissionEnrollmentGuidance(status, FULL_CAPS)
      // 1 "What is the current state?" and 2 "Why can't I continue?" are never
      // withheld: only the next step is allowed to be absent.
      expect(g.state.length).toBeGreaterThan(0)
      expect(g.why.length).toBeGreaterThan(0)
      expect(g.why.endsWith('.')).toBe(true)
      // No domain plumbing on the way out: no status token, no ADR citation, no
      // permission code.
      expect(g.state + ' ' + g.why + ' ' + (g.next ?? '')).not.toMatch(/ADR-|§|\b[A-Z]{3,}_[A-Z]{3,}\b|admission\./)
      expect(`${g.state} ${g.why}`).not.toContain(status)
    }
  })

  it('names confirming as the next step only from the three states it is legal from', () => {
    for (const status of ALL_STATES) {
      const next = admissionEnrollmentGuidance(status, FULL_CAPS).next ?? ''
      expect(next.includes(CONFIRM_IMPERATIVE)).toBe(CONFIRM_SOURCE_STATES.includes(status))
    }
    // The four the old wording lied to, stated explicitly rather than derived.
    for (const status of CANNOT_REACH_CONFIRMED) {
      expect(admissionEnrollmentGuidance(status, FULL_CAPS).next ?? '').not.toContain(CONFIRM_IMPERATIVE)
    }
  })

  it('sends a scheduled call to the call log, and a deferred request to the queue', () => {
    // Both are real edges the admission screen offers, so both may be named.
    expect(admissionEnrollmentGuidance('CONTACT_SCHEDULED', FULL_CAPS)).toEqual({
      state: 'Not confirmed yet',
      why: 'A call is scheduled for this request and has not been logged yet,'
        + ' so it cannot be confirmed or enrolled yet.',
      next: 'Log what happened on the call from the admission page.'
        + ' The request can be confirmed after that.',
    })
    expect(admissionEnrollmentGuidance('DEFERRED', FULL_CAPS)).toEqual({
      state: 'Not confirmed yet',
      why: 'This request is deferred, so it cannot be confirmed or enrolled while it is set aside.',
      next: 'Add the request back to the follow-up queue from the admission page when the family is ready.',
    })
  })

  it('calls a confirmed request ready, and an enrolled one done, with nothing left to do', () => {
    expect(admissionEnrollmentGuidance('CONFIRMED', FULL_CAPS)).toEqual({
      state: 'Ready for enrollment',
      why: 'This request is confirmed, so the enrollment can be created from it.',
      next: null,
    })
    const enrolled = admissionEnrollmentGuidance('ENROLLED', FULL_CAPS)
    expect(enrolled.state).toBe('Already enrolled')
    expect(enrolled.next).toBeNull()
  })

  it('closes a declined or cancelled request without hinting at a reopen', () => {
    for (const status of ['DECLINED', 'CANCELLED'] as AdmissionStatusValue[]) {
      const g = admissionEnrollmentGuidance(status, FULL_CAPS)
      expect(g.state).toBe('Enrollment unavailable')
      expect(g.why).toContain('closed')
      // §19.4 has no edge out of either, and OD-1 item 5 has no reopen: the next
      // line points at a NEW request, which is the only thing that exists.
      expect(g.next).toBe('A family who comes back is recorded as a new admission request.')
      expect(g.next).not.toMatch(/reopen|re-open|restore|undo/i)
    }
  })

  it('withholds the next step, and only the next step, when the claim for it is missing', () => {
    // No `admission.decide`: the Confirm button is not on the page, so naming it
    // would send the operator looking for a control that is not there.
    for (const status of CONFIRM_SOURCE_STATES) {
      const withClaim = admissionEnrollmentGuidance(status, FULL_CAPS)
      const without = admissionEnrollmentGuidance(status, { canDecide: false, canNote: true })
      expect(without.next).toBeNull()
      expect(without.state).toBe(withClaim.state)
      expect(without.why).toBe(withClaim.why)
    }
    // No `admission.create`: the contact log and the follow-up queue go the same way.
    for (const status of ['CONTACT_SCHEDULED', 'DEFERRED'] as AdmissionStatusValue[]) {
      expect(admissionEnrollmentGuidance(status, { canDecide: true, canNote: false }).next).toBeNull()
      expect(admissionEnrollmentGuidance(status, { canDecide: true, canNote: false }).why)
        .toBe(admissionEnrollmentGuidance(status, FULL_CAPS).why)
    }
    // A caller that passes nothing gets the states and the whys, and no promises.
    for (const status of ALL_STATES) {
      const bare = admissionEnrollmentGuidance(status)
      expect(bare.why.length).toBeGreaterThan(0)
      if (!['ENROLLED', 'CONFIRMED', 'DECLINED', 'CANCELLED'].includes(status)) {
        expect(bare.next).toBeNull()
      }
    }
  })
})

describe('REPAIR-04 — the one-line summary and the status label', () => {
  it('is the why alone when there is nothing to do, and why + next when there is', () => {
    expect(admissionEnrollmentSummary('CONFIRMED', FULL_CAPS))
      .toBe(admissionEnrollmentGuidance('CONFIRMED', FULL_CAPS).why)
    const g = admissionEnrollmentGuidance('NEW', FULL_CAPS)
    expect(admissionEnrollmentSummary('NEW', FULL_CAPS)).toBe(`${g.why} ${g.next}`)
    // One line for one table cell: no newline, no bullet, no markup.
    for (const status of ALL_STATES) {
      expect(admissionEnrollmentSummary(status, FULL_CAPS)).not.toMatch(/[\n•<]/)
    }
  })

  it('prints the label for every admission state, and never the token', () => {
    expect(ALL_STATES.map((s) => statusText(s))).toEqual([
      'New request', 'Waiting for follow-up', 'Contact scheduled', 'Contacted', 'Deferred',
      'Confirmed', 'Declined', 'Cancelled', 'Enrolled',
    ])
    // An unlabelled oddity is shown as itself rather than as a blank (P-06).
    expect(statusText('SOMETHING_NEW')).toBe('SOMETHING_NEW')
    expect(statusText(null)).toBe('unknown')
    expect(statusText('')).toBe('unknown')
  })
})

// ---------------------------------------------------------------------------
// §7 — five kinds of failure, five different sentences.
// ---------------------------------------------------------------------------

describe('REPAIR-04 — failureCategory reads the transport, never the wording', () => {
  it('maps the platform\'s own statuses and codes to the five kinds', () => {
    expect(failureCategory(0, 'NETWORK')).toBe('NETWORK')
    expect(failureCategory(0)).toBe('NETWORK')
    expect(failureCategory(401)).toBe('PERMISSION')
    expect(failureCategory(403)).toBe('PERMISSION')
    expect(failureCategory(404)).toBe('NOT_FOUND')
    // `_fail` maps INVALID_STATE→422 and CONFLICT→409: both mean "not from here".
    expect(failureCategory(409)).toBe('STATE')
    expect(failureCategory(422)).toBe('STATE')
    expect(failureCategory(400)).toBe('VALIDATION')
    expect(failureCategory(500)).toBe('UNEXPECTED')
    expect(failureCategory(503)).toBe('UNEXPECTED')
  })
})

describe('REPAIR-04 — describeFailure (a command that did not go through)', () => {
  const cases: Array<[string, number, string | null, string]> = [
    ['NETWORK', 0, 'Network error — backend unreachable', 'NETWORK'],
    ['PERMISSION', 403, "You don't have permission to enroll students.", 'PERMISSION'],
    ['NOT_FOUND', 404, 'Admission request not found', 'NOT_FOUND'],
    ['STATE', 422, 'Admission is not CONFIRMED', 'STATE'],
    ['VALIDATION', 400, 'subject_id is required', 'VALIDATION'],
    ['UNEXPECTED', 500, 'Internal Server Error', 'UNEXPECTED'],
  ]

  it('gives each kind its own sentence — no two are the same generic error', () => {
    const sentences = cases.map(([, status, message]) =>
      describeFailure(status, { message }, 'the enrollment').message)
    expect(new Set(sentences).size).toBe(cases.length)
    for (const [, status, message, category] of cases) {
      expect(describeFailure(status, { message }, 'the enrollment').category).toBe(category)
    }
  })

  it('tells the operator the request never left the building, without naming the backend', () => {
    const d = describeFailure(0, { code: 'NETWORK', message: 'Network error — backend unreachable' }, 'the enrollment')
    expect(d.message).toBe(
      "We couldn't reach the school system, so the enrollment did not go through."
      + ' Check the connection and try again.',
    )
    // The wire text names plumbing, so it is dropped rather than appended.
    expect(d.detail).toBeNull()
    expect(failureText(0, { code: 'NETWORK', message: 'Network error — backend unreachable' }, 'the enrollment'))
      .not.toMatch(/backend|unreachable|HTTP/i)
  })

  it('passes a refusal through exactly as REPAIR-03 wrote it', () => {
    // REPAIR-03 humanises 403 once, at the client boundary. Re-wording it here
    // would give the operator two sentences for one refusal.
    const message = "You don't have permission to enroll students. Contact a School Admin if you need access."
    const d = describeFailure(403, { code: 'FORBIDDEN', message }, 'the enrollment')
    expect(d.message).toBe(message)
    expect(d.detail).toBeNull()
    expect(failureText(403, { code: 'FORBIDDEN', message }, 'the enrollment')).toBe(message)
    // And a 403 that arrived with nothing readable still reads as a refusal.
    expect(describeFailure(403, { message: '' }, 'the enrollment').message)
      .toBe("You don't have permission to complete the enrollment.")
  })

  it('separates a stale record, a refusing workflow and a missing field', () => {
    const notFound = describeFailure(404, { message: 'Admission request not found' }, 'the enrollment')
    expect(notFound.message).toMatch(/was not found\. Reload the page/)
    const state = describeFailure(422, { message: 'Admission is not CONFIRMED' }, 'the enrollment')
    expect(state.message).toBe('The enrollment cannot continue from where this record currently stands.')
    const validation = describeFailure(400, { message: 'subject_id is required' }, 'the enrollment')
    expect(validation.message).toBe('The enrollment needs something that is missing or does not match.')
    // The server's own reason is kept as a reported line — quoted, never parsed.
    for (const d of [notFound, state, validation]) expect(d.detail).not.toBeNull()
    expect(failureText(422, { message: 'Admission is not CONFIRMED' }, 'the enrollment'))
      .toBe('The enrollment cannot continue from where this record currently stands.'
        + ' The system reported: Admission is not CONFIRMED')
    // Nothing to report is not reported as an empty quote.
    expect(failureText(422, { message: '   ' }, 'the enrollment')).not.toMatch(/reported/)
  })
})

describe('REPAIR-04 — describeLoadFailure (nothing was attempted, so nothing was lost)', () => {
  it('says "we could not show you this" rather than "your action failed"', () => {
    for (const status of [0, 404, 500]) {
      const d = describeLoadFailure(status, { message: 'x' }, 'this admission')
      expect(d.message).not.toMatch(/did not go through|cannot continue/)
    }
    expect(describeLoadFailure(0, { code: 'NETWORK', message: 'Network error — backend unreachable' }, 'the enrollments').message)
      .toBe("We couldn't load the enrollments. Check the connection and try again.")
    expect(describeLoadFailure(404, { message: 'Student not found' }, 'this student').message)
      .toBe('This student could not be found. It may have been removed, or this link may be out of date.')
    expect(describeLoadFailure(500, { message: 'boom' }, 'the guardians for this student').message)
      .toBe("We couldn't load the guardians for this student. Try again, and tell a School Admin if it keeps failing.")
    expect(loadFailureText(500, { message: 'boom' }, 'the guardians for this student'))
      .toMatch(/The system reported: boom$/)
  })

  it('reuses the REPAIR-03 sentence for a read the operator may not perform', () => {
    const message = "You don't have permission to view enrollments. Contact a School Admin if you need access."
    expect(loadFailureText(403, { code: 'FORBIDDEN', message }, 'the enrollments')).toBe(message)
  })
})

describe('REPAIR-04 — the guardian sentence claims no rule', () => {
  it('says optional, and says what enrolling will not do', () => {
    expect(GUARDIAN_LINK_OPTIONAL).toContain('optional')
    expect(GUARDIAN_LINK_OPTIONAL).toContain('never adds or changes a guardian')
    // No mandatory rule, no ranking, no primary — none of which the product has.
    expect(GUARDIAN_LINK_OPTIONAL).not.toMatch(/required|must|primary|main guardian/i)
  })
})

// ---------------------------------------------------------------------------
// PILOT-HARDENING-F1 — the guidance for an enrollment created with no group.
//
// One helper, two screens, so the suite pins the two rules that make it safe:
// it stays silent when nothing is missing, and it names an action only for a
// principal who can perform it.
// ---------------------------------------------------------------------------
describe('PILOT-HARDENING-F1 — enrollmentGroupGuidance (state / why / next)', () => {
  it('says nothing when the enrollment already has its group', () => {
    // The switch lives here, so both screens inherit the same silence rather
    // than each deciding for itself whether to nag.
    expect(enrollmentGroupGuidance(true, { canAssignGroup: true })).toBeNull()
    expect(enrollmentGroupGuidance(true, { canAssignGroup: false })).toBeNull()
    expect(enrollmentGroupGuidance(true)).toBeNull()
  })

  it('states the missing group and the rule that makes it matter', () => {
    const g = enrollmentGroupGuidance(false, { canAssignGroup: true })
    expect(g).not.toBeNull()
    expect(g!.state).toMatch(/no group yet/i)
    // The plain statement that has always been on the admission outcome card.
    expect(g!.why).toMatch(/No group yet/)
    // This is the domain's own rule (Enrollment.activate refuses without a
    // group), not a new one invented for the sake of the message.
    expect(g!.why).toMatch(/before this enrollment can be activated/)
  })

  it('names the next step only for a principal who can take it', () => {
    expect(enrollmentGroupGuidance(false, { canAssignGroup: true })!.next)
      .toMatch(/Enrollments tab/)
    // Withheld, not watered down — the same convention the admission guidance
    // follows: no action is named that the app would then refuse.
    expect(enrollmentGroupGuidance(false, { canAssignGroup: false })!.next).toBeNull()
    expect(enrollmentGroupGuidance(false)!.next).toBeNull()
    // The state and the why still print without the capability.
    expect(enrollmentGroupGuidance(false)!.why).toMatch(/No group yet/)
  })

  it('claims no assignment and no activation of its own', () => {
    const g = enrollmentGroupGuidance(false, { canAssignGroup: true })!
    for (const sentence of [g.state, g.why, g.next ?? '']) {
      // Guidance navigates; it never reports an act it did not perform.
      expect(sentence).not.toMatch(/has been assigned|has been activated|was activated|is now active/i)
    }
  })
})

describe('PILOT-HARDENING-F1 — studentEnrollmentsPath is the existing deep link', () => {
  it('targets the Student 360 route and its registered enrollments tab', () => {
    expect(studentEnrollmentsPath('stu-1')).toBe('/students/stu-1?tab=enrollments')
  })

  it('is one address for both flows, not two conventions', () => {
    // Spelled out once so EnrollmentForm and AdmissionEnroll cannot drift.
    expect(studentEnrollmentsPath('stu-1')).toMatch(/^\/students\/[^/]+\?tab=enrollments$/)
    expect(studentEnrollmentsPath('abc-123')).toBe('/students/abc-123?tab=enrollments')
  })
})
