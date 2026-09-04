import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { STATUS_LABELS, StatusBadge } from './ui'

// ACT-03 (P-11): human labels at the presentation boundary. The guard below
// is what keeps this act inside its boundary — a label asserts a capability, so
// the map may cover only statuses the product can both **produce** and **act
// on**, plus the shipped client-derived finance statuses.
//
// ACT-22 admitted CONFIRMED as the sole source state of the enrollment request,
// and held the other §19.3 pipeline states out because ACT-17 field 8 deferred
// the pipeline UI: they were producible with no control anywhere.
//
// Admission V2 builds that UI, so the deferral is discharged and the five join
// the list: WAITING and DEFERRED are reached by queue-for-follow-up and defer,
// CONTACT_SCHEDULED and CONTACTED by schedule-contact and record-contact, and
// DECLINED by decline — each with its own control on the workspace and its own
// bucket on the queue. The rule is unchanged; what changed is which capabilities
// exist. Anything §19.3 does not define stays forbidden below.
const SHIPPED_TOKENS = [
  'NEW', 'WAITING', 'CONTACT_SCHEDULED', 'CONTACTED', 'DEFERRED',
  'CONFIRMED', 'DECLINED', 'ENROLLED', 'CANCELLED',
  'PENDING', 'WAITING_PLACEMENT', 'WAITING_PAYMENT', 'ACTIVE', 'PAUSED',
  'PROMOTED', 'TRANSFERRED', 'WITHDRAWN', 'FAILED', 'COMPLETED',
  'PLANNING', 'OPEN', 'ARCHIVED',
  'SCHEDULED', 'IN_PROGRESS', 'PUBLISHED', 'PASS', 'FAIL',
  'POSTPONED',
  'PRESENT', 'LATE', 'ABSENT', 'EXCUSED',
  'DRAFT', 'RETIRED', 'ISSUED', 'REVOKED', 'RECORDED',
  'SUSPENDED', 'GRADUATED',
  // The ADR-037 §5 / ADR-038 §5 lifecycle projection is ACTIVE <-> INACTIVE.
  // Both sides are producible and actionable: every screen that renders an
  // `is_active` flag can reach INACTIVE, and deactivation is a shipped control,
  // so the label asserts a capability that exists.
  'INACTIVE',
  'PAID', 'PARTIALLY_PAID', 'UNPAID',
]

// The nine §19.3 states, exactly. A tenth admission state would be an invented
// state, which is what the second half of the guard reads the map for.
const ADMISSION_TOKENS = [
  'NEW', 'WAITING', 'CONTACT_SCHEDULED', 'CONTACTED', 'DEFERRED',
  'CONFIRMED', 'DECLINED', 'ENROLLED', 'CANCELLED',
]

describe('StatusBadge labels (ACT-03 / P-11)', () => {
  it('renders human labels for the live Admission statuses', () => {
    render(<div><StatusBadge status="NEW" /><StatusBadge status="WAITING" /><StatusBadge status="CONTACT_SCHEDULED" /><StatusBadge status="CONTACTED" /><StatusBadge status="DEFERRED" /><StatusBadge status="CONFIRMED" /><StatusBadge status="DECLINED" /><StatusBadge status="ENROLLED" /><StatusBadge status="CANCELLED" /></div>)
    expect(screen.getByText('New request')).toBeTruthy()
    expect(screen.getByText('Waiting for follow-up')).toBeTruthy()
    expect(screen.getByText('Contact scheduled')).toBeTruthy()
    expect(screen.getByText('Contacted')).toBeTruthy()
    expect(screen.getByText('Deferred')).toBeTruthy()
    expect(screen.getByText('Confirmed')).toBeTruthy()
    expect(screen.getByText('Declined')).toBeTruthy()
    expect(screen.getByText('Enrolled')).toBeTruthy()
    expect(screen.getByText('Cancelled')).toBeTruthy()
  })

  it('keeps the explicit label override', () => {
    render(<StatusBadge status="NEW" label="Custom" />)
    expect(screen.getByText('Custom')).toBeTruthy()
  })

  it('falls back to the raw token for unmapped values instead of inventing a label', () => {
    render(<StatusBadge status="SOMETHING_ELSE" />)
    expect(screen.getByText('SOMETHING_ELSE')).toBeTruthy()
  })

  it('guard: the map contains no state outside the shipped enums', () => {
    for (const key of Object.keys(STATUS_LABELS)) {
      expect(SHIPPED_TOKENS, `unexpected status label key: ${key}`).toContain(key)
    }
    // Every §19.3 state is labelled — an unlabelled one would show the operator
    // a raw token on a screen that can now produce it.
    for (const token of ADMISSION_TOKENS) {
      expect(STATUS_LABELS[token], `unlabelled admission state: ${token}`).toBeTruthy()
    }
    // …and nothing beyond it. OVERPAID is the unshipped finance status; the rest
    // are the admission states this workspace is forbidden to invent — overdue
    // is a reading of next_follow_up_date, a waiting list is not a state, and
    // §19.4 has no reopen edge, so none of them may earn a label.
    for (const forbidden of ['OVERPAID', 'OVERDUE', 'EXPIRED', 'ON_HOLD', 'WAITLISTED', 'REOPENED', 'REQUEUED']) {
      expect(STATUS_LABELS[forbidden]).toBeUndefined()
    }
  })
})
