import type { ReactNode } from 'react'
import { useAuth } from '../auth/AuthContext'

export function LoadingState({ label = 'Loading…' }: { label?: string }) {
  return <div className="loading-state" role="status">{label}</div>
}

export function EmptyState({ title, hint }: { title: string; hint?: string }) {
  return (
    <div className="empty-state">
      <h3>{title}</h3>
      {hint ? <p>{hint}</p> : null}
    </div>
  )
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div className="alert alert-error" role="alert">
      {message}
    </div>
  )
}

// P-11 (ACT-03): human-readable labels for the status tokens shipped backend
// enums can actually produce (plus the shipped client-derived finance
// statuses). Adding a key for a state that does not exist — e.g. the ADR-011
// OVERPAID invoice state — is forbidden: a label asserts a capability. ACT-11
// removed the OVERPAID entry from the badge map below for exactly that reason:
// F-4 makes overpayment impossible (``amount <= balance``), so the state was
// unreachable.
export const STATUS_LABELS: Record<string, string> = {
  // Admission (admission_status.py) — the full ADR-033 §19.3 nine-state
  // pipeline. The five states below used to be deliberately unlabelled, on the
  // rule that "a label asserts a capability" and no screen could reach them:
  // ACT-17 field 8 deferred the pipeline UI, so WAITING/CONTACT_SCHEDULED/
  // CONTACTED/DEFERRED/DECLINED existed in the backend with no control anywhere.
  //
  // Admission V2 builds that UI — queue-for-follow-up, schedule-contact,
  // record-contact, defer and decline are all now on the workspace — so the
  // capability the labels assert is the one that exists. The set is exactly
  // §19.3's nine and no more: there is no OVERDUE, no EXPIRED and no ON_HOLD,
  // because §19.4's matrix has no edge to them (and the overdue *bucket* on the
  // queue is a client-side reading of a date, not a state).
  NEW: 'New request',
  WAITING: 'Waiting for follow-up',
  CONTACT_SCHEDULED: 'Contact scheduled',
  CONTACTED: 'Contacted',
  DEFERRED: 'Deferred',
  CONFIRMED: 'Confirmed',
  DECLINED: 'Declined',
  ENROLLED: 'Enrolled',
  CANCELLED: 'Cancelled',
  // Enrollment (enrollment_status.py)
  PENDING: 'Pending',
  WAITING_PLACEMENT: 'Waiting for placement',
  WAITING_PAYMENT: 'Waiting for payment',
  ACTIVE: 'Active',
  PAUSED: 'Paused',
  PROMOTED: 'Promoted',
  TRANSFERRED: 'Transferred',
  WITHDRAWN: 'Withdrawn',
  FAILED: 'Failed',
  COMPLETED: 'Completed',
  // Group (group_status.py)
  PLANNING: 'Planning',
  OPEN: 'Open',
  ARCHIVED: 'Archived',
  // Assessment (assessment_status.py) + result pass/fail
  SCHEDULED: 'Scheduled',
  IN_PROGRESS: 'In progress',
  PUBLISHED: 'Published',
  PASS: 'Pass',
  FAIL: 'Fail',
  // Lessons (lesson_status.py)
  POSTPONED: 'Postponed',
  // Attendance (attendance_status.py)
  PRESENT: 'Present',
  LATE: 'Late',
  ABSENT: 'Absent',
  EXCUSED: 'Excused',
  // Documents / certificates / templates (ADR-045) + finance refund
  DRAFT: 'Draft',
  RETIRED: 'Retired',
  ISSUED: 'Issued',
  REVOKED: 'Revoked',
  RECORDED: 'Recorded',
  // Student (student.py)
  SUSPENDED: 'Suspended',
  GRADUATED: 'Graduated',
  // Student / academic-year lifecycle projection (ADR-037 §5, ADR-038 §5) —
  // ACTIVE <-> INACTIVE only. ACTIVE is already labelled above; INACTIVE was
  // missing, so every screen rendering a deactivated student, academic year or
  // teaching capability showed the raw token.
  INACTIVE: 'Inactive',
  // Finance — invoice_status.py + the shipped client-derived FinStatus
  PAID: 'Paid',
  PARTIALLY_PAID: 'Partially paid',
  UNPAID: 'Unpaid',
}

// ACT-29 (Enrollment V2): the same "no raw token in the UI" rule as
// STATUS_LABELS, for the guardian-link relationship (guardian_relationship.py).
// The three keys are the whole enum. Order carries no meaning and none of them
// is a rank: §18.10 item 4 forbids a primary/emergency/pickup badge, so FATHER
// reading before MOTHER in this literal is alphabetical accident, not priority.
export const GUARDIAN_RELATIONSHIP_LABELS: Record<string, string> = {
  FATHER: 'Father',
  MOTHER: 'Mother',
  OTHER: 'Other',
}

// ACT-01 (Admission as the single student intake): the same rule for the
// applicant's gender (applicant_gender.py). Two keys, which is the whole enum —
// there is deliberately no third. `students.gender` is NOT NULL with exactly
// MALE and FEMALE and no ratified default, so a label map that carried
// "Unknown" or "Unspecified" would be offering a value the schema refuses and
// inviting the fabrication OWNER DECISION 1 forbids. Where the gender is not
// known, the screen says it is not known; it does not reach for a fourth word.
export const GENDER_LABELS: Record<string, string> = {
  MALE: 'Male',
  FEMALE: 'Female',
}

// ACT-30 (Groups + Teacher Assignment V2): the ratified assignment roles
// (teacher_assignment/value_objects.py AssignmentRole, R3) — exactly these
// three, which is the whole enum. The labels describe the teaching role only;
// they deliberately imply no seniority, no pay band and no workload, none of
// which the ratified model carries.
export const TEACHER_ASSIGNMENT_ROLE_LABELS: Record<string, string> = {
  PRIMARY: 'Main teacher',
  CO_TEACHER: 'Co-teacher',
  SUBSTITUTE: 'Substitute',
}

export function teacherRoleLabel(role?: string | null): string {
  if (!role) return '—'
  return TEACHER_ASSIGNMENT_ROLE_LABELS[role] ?? role
}

export function StatusBadge({ status, label }: { status?: string; label?: string }) {
  if (!status) return null
  const map: Record<string, string> = {
    ACTIVE: 'badge-success',
    COMPLETED: 'badge-success',
    OPEN: 'badge-success',
    SCHEDULED: 'badge-neutral',
    IN_PROGRESS: 'badge-warning',
    PLANNING: 'badge-neutral',
    PAUSED: 'badge-warning',
    CANCELLED: 'badge-danger',
    POSTPONED: 'badge-warning',
    ABSENT: 'badge-danger',
    PRESENT: 'badge-success',
    LATE: 'badge-warning',
    EXCUSED: 'badge-neutral',
    RETIRED: 'badge-neutral',
    PAID: 'badge-success',
    PARTIALLY_PAID: 'badge-warning',
    UNPAID: 'badge-danger',
    PENDING: 'badge-neutral',
    RECORDED: 'badge-neutral',
    // Admission V2 — the two §19.3 outcomes that carry a colour, matching how
    // CANCELLED and COMPLETED already read elsewhere. The five working states
    // (WAITING, CONTACT_SCHEDULED, CONTACTED, DEFERRED, and NEW) take the
    // neutral fallback deliberately: an applicant waiting for a call is not a
    // warning, and DEFERRED is not terminal (OD-1 item 4), so tinting either
    // amber would tell the desk something §19.4 does not say.
    CONFIRMED: 'badge-success',
    ENROLLED: 'badge-success',
    DECLINED: 'badge-danger',
  }
  return <span className={`badge ${map[status] ?? 'badge-neutral'}`}>{label ?? STATUS_LABELS[status] ?? status}</span>
}

export function DetailItem({ label, value }: { label: string; value?: ReactNode }) {
  return (
    <div className="detail-item">
      <div className="detail-label">{label}</div>
      <div className="detail-value">{value ?? '—'}</div>
    </div>
  )
}

export function PermissionGate({
  permission,
  children,
  fallback = null,
}: {
  permission: string
  children: ReactNode
  fallback?: ReactNode
}) {
  const { user } = useAuth()
  const allowed = user?.permissions?.includes(permission) ?? false
  return allowed ? <>{children}</> : <>{fallback}</>
}
