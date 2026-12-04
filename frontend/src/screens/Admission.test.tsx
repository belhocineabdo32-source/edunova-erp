import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent, within } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import { api } from '../api/client'
import AdmissionsList from '../screens/AdmissionsList'
import AdmissionForm from '../screens/AdmissionForm'
import AdmissionDetail from '../screens/AdmissionDetail'
import StudentDetail from '../screens/StudentDetail'
import EnrollmentsList from '../screens/EnrollmentsList'

const ADMISSION = 'adm-1'
const STUDENT = 'stu-1'
const PROGRAM = 'prg-1'
const LEVEL = 'lvl-1'
// ACT-24: a second level, because an override has to be *to* somewhere else and
// a recommended level has to be *chosen* — §20.6 forbids deriving or defaulting
// one, so the picker needs more than a single forced option.
const LEVEL2 = 'lvl-2'
const CURRICULUM = 'cur-1'
const ENROLLMENT = 'enr-1'
const SUBJECT = 'subj-1'
// ACT-01 — the guardian record an intake-complete request references, and the
// student a confirmation materializes. Two ids that are not `STUDENT`, because
// `STUDENT` is the pre-existing student the rest of this file's rows point at:
// a test that could not tell them apart could not prove the confirmation made a
// NEW student rather than reusing one that was already there.
const GUARDIAN = 'gua-1'
const MATERIALIZED_STUDENT = 'stu-9'

// ACT-21 (ADR-033 §19.5) — the append-only management-decision record. The
// mock keeps its own array so the append-only property is observable from the
// screen: recording never replaces a row.
let decisionRows: Record<string, unknown>[] = []

// ACT-22 — the mock carries the request's status so the corrected handoff
// ordering is observable end to end: NEW → confirm → CONFIRMED → enroll →
// ENROLLED. A static row could not show that the enroll control only exists
// after the confirmation, which is the whole point of the §19.4 edge.
let admissionStatus = 'NEW'
let admissionEnrollmentId: string | null = null

// ACT-19 — the stored projection of the latest contact attempt. Held on the mock
// rather than derived by the screen, because that is where it lives: §19.5 makes
// `next_follow_up_date` a column the server writes inside the same unit of work
// as the attempt, so a UI that computed it would be asserting a fact it cannot
// know. Scheduling sets it; recording a call either replaces it or clears it.
let admissionNextFollowUp: string | null = null

// ACT-17/18 (ADR-033 §19.5) — the two append-only logs behind the pipeline. The
// mock keeps its own arrays so append-only is observable from the screen: a
// transition adds a row and nothing rewrites one. The status log starts with the
// creation row, because a request in NEW has already been through one transition.
let statusHistoryRows: Record<string, unknown>[] = []
let contactAttemptRows: Record<string, unknown>[] = []

// Extra rows for the queue read only. Empty by default so every existing test
// still sees exactly one applicant; the ACT-19 bucket tests push their own rows
// after seeding and before rendering, because bucketing is a property of a
// *list* and one row cannot show which column a date lands in.
let extraAdmissionRows: Record<string, unknown>[] = []

/** A local YYYY-MM-DD `offset` days from today, built the same way the screen's
 *  `localDayKey` is. Relative rather than fixed on purpose: "overdue" is a
 *  comparison against the day the test runs, so a hard-coded date would pass in
 *  August 2026 and quietly stop meaning anything afterwards. */
function dayKey(offset: number): string {
  const d = new Date()
  d.setDate(d.getDate() + offset)
  const p = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}

// Every §19.4 transition, as the backend performs it: the log row and the new
// status in one step. Nothing in the mock can move the status without leaving the
// row behind, which is what makes the history assertions load-bearing.
function transition(to: string, reason: unknown = null) {
  statusHistoryRows = [...statusHistoryRows, {
    id: `sh-${statusHistoryRows.length + 1}`, school_id: 'sch-1',
    admission_request_id: ADMISSION, from_status: admissionStatus, to_status: to,
    changed_by: 'u1', changed_at: `2026-08-${20 + statusHistoryRows.length}T09:00:00Z`,
    reason: reason ?? null,
  }]
  admissionStatus = to
}

function attemptRow(overrides: Record<string, unknown> = {}) {
  return {
    id: `att-${contactAttemptRows.length + 1}`, school_id: 'sch-1',
    admission_request_id: ADMISSION,
    attempted_at: `2026-08-${20 + contactAttemptRows.length}T09:30:00Z`,
    attempted_by: 'u1', result: null, notes: null, next_follow_up_date: null,
    ...overrides,
  }
}

// The §19.4 source states, transcribed here so the mock refuses exactly what the
// server refuses. A screen that offered a control from the wrong state is then
// caught by a 409 in a test rather than trusted to review.
const SOURCES: Record<string, string[]> = {
  'schedule-contact': ['NEW', 'WAITING', 'CONTACTED', 'DEFERRED'],
  'record-contact': ['WAITING', 'CONTACT_SCHEDULED'],
  'queue-for-follow-up': ['NEW', 'CONTACT_SCHEDULED', 'CONTACTED', 'DEFERRED'],
  defer: ['NEW', 'WAITING', 'CONTACT_SCHEDULED', 'CONTACTED'],
  decline: ['NEW', 'WAITING', 'CONTACT_SCHEDULED', 'CONTACTED', 'DEFERRED'],
}

function conflict(route: string) {
  return {
    ok: false, status: 409,
    json: async () => ({
      code: 'CONFLICT',
      message: `Cannot ${route} a request in status ${admissionStatus}`,
    }),
  } as Response
}

// §19.5 — the reason belongs to the transition, and the whole body is optional
// (cancel sends none at all), so "no reason" has to survive as null rather than
// as the string "undefined".
function reasonOf(init?: RequestInit): unknown {
  if (!init?.body) return null
  const body = JSON.parse(String(init.body)) as Record<string, unknown>
  return body.reason ?? null
}

// ACT-13 — the note history (ACT-06's read half). The mock keeps its own array
// for the same reason the decision mock does: add-only is only observable if
// adding never replaces. Ordering is created_at ascending, which is the
// server's contract and what the screen must not re-sort.
let noteRows: Record<string, unknown>[] = []

// ACT-13 — the Arabic pair on the request. Held apart from `admissionRow` so a
// test can put a Latin-only request on the screen and assert the *absence* of
// the secondary line: P-07 forbids deriving Arabic from Latin, so "no Arabic
// name" must render as nothing at all rather than as a romanised echo.
let admissionArabic: { first_name_ar: string | null; last_name_ar: string | null } = {
  first_name_ar: null,
  last_name_ar: null,
}

// ACT-01 — the intake the request itself owns: the applicant's gender, and the
// relationship of the referenced guardian to the applicant. Both start unset,
// because the default row below points at an already-existing student and such a
// request owes neither (a gender is owed only until a Student exists).
let admissionGender: 'MALE' | 'FEMALE' | null = null
let admissionGuardianId: string | null = null
let admissionGuardianRelationship: 'FATHER' | 'MOTHER' | 'OTHER' | null = null
let admissionStudentId: string | null = STUDENT

/**
 * What the request still owes, derived here exactly as the server derives it in
 * `application/admission/handlers._missing_intake_data` — and NOT stored on the
 * row. Deriving is the point: a mock that carried a hand-written
 * `missing_intake_data` could hand the screen a row claiming nothing is missing
 * while carrying neither student nor gender, and every ACT-01 assertion below
 * would then be a test of the fixture rather than of the screen.
 *
 * The two rules are the server's: gender is owed only until a Student exists,
 * and a relationship is owed whenever a guardian is referenced and none was
 * captured.
 */
function missingIntakeData(): string[] {
  const missing: string[] = []
  if (admissionStudentId === null && admissionGender === null) missing.push('gender')
  if (admissionGuardianId !== null && admissionGuardianRelationship === null) {
    missing.push('guardian_relationship')
  }
  return missing
}

// ACT-24 (ADR-033 §20.6) — placement. Three arrays, because all three tables are
// append-shaped and the screen's job is to show that: recording never replaces a
// test, and an override never replaces the recommendation it stands beside. The
// rows carry no score, band or grade field — there is no such column to mock.
let placementTests: Record<string, unknown>[] = []
let placementResults: Record<string, unknown>[] = []
let placementOverrides: Record<string, unknown>[] = []

// ACT-25 (ADR-033 §20.7) — the placement gate. The refusal is a property of the
// backend, not of the screen: the program flag lives in the Program BC and this
// UI cannot read it, so the mock decides whether confirmation is refused and the
// screen's only job is to repeat the reason. Set to null once a result exists,
// mirroring a server that stops refusing when the requirement is met.
let confirmRefusal: { status: number; code: string; message: string } | null = null

const PLACEMENT_REFUSAL = {
  status: 422,
  code: 'INVALID_STATE',
  message:
    'This program requires a placement test, and none has been recorded for this '
    + 'request. Schedule a placement test and record its result before confirming.',
}

function decisionRow(overrides: Record<string, unknown> = {}) {
  return {
    id: `dec-${decisionRows.length + 1}`, school_id: 'sch-1',
    admission_request_id: ADMISSION, decision: 'open_group',
    decided_by: 'u1', decided_at: '2026-08-20T09:00:00Z', rationale: null,
    program_id: PROGRAM, level_id: LEVEL, pending_demand_count: 7,
    ...overrides,
  }
}

interface FetchCall {
  url: string
  init?: RequestInit
}

function admissionRow(overrides: Record<string, unknown> = {}) {
  return {
    id: ADMISSION, school_id: 'sch-1', first_name: 'Ann', last_name: 'Applicant',
    program_id: PROGRAM, level_id: LEVEL, status: admissionStatus,
    email: 'ann@example.com', phone: null, guardian_name: null, guardian_phone: null,
    // ACT-01 — the request's own intake answers and what it still owes. Read
    // from the module state above so a transition (confirm materializing a
    // student) changes the row the way the server's would.
    student_id: admissionStudentId,
    gender: admissionGender,
    guardian_id: admissionGuardianId,
    guardian_relationship: admissionGuardianRelationship,
    missing_intake_data: missingIntakeData(),
    enrollment_id: admissionEnrollmentId,
    next_follow_up_date: admissionNextFollowUp,
    first_name_ar: admissionArabic.first_name_ar,
    last_name_ar: admissionArabic.last_name_ar,
    created_at: '2026-08-15T10:00:00Z',
    ...overrides,
  }
}

function seedBackend(permissions: string[]) {
  const calls: FetchCall[] = []
  decisionRows = []
  placementTests = []
  placementResults = []
  placementOverrides = []
  admissionStatus = 'NEW'
  admissionEnrollmentId = null
  admissionNextFollowUp = null
  contactAttemptRows = []
  extraAdmissionRows = []
  // A request in NEW has already been through one transition, so the log is
  // never empty: `from_status: null` is the creation row (§19.5).
  statusHistoryRows = [{
    id: 'sh-0', school_id: 'sch-1', admission_request_id: ADMISSION,
    from_status: null, to_status: 'NEW', changed_by: 'u1',
    changed_at: '2026-08-15T10:00:00Z', reason: null,
  }]
  noteRows = []
  admissionArabic = { first_name_ar: null, last_name_ar: null }
  // ACT-01 — back to the default row: an existing student referenced, no intake
  // answers of its own, therefore nothing owed and no notice on the screen.
  admissionGender = null
  admissionGuardianId = null
  admissionGuardianRelationship = null
  admissionStudentId = STUDENT
  confirmRefusal = null
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    calls.push({ url: u, init })
    if (u.endsWith('/auth/login')) return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    if (u.endsWith('/users/me')) return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['SA'], permissions, tenant_id: 't1' }) } as Response
    // ACT-21: declared BEFORE the bare `/admission-requests/{id}` match so the
    // sub-resource is not swallowed by the request read.
    if (u.endsWith(`/admission-requests/${ADMISSION}/management-decisions`)) {
      if (init?.method === 'POST') {
        const body = JSON.parse(String(init.body)) as Record<string, unknown>
        const row = decisionRow(body)
        decisionRows = [...decisionRows, row]
        return { ok: true, status: 201, json: async () => row } as Response
      }
      return { ok: true, status: 200, json: async () => decisionRows } as Response
    }
    // ACT-24 — placement, also declared before the bare request read. Scheduling
    // resolves program_id and requires_flag_at_scheduling server-side, which is
    // why the POST body carries neither and this mock supplies both itself.
    if (u.endsWith(`/admission-requests/${ADMISSION}/placement-tests`)) {
      if (init?.method === 'POST') {
        const body = JSON.parse(String(init.body)) as Record<string, unknown>
        const n = placementTests.length + 1
        const row = {
          id: `pt-${n}`, school_id: 'sch-1', admission_request_id: ADMISSION,
          program_id: PROGRAM, requires_flag_at_scheduling: true, status: 'SCHEDULED',
          scheduled_date: (body.scheduled_date as string | undefined) ?? null,
          created_by: 'u1', created_at: `2026-08-2${n}T09:00:00Z`, updated_at: null,
        }
        placementTests = [...placementTests, row]
        return { ok: true, status: 201, json: async () => row } as Response
      }
      return { ok: true, status: 200, json: async () => placementTests } as Response
    }
    const resultPath = u.match(/\/placement-tests\/([^/]+)\/result$/)
    if (resultPath) {
      const testId = resultPath[1]
      if (init?.method === 'POST') {
        if (placementResults.some((r) => r.placement_test_id === testId)) {
          return { ok: false, status: 409, json: async () => ({ code: 'CONFLICT', message: 'A result is already recorded for this placement test' }) } as Response
        }
        const body = JSON.parse(String(init.body)) as Record<string, unknown>
        const row = {
          id: `pr-${placementResults.length + 1}`, school_id: 'sch-1',
          placement_test_id: testId,
          recommended_level_id: body.recommended_level_id,
          raw_outcome: body.raw_outcome ?? null,
          recorded_by: 'u1', recorded_at: '2026-08-22T10:00:00Z',
          created_at: '2026-08-22T10:00:00Z', updated_at: null,
        }
        placementResults = [...placementResults, row]
        // Recording completes the test — and does nothing else. The admission
        // request's own status is deliberately left untouched here, because the
        // screen must not be able to show a change the backend does not make.
        placementTests = placementTests.map((t) => (t.id === testId ? { ...t, status: 'COMPLETED' } : t))
        // ACT-25 — a recorded result is what satisfies the requirement, so the
        // gate stops refusing here and nowhere else.
        confirmRefusal = null
        return { ok: true, status: 201, json: async () => row } as Response
      }
      const found = placementResults.find((r) => r.placement_test_id === testId)
      if (!found) {
        return { ok: false, status: 404, json: async () => ({ code: 'NOT_FOUND', message: 'PlacementResult not found' }) } as Response
      }
      return { ok: true, status: 200, json: async () => found } as Response
    }
    const overridePath = u.match(/\/placement-results\/([^/]+)\/level-overrides$/)
    if (overridePath) {
      const resultId = overridePath[1]
      if (init?.method === 'POST') {
        const body = JSON.parse(String(init.body)) as Record<string, unknown>
        const n = placementOverrides.length + 1
        const row = {
          id: `po-${n}`, school_id: 'sch-1', placement_result_id: resultId,
          overridden_to_level_id: body.overridden_to_level_id,
          decided_at: `2026-08-2${3 + n}T11:00:00Z`, reason: body.reason ?? null,
          decided_by: 'u1', created_at: `2026-08-2${3 + n}T11:00:00Z`,
        }
        placementOverrides = [...placementOverrides, row]
        // Appended, and that is all: the recommendation row is NOT rewritten, so
        // a screen that re-reads the result still sees the recommended level.
        return { ok: true, status: 201, json: async () => row } as Response
      }
      return {
        ok: true, status: 200,
        json: async () => placementOverrides.filter((o) => o.placement_result_id === resultId),
      } as Response
    }
    // ACT-17/18/19 — the seven pipeline routes GOV-01 released. All declared
    // before the bare `/admission-requests/{id}` read for the same reason the
    // ACT-21 branch is, and every write refuses out-of-source states with the
    // server's own 409 (§19.4 is exhaustive: an absent edge is a conflict).
    if (u.endsWith(`/admission-requests/${ADMISSION}/status-history`)) {
      return { ok: true, status: 200, json: async () => statusHistoryRows } as Response
    }
    if (u.endsWith(`/admission-requests/${ADMISSION}/contact-attempts`)) {
      return { ok: true, status: 200, json: async () => contactAttemptRows } as Response
    }
    // §19.5 — one unit of work: append the attempt, project its date onto the
    // request, move the status. The reply is the ATTEMPT with 201, not the
    // request, so a screen that treated it as the request would render an
    // undefined status instead of re-reading.
    if (u.endsWith(`/admission-requests/${ADMISSION}/schedule-contact`)) {
      if (!SOURCES['schedule-contact'].includes(admissionStatus)) {
        return conflict('schedule a contact for')
      }
      const body = JSON.parse(String(init?.body ?? '{}')) as Record<string, unknown>
      const row = attemptRow({
        notes: body.notes ?? null,
        next_follow_up_date: body.next_follow_up_date ?? null,
      })
      contactAttemptRows = [...contactAttemptRows, row]
      admissionNextFollowUp = (body.next_follow_up_date as string | null) ?? null
      transition('CONTACT_SCHEDULED')
      return { ok: true, status: 201, json: async () => row } as Response
    }
    // §19.4 has no CONTACTED self-edge, which is why the source list is the two
    // states it is: a second Record straight after the first is a 409, and the
    // authorized cycle goes back through a scheduled or waiting state.
    if (u.endsWith(`/admission-requests/${ADMISSION}/record-contact`)) {
      if (!SOURCES['record-contact'].includes(admissionStatus)) {
        return conflict('record a contact for')
      }
      const body = JSON.parse(String(init?.body ?? '{}')) as Record<string, unknown>
      const row = attemptRow({
        result: body.result ?? null,
        notes: body.notes ?? null,
        next_follow_up_date: body.next_follow_up_date ?? null,
      })
      contactAttemptRows = [...contactAttemptRows, row]
      // The projection follows the LATEST attempt in both directions: a call
      // that set no next date clears the one the scheduling wrote.
      admissionNextFollowUp = (body.next_follow_up_date as string | null) ?? null
      transition('CONTACTED')
      return { ok: true, status: 201, json: async () => row } as Response
    }
    // WAITING — no date is committed, and none is cleared either: queueing is
    // not a contact attempt, so it appends no row to the attempt log.
    if (u.endsWith(`/admission-requests/${ADMISSION}/queue-for-follow-up`)) {
      if (!SOURCES['queue-for-follow-up'].includes(admissionStatus)) {
        return conflict('queue for follow-up')
      }
      transition('WAITING', reasonOf(init))
      return { ok: true, status: 200, json: async () => admissionRow() } as Response
    }
    // DEFERRED is NOT terminal (OD-1 item 4) — the mock leaves the requeue edge
    // open so a test can walk defer → queue-for-follow-up and see it.
    if (u.endsWith(`/admission-requests/${ADMISSION}/defer`)) {
      if (!SOURCES.defer.includes(admissionStatus)) return conflict('defer')
      transition('DEFERRED', reasonOf(init))
      return { ok: true, status: 200, json: async () => admissionRow() } as Response
    }
    // DECLINED is terminal and there is no reopen edge: once here, every write
    // above 409s, which is what the terminal assertions rely on.
    if (u.endsWith(`/admission-requests/${ADMISSION}/decline`)) {
      if (!SOURCES.decline.includes(admissionStatus)) return conflict('decline')
      transition('DECLINED', reasonOf(init))
      return { ok: true, status: 200, json: async () => admissionRow() } as Response
    }
    // ACT-19 — `due_on` equality, and nothing else: there is no overdue mode and
    // no on-or-before mode to mock, because §19.6 never ratified one. The
    // workspace assembles its buckets client-side from the list read instead.
    if (u.includes('/admission-requests/follow-ups')) {
      const dueOn = new URL(u, 'http://x').searchParams.get('due_on')
      const rows = dueOn && admissionNextFollowUp === dueOn ? [admissionRow()] : []
      return { ok: true, status: 200, json: async () => rows } as Response
    }
    if (u === '/admission-requests' && init?.method === 'POST') {
      // ACT-13 — the server stores the Arabic pair as it was sent, so the reply
      // (and the detail screen the form navigates to) shows what was typed.
      // That is what makes the round-trip assertion a round-trip rather than a
      // check that the request body was well formed.
      const body = JSON.parse(String(init.body)) as Record<string, unknown>
      admissionArabic = {
        first_name_ar: (body.first_name_ar as string | null) ?? null,
        last_name_ar: (body.last_name_ar as string | null) ?? null,
      }
      return { ok: true, status: 201, json: async () => admissionRow() } as Response
    }
    if (u === '/admission-requests') {
      return { ok: true, status: 200, json: async () => ([admissionRow(), ...extraAdmissionRows]) } as Response
    }
    if (u.endsWith(`/admission-requests/${ADMISSION}`)) {
      return { ok: true, status: 200, json: async () => admissionRow() } as Response
    }
    if (u.includes(`/admission-requests/${ADMISSION}/cancel`)) {
      // The certified cancel route takes no body, so the log row carries no
      // reason — the mock must not invent a field the client cannot send.
      transition('CANCELLED')
      return { ok: true, status: 200, json: async () => admissionRow() } as Response
    }
    // ACT-22 — the §19.4 confirmation edge, the sole source state of the
    // enrollment request. ACT-25 (§20.7) hangs the placement precondition on
    // this one route: a refusal moves no status and writes nothing.
    if (u.includes(`/admission-requests/${ADMISSION}/confirm`)) {
      if (confirmRefusal) {
        return {
          ok: false, status: confirmRefusal.status,
          json: async () => ({ code: confirmRefusal!.code, message: confirmRefusal!.message }),
        } as Response
      }
      // ACT-01 — confirmation materializes a student exactly when the request
      // has none and has a gender, which is `api/v1/admission._materializes_student`
      // transcribed. Absent gender is a SKIP and not a failure: the request still
      // reaches CONFIRMED with no student behind it, which is the whole reason the
      // screen warns before the click.
      const materializes = admissionStudentId === null && admissionGender !== null
      // …and on that path alone it also demands `students.create`, because asking
      // the Student BC to write is exercising the Student BC's authority
      // (`_require_student_creation`). The 403 body is the wire shape the client's
      // `humanizeAuthorizationError` rewrites, so the screen is tested against the
      // sentence an operator actually reads.
      if (materializes && !permissions.includes('students.create')) {
        return {
          ok: false, status: 403,
          json: async () => ({ code: 'FORBIDDEN', message: 'Permission required: students.create' }),
        } as Response
      }
      transition('CONFIRMED', reasonOf(init))
      if (materializes) admissionStudentId = MATERIALIZED_STUDENT
      return { ok: true, status: 200, json: async () => admissionRow() } as Response
    }
    // ACT-22 — the enrollment request. The mock stands in for the Enrollment BC
    // creating the row: the id comes back on the request, it is never sent in.
    if (u.includes(`/admission-requests/${ADMISSION}/enroll`)) {
      transition('ENROLLED')
      admissionEnrollmentId = ENROLLMENT
      return { ok: true, status: 200, json: async () => admissionRow() } as Response
    }
    if (u.includes(`/admission-requests/${ADMISSION}/notes`)) {
      // ACT-13 — the two halves of the same add-only table. POST appends and
      // GET replays, so a screen that showed the POST response instead of
      // re-reading would be caught by the ordering assertions below.
      if (init?.method === 'POST') {
        const body = JSON.parse(String(init.body)) as Record<string, unknown>
        const n = noteRows.length + 1
        const row = {
          id: `note-${n}`, school_id: 'sch-1', admission_request_id: ADMISSION,
          content: body.content, created_by: 'u1',
          created_at: `2026-08-1${n}T12:00:00Z`,
        }
        noteRows = [...noteRows, row]
        return { ok: true, status: 201, json: async () => row } as Response
      }
      return { ok: true, status: 200, json: async () => noteRows } as Response
    }
    if (u.endsWith(`/students/${STUDENT}`)) {
      return { ok: true, status: 200, json: async () => ({ id: STUDENT, student_code: 'STU-1', first_name: 'Ann', last_name: 'Applicant', gender: 'FEMALE', status: 'ACTIVE' }) } as Response
    }
    // ACT-01 — the guardian record behind a request's reference. Reached only
    // when a test seeds `guardian_id`; the screen resolves it for display (ACT-27)
    // and now shows its relationship to the applicant beside it.
    if (u.endsWith(`/guardians/${GUARDIAN}`)) {
      return {
        ok: true, status: 200,
        json: async () => ({ id: GUARDIAN, full_name: 'Sam Applicant', phone: '+1 555 0100' }),
      } as Response
    }
    // ACT-13: the enrollments screen the forward link lands on resolves student
    // names for its rows, so the list read has to answer with a list.
    if (u.includes('/students?')) {
      return { ok: true, status: 200, json: async () => ([{ id: STUDENT, student_code: 'STU-1', first_name: 'Ann', last_name: 'Applicant', status: 'ACTIVE' }]) } as Response
    }
    if (u.includes(`/enrollments?student_id=${STUDENT}`)) {
      return { ok: true, status: 200, json: async () => ([{ id: ENROLLMENT, student_id: STUDENT, status: 'ACTIVE' }]) } as Response
    }
    // ACT-13 — the single-enrollment read behind the forward link's label. The
    // number is what a human can read; the uuid is what P-06 forbids showing.
    if (u.endsWith(`/enrollments/${ENROLLMENT}`)) {
      return { ok: true, status: 200, json: async () => ({ id: ENROLLMENT, student_id: STUDENT, enrollment_number: 'ENR-2026-0007', status: 'ACTIVE' }) } as Response
    }
    if (u.includes('/attendance')) {
      return { ok: true, status: 200, json: async () => ([]) } as Response
    }
    if (u.endsWith('/subjects')) {
      return { ok: true, status: 200, json: async () => ([{ id: SUBJECT, code: 'Eng', name: 'English' }]) } as Response
    }
    if (u.endsWith('/curricula')) {
      return { ok: true, status: 200, json: async () => ([{ id: CURRICULUM, code: 'CUR', name: 'Default', program_id: PROGRAM }]) } as Response
    }
    if (u.endsWith('/programs')) {
      return { ok: true, status: 200, json: async () => ([
        { id: PROGRAM, code: 'PRG-B1', name: 'B1', subject_id: SUBJECT },
        { id: 'prg-fr', code: 'PRG-FR', name: 'English', subject_id: 'subj-2' },
        // No Subject is recorded for this one. R-2 requires it to stay out of
        // the Program selector once a Subject is chosen.
        { id: 'prg-none', code: 'PRG-NONE', name: 'Unassigned', subject_id: null },
      ]) } as Response
    }
    if (u.endsWith('/levels')) {
      return { ok: true, status: 200, json: async () => ([
        { id: LEVEL, code: 'L1', name: 'Level 1', curriculum_id: CURRICULUM },
        { id: LEVEL2, code: 'L2', name: 'Level 2', curriculum_id: CURRICULUM },
      ]) } as Response
    }
    return { ok: true, status: 200, json: async () => ({}) } as Response
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return calls
}

function Harness({ children }: { children: React.ReactNode }) {
  const { login } = useAuth()
  return (
    <div>
      <button data-testid="do-login" onClick={() => void login('a@b.c', 'pw')}>login</button>
      {children}
    </div>
  )
}

function renderAt(path: string, _element: React.ReactNode, permissions: string[]) {
  const calls = seedBackend(permissions)
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/admissions" element={<AdmissionsList />} />
            <Route path="/admissions/new" element={<AdmissionForm />} />
            <Route path="/admissions/:admissionId" element={<AdmissionDetail />} />
            <Route path="/students/:studentId" element={<StudentDetail />} />
            {/* ACT-13 — the target of the forward link. Mounted so the link can
                be followed in a test: a link is only proved live by arriving. */}
            <Route path="/enrollments" element={<EnrollmentsList />} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  return calls
}

// R-2.1 — `curriculum.view` joins the fully-permitted principal because a Level
// cannot be named without it: the Program of a Level is reached only through its
// Curriculum. It is the code `seed_identity_roles.py` grants and the code
// `/api/v1/curricula` enforces. Adding it adds one GET /curricula and no write.
const FULL = ['admission.view', 'admission.create', 'admission.cancel', 'admission.enroll', 'admission.decide', 'students.view', 'enrollments.view', 'subjects.view', 'programs.view', 'curriculum.view', 'levels.view']

describe('AdmissionsList', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders the admission list with status + Cancel action', async () => {
    seedBackend(FULL)
    render(
      <MemoryRouter initialEntries={['/admissions']}>
        <AuthProvider><Harness><AdmissionsList /></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    expect(screen.getByText('New request')).toBeTruthy()
    expect(screen.getByRole('link', { name: 'View' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Cancel' })).toBeTruthy()
  })

  it('hides Cancel without admission.cancel', async () => {
    seedBackend(['admission.view'])
    render(
      <MemoryRouter initialEntries={['/admissions']}>
        <AuthProvider><Harness><AdmissionsList /></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    expect(screen.queryByRole('button', { name: 'Cancel' })).toBeNull()
  })
})

describe('AdmissionForm (create)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('offers only Programs belonging to the selected Subject, by subject_id', async () => {
    renderAt('/admissions/new?studentId=stu-1', <AdmissionForm />, FULL)
    await waitFor(() => expect((screen.getByLabelText('First name') as HTMLInputElement).value).toBe('Ann'))
    fireEvent.change(screen.getByLabelText('Subject'), { target: { value: SUBJECT } })
    const program = screen.getByLabelText('Program') as HTMLSelectElement
    await waitFor(() => expect(Array.from(program.options).some((o) => o.value === PROGRAM)).toBe(true))
    expect(Array.from(program.options).some((o) => o.value === 'prg-fr')).toBe(false)
    expect(Array.from(program.options).some((o) => o.textContent?.includes('English'))).toBe(false)
    // R-2 — a Program with no recorded Subject is not "compatible with every
    // Subject": this screen requires a Subject to submit, so offering it would
    // offer an invalid Subject→Program pair.
    expect(Array.from(program.options).some((o) => o.value === 'prg-none')).toBe(false)
    expect(Array.from(program.options).some((o) => o.textContent?.includes('Unassigned'))).toBe(false)
  })

  it('submits the certified AdmissionRequestCreate payload (subject + student pre-filled, no tenant_id) and navigates to the admission', async () => {
    const calls = renderAt('/admissions/new?studentId=stu-1', <AdmissionForm />, FULL)
    await waitFor(() => expect((screen.getByLabelText('First name') as HTMLInputElement).value).toBe('Ann'))
    fireEvent.change(screen.getByLabelText('Subject'), { target: { value: SUBJECT } })
    fireEvent.change(screen.getByLabelText('Program'), { target: { value: PROGRAM } })
    fireEvent.change(screen.getByLabelText('Curriculum'), { target: { value: CURRICULUM } })
    fireEvent.change(screen.getByLabelText('Level'), { target: { value: LEVEL } })
    fireEvent.click(screen.getByRole('button', { name: 'Create admission' }))
    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    const post = calls.filter((c) => c.url === '/admission-requests' && c.init?.method === 'POST')
    expect(post.length).toBe(1)
    const body = JSON.parse(String(post[0].init!.body))
    expect(body).toMatchObject({
      first_name: 'Ann', last_name: 'Applicant', subject_id: SUBJECT, program_id: PROGRAM, level_id: LEVEL, student_id: STUDENT,
    })
    expect(body).not.toHaveProperty('tenant_id')
  })

  it('validates required fields without calling the API', async () => {
    const calls = renderAt('/admissions/new', <AdmissionForm />, FULL)
    await waitFor(() => expect(screen.getByLabelText('First name')).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Create admission' }))
    await waitFor(() => expect(screen.getByText(/First name and last name are required/)).toBeTruthy())
    expect(calls.filter((c) => c.url === '/admission-requests' && c.init?.method === 'POST').length).toBe(0)
  })

  it('gates create without admission.create', async () => {
    renderAt('/admissions/new', <AdmissionForm />, ['admission.view'])
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
  })
})

describe('AdmissionDetail lifecycle', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders detail and cancels via the certified no-body endpoint', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    fireEvent.click(screen.getByRole('button', { name: 'Cancel admission' }))
    await waitFor(() => expect(calls.some((c) => c.url.includes(`/admission-requests/${ADMISSION}/cancel`))).toBe(true))
  })

  // ACT-29 — the direction is unchanged (Admission asks, the Enrollment BC
  // creates); what changed is where the operator asks from. The detail screen
  // now *offers* the act and performs none of it: the enrollment card is the one
  // place the request is posted, so this test asserts the offer and the silence.
  it('offers Create Enrollment only after confirmation, and enrols nothing itself', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByText('New request')).toBeTruthy())

    // The precondition is gone: nothing to pick, and the screen does not even
    // go looking for the student's enrollments to offer them.
    expect(screen.queryByLabelText('Enrollment')).toBeNull()
    expect(screen.queryByRole('option', { name: 'Enrollment · ACTIVE' })).toBeNull()
    expect(calls.some((c) => c.url.includes(`/enrollments?student_id=${STUDENT}`))).toBe(false)

    // §19.4: CONFIRMED is the only source state, so the CTA is not offered yet.
    expect(screen.queryByRole('link', { name: 'Create Enrollment' })).toBeNull()
    expect(screen.getByText(/Enrolling becomes available once the request is confirmed/)).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'Confirm' }))
    await waitFor(() => expect(screen.getByText('Confirmed')).toBeTruthy())

    const cta = screen.getByRole('link', { name: 'Create Enrollment' })
    expect(cta.getAttribute('href')).toBe(`/admissions/${ADMISSION}/enroll`)
    // Offering is not doing: no enrollment request leaves this screen, and the
    // status is still CONFIRMED.
    expect(calls.some((c) => c.url.includes(`/admission-requests/${ADMISSION}/enroll`))).toBe(false)
    expect(screen.queryByText('Enrolled')).toBeNull()
  })

  // ACT-05/ACT-13 traceability, on a request that has already been enrolled. The
  // status is seeded rather than walked, because the walk now ends on the
  // enrollment card and this is an assertion about the admission's own record.
  it('shows the forward link by enrollment number once the request is ENROLLED', async () => {
    seedBackend(FULL)
    admissionStatus = 'ENROLLED'
    admissionEnrollmentId = ENROLLMENT
    render(
      <MemoryRouter initialEntries={[`/admissions/${ADMISSION}`]}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/admissions/:admissionId" element={<AdmissionDetail />} />
              <Route path="/enrollments" element={<EnrollmentsList />} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('Enrolled')).toBeTruthy())

    // The link carries the enrollment id and is labelled with the enrollment
    // number, never the uuid (P-06). ENROLLED is terminal: §19.4 has no reopen
    // edge, so the card offers nothing further.
    const link = await waitFor(() => screen.getByRole('link', { name: 'View enrollment ENR-2026-0007' }))
    expect(link.getAttribute('href')).toBe(`/enrollments?enrollment_id=${ENROLLMENT}`)
    expect(screen.queryByText(ENROLLMENT)).toBeNull()
    expect(screen.queryByText('Lifecycle')).toBeNull()
    expect(screen.queryByRole('button', { name: 'Cancel admission' })).toBeNull()
    expect(screen.queryByRole('link', { name: 'Create Enrollment' })).toBeNull()
  })

  it('shows the confirmation edge only from its §19.4 source states', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByRole('button', { name: 'Confirm' })).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Confirm' }))
    await waitFor(() => expect(screen.getByText('Confirmed')).toBeTruthy())
    // CONFIRMED → {ENROLLED, CANCELLED}: no second confirmation, and no
    // invented defer/decline controls (they belong to the deferred pipeline UI).
    expect(screen.queryByRole('button', { name: 'Confirm' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Decline' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Defer' })).toBeNull()
    expect(calls.filter((c) => c.url.includes(`/admission-requests/${ADMISSION}/confirm`)).length).toBe(1)
  })

  it('withholds Confirm from principals without admission.decide', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, ['admission.view', 'admission.enroll'])
    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    expect(screen.queryByRole('button', { name: 'Confirm' })).toBeNull()
  })

  it('hides lifecycle actions without the permissions', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, ['admission.view'])
    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    expect(screen.queryByRole('button', { name: 'Cancel admission' })).toBeNull()
    expect(screen.queryByRole('link', { name: 'Create Enrollment' })).toBeNull()
  })
})

// ---------------------------------------------------------------------------
// ACT-01 — the detail screen's half of OWNER DECISION 3: *"The UI/API must
// clearly identify which required information is missing."*
//
// What is proved here is a NAMING, not a form. The screen says which intake
// answers a request still owes, in the operator's words and with the reason
// attached; it says it BEFORE the Confirm click that will not produce a student;
// and it points at the one place the answers are supplied — the enrollment card,
// which posts to this admission — instead of growing a second registration form
// of its own. It writes nothing else: every test asserts that the only request
// leaving the screen is the transition the operator asked for.
//
// The list of what is missing is read from the row, never recomputed here. A
// screen that worked it out locally would be free to work it out in the
// direction that invents a value, which is the fabrication Decision 1 forbids.
// ---------------------------------------------------------------------------
describe('AdmissionDetail student intake (ACT-01)', () => {
  beforeEach(() => vi.restoreAllMocks())

  /** Renders the detail screen AFTER the row has been shaped. `renderAt` cannot
   *  do that — it seeds and renders in one step — and every test here is about a
   *  row that differs from the default. */
  function renderDetail(permissions: string[], shape: () => void) {
    const calls = seedBackend(permissions)
    shape()
    const view = render(
      <MemoryRouter initialEntries={[`/admissions/${ADMISSION}`]}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/admissions/:admissionId" element={<AdmissionDetail />} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    return { calls, container: view.container }
  }

  /** A request CONFIRMED before ACT-01 asked for a gender and a relationship: no
   *  student, no gender, a guardian referenced with no relationship. This is the
   *  row Decision 3 says stays exactly as it is. */
  function legacyRow() {
    admissionStatus = 'CONFIRMED'
    admissionStudentId = null
    admissionGender = null
    admissionGuardianId = GUARDIAN
    admissionGuardianRelationship = null
  }

  /** The writes that left the screen, minus the login that got the operator
   *  there. "Nothing was backfilled" is only an assertion if the mock can show
   *  it: a silent PATCH would be exactly the mutation Decision 3 forbids. */
  const writes = (calls: FetchCall[]) =>
    calls.filter(
      (c) => (c.init?.method ?? 'GET').toUpperCase() !== 'GET' && !c.url.endsWith('/auth/login'),
    )

  /** The value a DetailItem shows, read from its own label — so a test cannot
   *  pass by matching the label as though it were the value. */
  function detailValue(label: string): string {
    const el = screen.getByText(label, { selector: '.detail-label' })
    return (el.parentElement?.querySelector('.detail-value')?.textContent ?? '').trim()
  }

  it('names what a confirmed pre-ACT-01 request still owes, and says nothing was filled in', async () => {
    const { calls } = renderDetail(FULL, legacyRow)
    await waitFor(() => expect(screen.getByTestId('missing-intake-notice')).toBeTruthy())

    const notice = screen.getByTestId('missing-intake-notice')
    expect(notice.textContent).toContain('Student intake incomplete')
    expect(notice.textContent).toContain(
      'This admission was confirmed before the applicant’s gender and the guardian’s relationship to the applicant was required, so it is still needed.',
    )
    expect(notice.textContent).toContain(
      'It has not been filled in on your behalf and nothing on this record has been changed: it is confirmed exactly as it was.',
    )
    // The API's tokens are not the operator's words, and printing either would be
    // a screen repeating a vocabulary it was told to translate.
    expect(notice.textContent).not.toContain('guardian_relationship')

    // Still CONFIRMED, still with no student: reading the request changed nothing
    // on it. That is the assertion the whole decision rests on.
    expect(screen.getByText('Confirmed')).toBeTruthy()
    expect(detailValue('Student')).toBe('Not on this request yet')
    expect(writes(calls)).toEqual([])
  })

  it('shows the two intake answers as words, and never as the tokens the API sends', async () => {
    const { container } = renderDetail(FULL, () => {
      admissionStatus = 'NEW'
      admissionStudentId = null
      admissionGender = 'FEMALE'
      admissionGuardianId = GUARDIAN
      admissionGuardianRelationship = 'MOTHER'
    })
    await waitFor(() => expect(detailValue('Gender')).toBe('Female'))
    expect(detailValue('Guardian relationship')).toBe('Mother')
    // The reference still resolves to a name (ACT-27) beside the relationship that
    // now travels with it: two independent facts, neither derived from the other.
    expect(detailValue('Guardian record')).toContain('Sam Applicant')

    // Intake complete, so nothing is owed and no notice is on the page. A card
    // that appeared for a complete request would train the desk to ignore it.
    expect(screen.queryByTestId('missing-intake-notice')).toBeNull()
    expect(screen.queryByTestId('confirm-creates-no-student')).toBeNull()

    const text = container.textContent ?? ''
    for (const token of ['MALE', 'FEMALE', 'MOTHER', 'FATHER', 'guardian_relationship']) {
      expect(text).not.toContain(token)
    }
  })

  it('warns before Confirm that no student will be created, and then creates none', async () => {
    const { calls } = renderDetail(FULL, () => {
      admissionStatus = 'NEW'
      admissionStudentId = null
      admissionGender = null
    })
    await waitFor(() => expect(screen.getByTestId('confirm-creates-no-student')).toBeTruthy())
    const note = screen.getByTestId('confirm-creates-no-student')
    expect(note.textContent).toContain(
      'Confirming records the decision but will not create a student yet',
    )
    expect(note.textContent).toContain(
      'the applicant’s gender has not been captured, and nothing is assumed in its place',
    )

    // The button is NOT disabled. Confirming a request that owes its gender is a
    // legal and useful act — Decision 3 has it reach CONFIRMED and be completed
    // later — so withholding it would be the UI making a decision the backend
    // deliberately did not make.
    const confirm = screen.getByRole('button', { name: 'Confirm' }) as HTMLButtonElement
    expect(confirm.disabled).toBe(false)
    // Warning is not writing.
    expect(writes(calls)).toEqual([])

    fireEvent.click(confirm)
    await waitFor(() => expect(screen.getByText('Confirmed')).toBeTruthy())

    // The confirmation happened and produced no student. The row still has none,
    // the notice has taken over from the warning and now says where to go, and the
    // only write that left the screen is the transition itself — no POST to
    // /students, because this screen never registers anyone.
    expect(detailValue('Student')).toBe('Not on this request yet')
    expect(screen.getByTestId('missing-intake-notice').textContent).toContain('was confirmed before')
    expect(writes(calls).map((c) => c.url.endsWith(`/admission-requests/${ADMISSION}/confirm`))).toEqual([true])
    expect(calls.filter((c) => c.url.endsWith('/students') && (c.init?.method ?? 'GET') === 'POST')).toEqual([])
    // The warning is not repeated after the act: it becomes the notice.
    expect(screen.queryByTestId('confirm-creates-no-student')).toBeNull()
  })

  it('disclaims nothing when confirming will create the student — and then it does', async () => {
    const { calls } = renderDetail([...FULL, 'students.create'], () => {
      admissionStatus = 'NEW'
      admissionStudentId = null
      admissionGender = 'MALE'
    })
    await waitFor(() => expect(screen.getByRole('button', { name: 'Confirm' })).toBeTruthy())
    // The intake is complete, so the screen neither warns nor notices. A permanent
    // disclaimer would be as untrue as silence: this confirmation does produce a
    // student.
    expect(screen.queryByTestId('confirm-creates-no-student')).toBeNull()
    expect(screen.queryByTestId('missing-intake-notice')).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Confirm' }))
    const link = await waitFor(() => screen.getByRole('link', { name: 'View student' }))
    // A NEW student, not the pre-existing one the rest of this file points at —
    // which is what makes the confirmation's materialization observable at all.
    expect(link.getAttribute('href')).toBe(`/students/${MATERIALIZED_STUDENT}`)
    expect(detailValue('Gender')).toBe('Male')
    // One transition and no second write: the student is created by the confirm
    // itself, server-side, in the same unit of work — not by this screen posting
    // to /students behind it.
    expect(writes(calls).map((c) => c.url.endsWith(`/admission-requests/${ADMISSION}/confirm`))).toEqual([true])
  })

  it('refuses a materializing confirmation without students.create, in operator language, and moves nothing', async () => {
    const { calls } = renderDetail(FULL, () => {
      admissionStatus = 'NEW'
      admissionStudentId = null
      admissionGender = 'FEMALE'
    })
    await waitFor(() => expect(screen.getByRole('button', { name: 'Confirm' })).toBeTruthy())
    // FULL holds admission.decide but not students.create, and this confirmation
    // would ask the Student BC to write — so the endpoint demands the second code
    // (`_require_student_creation`), on this path only.
    fireEvent.click(screen.getByRole('button', { name: 'Confirm' }))
    await waitFor(() =>
      expect(screen.getByText(/You don't have permission to add students/)).toBeTruthy(),
    )
    // The wire's own identifier is never what an operator reads…
    expect(screen.queryByText(/Permission required: students\.create/)).toBeNull()
    // …and the request did not move: still NEW, still without a student.
    expect(screen.getByText('New request')).toBeTruthy()
    expect(detailValue('Student')).toBe('Not on this request yet')
    expect(calls.filter((c) => c.url.endsWith('/students') && (c.init?.method ?? 'GET') === 'POST')).toEqual([])
  })

  it('sends the operator to the one place the intake is supplied, and offers no second form', async () => {
    const { container } = renderDetail(FULL, legacyRow)
    await waitFor(() => expect(screen.getByRole('link', { name: 'Create Enrollment' })).toBeTruthy())

    // The CTA beside the enrollment link says what that card will ask for, so the
    // operator is not surprised by a question on the next page.
    expect(container.textContent).toContain(
      'Opens the enrollment card, which asks for the applicant’s gender and the guardian’s relationship to the applicant and creates the student from this admission before enrolling it.',
    )
    const supply = screen.getByRole('link', { name: 'Supply it and create the student' })
    expect(supply.getAttribute('href')).toBe(`/admissions/${ADMISSION}/enroll`)
    expect(screen.getByTestId('missing-intake-notice').textContent).toContain(
      'never a second registration form, and never a search through every student on file',
    )
    // A link, not a form: the supply surface is the enrollment card's, and a
    // second one here would be the duplicate registration Decision 3 rules out.
    expect(screen.queryByLabelText(/^Gender/)).toBeNull()
    expect(screen.queryByLabelText(/Relationship to applicant/)).toBeNull()
  })

  it('says where the gender lives when the request points at a student that already exists', async () => {
    const { container } = renderDetail(FULL, () => {
      admissionStatus = 'CONFIRMED'
    })
    await waitFor(() => expect(screen.getByRole('link', { name: 'Create Enrollment' })).toBeTruthy())
    // Such a request owes no gender — the student row has one — so the card says
    // where the fact lives instead of implying the request lost it, and the notice
    // stays off the page. The CTA drops back to its plain sentence with it.
    expect(detailValue('Gender')).toBe('Not captured on this request — the student record holds it')
    expect(detailValue('Guardian relationship')).toBe('No guardian is linked')
    expect(screen.queryByTestId('missing-intake-notice')).toBeNull()
    expect(screen.queryByTestId('confirm-creates-no-student')).toBeNull()
    expect(container.textContent).toContain(
      'Opens the enrollment card: the student, guardian, academic path, placement and the compatible groups are already there, so nothing is typed twice.',
    )
  })

  it('tells a principal without admission.enroll where the intake is supplied, and gives no link', async () => {
    renderDetail(['admission.view', 'students.view'], legacyRow)
    await waitFor(() => expect(screen.getByTestId('missing-intake-notice')).toBeTruthy())
    const notice = screen.getByTestId('missing-intake-notice')
    // What is missing is still named to a read-only principal — hiding it behind
    // the permission would leave the record looking complete when it is not.
    expect(notice.textContent).toContain('the applicant’s gender')
    expect(notice.textContent).toContain('the guardian’s relationship to the applicant')
    expect(notice.textContent).toContain(
      "You don't have permission to enroll a student from an admission.",
    )
    expect(screen.queryByRole('link', { name: 'Supply it and create the student' })).toBeNull()
    expect(screen.queryByRole('link', { name: 'Create Enrollment' })).toBeNull()
    // And the identifier is not leaked in the sentence that replaces it.
    expect(notice.textContent).not.toContain('admission.enroll')
  })
})

describe('Student → Admission integration', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('shows the New Admission link on StudentDetail for admission.create holders', async () => {
    seedBackend(['students.view', 'enrollments.view', 'admission.create'])
    render(
      <MemoryRouter initialEntries={[`/students/${STUDENT}`]}>
        <AuthProvider><Harness><Routes><Route path="/students/:studentId" element={<StudentDetail />} /></Routes></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    expect(screen.getByRole('link', { name: '+ New Admission' })).toBeTruthy()
  })
})

describe('AdmissionDetail labels (ACT-02 / P-06 — no raw UUID as a primary label)', () => {
  beforeEach(() => { vi.restoreAllMocks() })

  it('resolves program/level names for permitted principals', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByText('PRG-B1 · B1')).toBeTruthy())
    // R-2.1 — the Level carries the Program it belongs to. "L1 · Level 1" named
    // six different Levels in the live catalogue; the Program segment is what
    // makes this one answerable. `Default` is elided because `B1` has a single
    // Curriculum, so naming it would add no information.
    expect(screen.getByText('B1 · Level 1 (L1)')).toBeTruthy()
    expect(screen.queryByText(PROGRAM)).toBeNull()
    expect(screen.queryByText(LEVEL)).toBeNull()
  })

  it('falls back to honest placeholders without programs.view / levels.view', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, ['admission.view'])
    // REPAIR-03: the placeholder still says why the name is missing, in words —
    // the permission code that produced it is not printed.
    await waitFor(() => expect(screen.getByText('— name hidden without permission to view programs')).toBeTruthy())
    expect(screen.getByText('— name hidden without permission to view levels')).toBeTruthy()
    expect(document.body.textContent).not.toMatch(/programs\.view|levels\.view/)
    expect(screen.queryByText(PROGRAM)).toBeNull()
    expect(screen.queryByText(LEVEL)).toBeNull()
  })
})

// ACT-21 (ADR-033 §19.5) — the management-decision record on the request.
// The load-bearing property is negative: recording a decision executes
// nothing, so the screen must not imply that it did.
describe('AdmissionDetail management decision (ACT-21)', () => {
  beforeEach(() => { vi.restoreAllMocks() })

  const decisionsFor = (calls: FetchCall[], method?: string) =>
    calls.filter((c) =>
      c.url.includes(`/admission-requests/${ADMISSION}/management-decisions`)
      && (method ? c.init?.method === method : true))

  it('records a decision with the two-field body and no client-asserted demand context', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByLabelText('Decision')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Decision'), { target: { value: 'split' } })
    fireEvent.change(screen.getByLabelText('Rationale (optional, max 500)'), { target: { value: 'two rooms' } })
    fireEvent.click(screen.getByRole('button', { name: 'Record decision' }))

    await waitFor(() => expect(decisionsFor(calls, 'POST').length).toBe(1))
    const body = JSON.parse(String(decisionsFor(calls, 'POST')[0].init!.body))
    expect(body).toEqual({ decision: 'split', rationale: 'two rooms' })
    // extra="forbid" server-side; the client must not send any of these.
    for (const forbidden of ['program_id', 'level_id', 'pending_demand_count', 'recommendation_id', 'decided_at', 'decided_by', 'tenant_id', 'group_id', 'status', 'version']) {
      expect(body).not.toHaveProperty(forbidden)
    }
  })

  it('omits an empty rationale rather than sending an empty string', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByRole('button', { name: 'Record decision' })).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Record decision' }))
    await waitFor(() => expect(decisionsFor(calls, 'POST').length).toBe(1))
    expect(JSON.parse(String(decisionsFor(calls, 'POST')[0].init!.body))).toEqual({
      decision: 'open_group', rationale: null,
    })
  })

  it('offers exactly the six ratified values and no recommendation label', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByLabelText('Decision')).toBeTruthy())
    const values = Array.from((screen.getByLabelText('Decision') as HTMLSelectElement).options).map((o) => o.value)
    expect(values).toEqual(['open_group', 'delay', 'reject', 'merge', 'open_multiple', 'split'])
    // ACT-20's recommendation labels are a different vocabulary and must not leak.
    for (const label of ['urgent', 'insufficient', 'growth_trend', 'recommended', 'approve']) {
      expect(values).not.toContain(label)
    }
  })

  it('says plainly that nothing was executed and shows no status change', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByRole('button', { name: 'Record decision' })).toBeTruthy())
    expect(screen.getByText(/no group is opened, no enrollment/)).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Record decision' }))
    await waitFor(() => expect(screen.getByText('Decision recorded — nothing was executed')).toBeTruthy())
    // The request itself is unchanged: still NEW (rendered as its label).
    expect(screen.getByText('New request')).toBeTruthy()
  })

  it('appends to the history instead of replacing the previous decision', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByText('No management decision has been recorded for this request.')).toBeTruthy())

    fireEvent.change(screen.getByLabelText('Decision'), { target: { value: 'delay' } })
    fireEvent.click(screen.getByRole('button', { name: 'Record decision' }))
    await waitFor(() => expect(screen.getAllByRole('row').length).toBe(2))

    fireEvent.change(screen.getByLabelText('Decision'), { target: { value: 'open_group' } })
    fireEvent.click(screen.getByRole('button', { name: 'Record decision' }))
    // Both rows are present — a superseded decision is not hidden.
    await waitFor(() => expect(screen.getAllByRole('row').length).toBe(3))
    const table = screen.getByRole('table')
    expect(within(table).getByText('Delay')).toBeTruthy()
    expect(within(table).getByText('Open a group')).toBeTruthy()
    expect(within(table).getAllByText('7').length).toBe(2)
  })

  it('hides the control without admission.decide but still shows the history to a viewer', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, ['admission.view'])
    await waitFor(() => expect(screen.getByText('Decision history')).toBeTruthy())
    expect(screen.queryByRole('button', { name: 'Record decision' })).toBeNull()
    expect(screen.queryByLabelText('Decision')).toBeNull()
    expect(decisionsFor(calls, 'POST').length).toBe(0)
    expect(decisionsFor(calls).length).toBeGreaterThan(0)
  })

  it('shows neither the control nor the history without admission.view', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, ['admission.cancel'])
    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    expect(screen.queryByText('Decision history')).toBeNull()
    expect(screen.queryByRole('button', { name: 'Record decision' })).toBeNull()
    expect(decisionsFor(calls).length).toBe(0)
  })

  it('offers no way to edit or delete a recorded decision', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByRole('button', { name: 'Record decision' })).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Record decision' }))
    await waitFor(() => expect(within(screen.getByRole('table')).getByText('Open a group')).toBeTruthy())
    for (const name of [/^Edit/, /^Delete/, /^Remove/, /^Undo/, /^Approve/]) {
      expect(screen.queryByRole('button', { name })).toBeNull()
    }
  })

  it('surfaces a refusal instead of claiming the decision was recorded', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByRole('button', { name: 'Record decision' })).toBeTruthy())
    const stub = vi.spyOn(api, 'recordAdmissionManagementDecision').mockResolvedValue({
      ok: false, status: 403, error: { message: 'Forbidden' },
    } as Awaited<ReturnType<typeof api.recordAdmissionManagementDecision>>)
    fireEvent.click(screen.getByRole('button', { name: 'Record decision' }))
    await waitFor(() => expect(screen.getByText('Forbidden')).toBeTruthy())
    expect(screen.queryByText('Decision recorded — nothing was executed')).toBeNull()
    stub.mockRestore()
  })
})

// ACT-24 (ADR-033 §20.6, Amendment A2) — placement on the admission request.
// The load-bearing assertions here are all absences: no score/band/grade input
// anywhere on the recording surface, no control that applies a recommended level,
// and an override that leaves the recommendation it stands beside intact.
describe('AdmissionDetail placement (ACT-24)', () => {
  beforeEach(() => { vi.restoreAllMocks() })

  const placementCalls = (calls: FetchCall[], fragment: string, method?: string) =>
    calls.filter((c) => c.url.includes(fragment) && (method ? c.init?.method === method : true))

  const panel = () => screen.getByRole('region', { name: 'Placement' })

  // The value beside a label in the result card — used instead of a bare
  // getByText because the same level name is also an <option> in the override
  // picker, and the point of several tests is *which* of the two changed.
  const detailValue = (label: string) =>
    within(panel()).getByText(label).nextElementSibling?.textContent?.trim()

  const trail = () => within(panel()).getAllByRole('table')[1]

  async function schedule() {
    await waitFor(() => expect(screen.getByRole('button', { name: 'Schedule placement test' })).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Schedule placement test' }))
    await waitFor(() => expect(screen.getByText(/Placement test scheduled/)).toBeTruthy())
  }

  async function record(levelId = LEVEL) {
    fireEvent.change(screen.getByLabelText('Recommended level (required)'), { target: { value: levelId } })
    fireEvent.click(screen.getByRole('button', { name: 'Record result' }))
    await waitFor(() => expect(within(panel()).getByText('Result')).toBeTruthy())
  }

  // A pre-recorded test + result, for the read-only principals who cannot
  // create one through the UI.
  function seedPlacementRows() {
    placementTests = [{
      id: 'pt-1', school_id: 'sch-1', admission_request_id: ADMISSION, program_id: PROGRAM,
      requires_flag_at_scheduling: true, status: 'COMPLETED', scheduled_date: '2026-09-01',
      created_by: 'u1', created_at: '2026-08-21T09:00:00Z', updated_at: null,
    }]
    placementResults = [{
      id: 'pr-1', school_id: 'sch-1', placement_test_id: 'pt-1',
      recommended_level_id: LEVEL, raw_outcome: '92/100 — band A2',
      recorded_by: 'u1', recorded_at: '2026-08-22T10:00:00Z',
      created_at: '2026-08-22T10:00:00Z', updated_at: null,
    }]
    placementOverrides = []
  }

  it('schedules a test with an empty body and moves nothing on the request', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByText('No placement test has been scheduled for this request.')).toBeTruthy())
    await schedule()

    const posts = placementCalls(calls, '/placement-tests', 'POST')
    expect(posts.length).toBe(1)
    // §20.6: no date was entered, so none is sent — "today" would assert a
    // scheduling fact nobody stated. program_id, requires_flag_at_scheduling and
    // status are the server's to resolve (§20.5 rules 1 and 2).
    const body = JSON.parse(String(posts[0].init!.body))
    expect(body).toEqual({})
    for (const forbidden of ['program_id', 'requires_flag_at_scheduling', 'status', 'level_id', 'score', 'retake', 'version', 'tenant_id']) {
      expect(body).not.toHaveProperty(forbidden)
    }
    // The request itself is untouched — still NEW, rendered as its label.
    expect(screen.getByText('New request')).toBeTruthy()
    // The flag is shown as it stood at scheduling time, not as a live reading.
    expect(within(panel()).getByText('Yes')).toBeTruthy()
  })

  it('sends scheduled_date only when one was entered', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByLabelText('Scheduled date (optional)')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Scheduled date (optional)'), { target: { value: '2026-09-01' } })
    await schedule()
    expect(JSON.parse(String(placementCalls(calls, '/placement-tests', 'POST')[0].init!.body)))
      .toEqual({ scheduled_date: '2026-09-01' })
  })

  it('offers no score, band or grade input on the recording surface', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await schedule()
    const p = panel()
    const labels = Array.from(p.querySelectorAll('label')).map((l) => l.textContent?.trim() ?? '')

    // The whole set, enumerated: a date, a picker and free text. Nothing that
    // asks for a number, and nothing a mapping function could be fed.
    expect(labels).toEqual([
      'Scheduled date (optional)',
      'Recommended level (required)',
      'Outcome notes (optional, max 2000) — free text, not a score or a grade',
    ])
    // The only label that says "score" or "grade" is the one saying it is
    // neither — §20.6's wording carried onto the screen, not a field.
    expect(labels.filter((l) => /score|\bband\b|grade|\bmark|percent|threshold|point/i.test(l)))
      .toEqual(['Outcome notes (optional, max 2000) — free text, not a score or a grade'])
    // A number box would be the client half of a mapping, so there is none.
    expect(within(p).queryAllByRole('spinbutton').length).toBe(0)
    expect(p.querySelectorAll('input[type="number"]').length).toBe(0)
  })

  it('records a result with the two-field body and nothing derived or executable', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await schedule()
    fireEvent.change(screen.getByLabelText(/Outcome notes/), { target: { value: 'read aloud fluently' } })
    await record(LEVEL)

    const posts = placementCalls(calls, '/result', 'POST')
    expect(posts.length).toBe(1)
    const body = JSON.parse(String(posts[0].init!.body))
    expect(body).toEqual({ recommended_level_id: LEVEL, raw_outcome: 'read aloud fluently' })
    // extra="forbid" server-side; §20.6/§20.8/field 14 say why each of these
    // must not be on the wire in the first place.
    for (const forbidden of [
      'score', 'band', 'grade', 'mark', 'points', 'percentage', 'threshold',
      'derived_level_id', 'computed_level_id', 'default_level_id',
      'enroll', 'apply_level', 'group_id', 'enrollment_id',
      'fee', 'price', 'amount', 'retake',
      'status', 'version', 'recorded_at', 'recorded_by', 'tenant_id',
    ]) {
      expect(body).not.toHaveProperty(forbidden)
    }
  })

  it('omits an empty outcome rather than sending an empty string', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await schedule()
    await record(LEVEL)
    expect(JSON.parse(String(placementCalls(calls, '/result', 'POST')[0].init!.body)))
      .toEqual({ recommended_level_id: LEVEL, raw_outcome: null })
  })

  it('will not record without a chosen level, and calls nothing while none is chosen', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await schedule()
    // §20.6 forbids a default level, so the empty picker has no fallback to
    // submit — the button simply cannot be used yet.
    const button = screen.getByRole('button', { name: 'Record result' }) as HTMLButtonElement
    expect(button.disabled).toBe(true)
    expect((screen.getByLabelText('Recommended level (required)') as HTMLSelectElement).value).toBe('')
    fireEvent.click(button)
    expect(placementCalls(calls, '/result', 'POST').length).toBe(0)
  })

  it('shows the recorded result and completes the test without touching the request', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await schedule()
    fireEvent.change(screen.getByLabelText(/Outcome notes/), { target: { value: '92/100 — band A2' } })
    await record(LEVEL)

    const p = panel()
    expect(detailValue('Recommended level')).toBe('B1 · Level 1 (L1)')
    // Free text, stored and shown verbatim — never parsed into a level.
    expect(detailValue('Outcome notes')).toBe('92/100 — band A2')
    expect(within(p).getByText('Completed')).toBeTruthy()
    // The recommendation is advice: the request is still NEW and the panel
    // offers nothing that would act on the level.
    expect(screen.getByText('New request')).toBeTruthy()
    for (const name of [/apply/i, /enrol/i, /promote/i, /move/i, /assign/i]) {
      expect(within(p).queryByRole('button', { name })).toBeNull()
    }
  })

  it('records an override beside the recommendation instead of over it', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await schedule()
    await record(LEVEL)
    fireEvent.change(screen.getByLabelText('Override to level (required)'), { target: { value: LEVEL2 } })
    fireEvent.change(screen.getByLabelText('Reason (optional, max 2000)'), { target: { value: 'parent request' } })
    fireEvent.click(screen.getByRole('button', { name: 'Record override' }))
    await waitFor(() => expect(screen.getByText(/Override recorded beside the recommendation/)).toBeTruthy())

    const posts = placementCalls(calls, '/level-overrides', 'POST')
    expect(posts.length).toBe(1)
    const body = JSON.parse(String(posts[0].init!.body))
    expect(body).toEqual({ overridden_to_level_id: LEVEL2, reason: 'parent request' })
    // The recommendation is not an input to its own override — sending it would
    // offer the caller the diff §20.6 forbids.
    for (const forbidden of ['recommended_level_id', 'previous_level_id', 'decided_at', 'decided_by', 'overrides_override_id', 'enroll', 'apply', 'group_id', 'version']) {
      expect(body).not.toHaveProperty(forbidden)
    }
    // The screen re-read the result afterwards, and it still recommends L1: the
    // override stands beside the recommendation in its own table.
    expect(detailValue('Recommended level')).toBe('B1 · Level 1 (L1)')
    expect(within(trail()).getByText('B1 · Level 2 (L2)')).toBeTruthy()
    expect(within(trail()).getByText('parent request')).toBeTruthy()
    // And nothing was executed: the request has not moved.
    expect(screen.getByText('New request')).toBeTruthy()
  })

  it('keeps every override in the trail with none of them marked as the winner', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await schedule()
    await record(LEVEL)

    fireEvent.change(screen.getByLabelText('Override to level (required)'), { target: { value: LEVEL2 } })
    fireEvent.click(screen.getByRole('button', { name: 'Record override' }))
    await waitFor(() => expect(within(trail()).getAllByRole('row').length).toBe(2))

    // Overriding back to the recommended level is permitted, and appends a
    // second row rather than undoing the first.
    fireEvent.change(screen.getByLabelText('Override to level (required)'), { target: { value: LEVEL } })
    fireEvent.click(screen.getByRole('button', { name: 'Record override' }))
    await waitFor(() => expect(within(trail()).getAllByRole('row').length).toBe(3))

    const headers = within(trail()).getAllByRole('columnheader').map((h) => h.textContent?.trim())
    expect(headers).toEqual(['Overridden to', 'Decided', 'By', 'Reason'])
    // No column, badge or flag elects one of them: §20.10 item 5 has not ruled
    // whether an override may itself be overridden. (The caption says as much in
    // prose, so the check reads the cells rather than the whole table.)
    const cells = within(trail()).getAllByRole('cell').map((c) => c.textContent?.trim() ?? '')
    expect(cells.filter((c) => /current|winning|effective|superseded|applied/i.test(c))).toEqual([])
    expect(detailValue('Recommended level')).toBe('B1 · Level 1 (L1)')
  })

  it('omits an empty reason rather than sending an empty string', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await schedule()
    await record(LEVEL)
    fireEvent.change(screen.getByLabelText('Override to level (required)'), { target: { value: LEVEL2 } })
    fireEvent.click(screen.getByRole('button', { name: 'Record override' }))
    await waitFor(() => expect(placementCalls(calls, '/level-overrides', 'POST').length).toBe(1))
    expect(JSON.parse(String(placementCalls(calls, '/level-overrides', 'POST')[0].init!.body)))
      .toEqual({ overridden_to_level_id: LEVEL2, reason: null })
  })

  it('withholds the override control from principals without admission.decide', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, ['admission.view', 'admission.create', 'levels.view'])
    await schedule()
    await record(LEVEL)
    // Recording is `admission.create`; overriding is `admission.decide` — two
    // authorities, zero new codes (§20.9).
    expect(screen.queryByLabelText('Override to level (required)')).toBeNull()
    expect(screen.queryByRole('button', { name: 'Record override' })).toBeNull()
    // The trail is still readable: it is gated on admission.view.
    expect(within(panel()).getByText('No override has been recorded for this result.')).toBeTruthy()
    expect(placementCalls(calls, '/level-overrides', 'POST').length).toBe(0)
    expect(placementCalls(calls, '/level-overrides').length).toBeGreaterThan(0)
  })

  it('shows a viewer the test and the result but no way to write either', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, ['admission.view', 'levels.view'])
    seedPlacementRows()
    await waitFor(() => expect(within(panel()).getByText('Completed')).toBeTruthy())
    // R-2.1 — this viewer holds `levels.view` but neither `programs.view` nor
    // `curriculum.view`, so the chain Level → Curriculum → Program cannot be
    // walked and the label degrades one segment at a time: the Level's own name,
    // never a uuid and never a thrown render.
    expect(detailValue('Recommended level')).toBe('Level 1 (L1)')
    expect(detailValue('Outcome notes')).toBe('92/100 — band A2')
    expect(screen.queryByRole('button', { name: 'Schedule placement test' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Record result' })).toBeNull()
    expect(screen.queryByLabelText('Recommended level (required)')).toBeNull()
    expect(placementCalls(calls, '/placement-tests', 'POST').length).toBe(0)
    expect(placementCalls(calls, '/result', 'POST').length).toBe(0)
  })

  it('shows no placement surface at all without admission.view or admission.create', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, ['admission.cancel'])
    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    expect(screen.queryByRole('region', { name: 'Placement' })).toBeNull()
    expect(placementCalls(calls, '/placement-tests').length).toBe(0)
    expect(placementCalls(calls, '/result').length).toBe(0)
  })

  it('offers no way to edit or delete a test, a result or an override', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await schedule()
    await record(LEVEL)
    fireEvent.change(screen.getByLabelText('Override to level (required)'), { target: { value: LEVEL2 } })
    fireEvent.click(screen.getByRole('button', { name: 'Record override' }))
    await waitFor(() => expect(within(trail()).getAllByRole('row').length).toBe(2))
    // §20.6: "No UPDATE and no DELETE path may exist at any layer" — including
    // this one, which is the layer that would have to offer the button.
    const p = panel()
    for (const name of [/^Edit/, /^Delete/, /^Remove/, /^Undo/, /^Revoke/, /^Cancel/, /^Retake/, /^Reschedul/]) {
      expect(within(p).queryByRole('button', { name })).toBeNull()
    }
  })

  it('shows a SCHEDULED test with no result card, and treats the 404 as “not yet”', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await schedule()
    const p = panel()
    // The result endpoint answered 404 because nothing has been recorded. That
    // is the expected answer, so the screen shows the recording form, not an error.
    expect(within(p).getAllByRole('cell')[0].textContent).toBe('Scheduled')
    expect(within(p).queryByText('Result')).toBeNull()
    expect(within(p).queryByRole('alert')).toBeNull()
    expect(within(p).getByRole('button', { name: 'Record result' })).toBeTruthy()
  })

  it('surfaces a refusal instead of claiming the result was recorded', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await schedule()
    const stub = vi.spyOn(api, 'recordPlacementResult').mockResolvedValue({
      ok: false, status: 409, error: { code: 'CONFLICT', message: 'A result is already recorded for this placement test' },
    } as Awaited<ReturnType<typeof api.recordPlacementResult>>)
    fireEvent.change(screen.getByLabelText('Recommended level (required)'), { target: { value: LEVEL } })
    fireEvent.click(screen.getByRole('button', { name: 'Record result' }))
    await waitFor(() => expect(screen.getByText('A result is already recorded for this placement test')).toBeTruthy())
    expect(screen.queryByText(/Result recorded/)).toBeNull()
    stub.mockRestore()
  })
})

// ACT-25 (ADR-033 §20.7) — the placement gate. It adds no control to this
// screen: the gate is a precondition on the one confirmation route, and the
// screen's whole contribution is to repeat the refusal rather than fail
// quietly. So these tests are about honesty, not arithmetic — the UI never
// decides whether the gate fires, because §20.5 rule 1 puts that flag in the
// Program BC, which this screen may not even be permitted to read.
describe('AdmissionDetail placement gate (ACT-25)', () => {
  beforeEach(() => { vi.restoreAllMocks() })

  const panel = () => screen.getByRole('region', { name: 'Placement' })

  async function clickConfirm() {
    await waitFor(() => expect(screen.getByRole('button', { name: 'Confirm' })).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Confirm' }))
  }

  // The guidance line under the message. Matched loosely because the JSX wraps
  // it across lines; the point is that it names where to act, not its wording.
  const GUIDANCE = /Placement is recorded in the Placement card below/

  it('repeats the refusal verbatim, naming the missing placement', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    confirmRefusal = PLACEMENT_REFUSAL
    await clickConfirm()

    const alert = await waitFor(() => screen.getByRole('alert'))
    // The server's own sentence, not a house paraphrase: it is the only party
    // that knows *which* precondition failed, so rewriting it loses the fact.
    expect(alert.textContent).toContain(PLACEMENT_REFUSAL.message)
    expect(calls.filter((c) => c.url.includes(`/admission-requests/${ADMISSION}/confirm`)).length).toBe(1)
    // Nothing moved, and nothing was claimed to have moved.
    expect(screen.getByText('New request')).toBeTruthy()
    expect(screen.queryByText(/Admission confirmed/)).toBeNull()
  })

  it('shows the refusal beside the button instead of replacing the screen', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    confirmRefusal = PLACEMENT_REFUSAL
    await clickConfirm()
    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy())

    // A refusal is not a broken screen. The record, the lifecycle controls and
    // above all the Placement card the user has to act in are all still there —
    // routing this through the screen-level error state would hide the remedy
    // it is pointing at.
    expect(screen.getByText('Ann Applicant')).toBeTruthy()
    expect(panel()).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Schedule placement test' })).toBeTruthy()
    // The alert sits in the Lifecycle card, where the refused action is, and not
    // in the Placement card, where nothing failed.
    expect(within(panel()).queryByRole('alert')).toBeNull()
  })

  it('points at the Placement card for a placement refusal', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    confirmRefusal = PLACEMENT_REFUSAL
    await clickConfirm()
    const alert = await waitFor(() => screen.getByRole('alert'))
    expect(within(alert).getByText(GUIDANCE)).toBeTruthy()
  })

  it('adds no guidance line to a refusal that is not about placement', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    // §19.4 conflicts are refused on the same route. The mock answers one here
    // without regard to the displayed status, because what is under test is the
    // screen's reading of the message — a different problem must not be given
    // the placement answer.
    confirmRefusal = { status: 409, code: 'CONFLICT', message: 'Cannot confirm a request in status DECLINED' }
    await clickConfirm()
    const alert = await waitFor(() => screen.getByRole('alert'))
    expect(alert.textContent).toContain('Cannot confirm a request in status DECLINED')
    expect(within(alert).queryByText(GUIDANCE)).toBeNull()
    expect(alert.textContent).not.toMatch(/placement/i)
  })

  it('creates no placement record by being refused', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    confirmRefusal = PLACEMENT_REFUSAL
    await clickConfirm()
    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy())

    // The gate refuses; it does not schedule the test it is asking for. Doing so
    // would assert a scheduling fact nobody stated (§20.6), and the refusal
    // writes nothing at all — not here and not on the request.
    expect(calls.filter((c) => c.url.includes('/placement-tests') && c.init?.method === 'POST').length).toBe(0)
    expect(within(panel()).getByText('No placement test has been scheduled for this request.')).toBeTruthy()
    expect(screen.getByText('New request')).toBeTruthy()
  })

  it('confirms once the placement result exists, and drops the refusal', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    confirmRefusal = PLACEMENT_REFUSAL
    await clickConfirm()
    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy())

    // The remedy, in the order the gate asks for it: schedule, then record. A
    // scheduled test is not enough for the server, and this screen never claims
    // otherwise — it simply asks again and repeats whatever comes back.
    fireEvent.click(screen.getByRole('button', { name: 'Schedule placement test' }))
    await waitFor(() => expect(screen.getByText(/Placement test scheduled/)).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Recommended level (required)'), { target: { value: LEVEL } })
    fireEvent.click(screen.getByRole('button', { name: 'Record result' }))
    await waitFor(() => expect(within(panel()).getByText('Result')).toBeTruthy())

    fireEvent.click(screen.getByRole('button', { name: 'Confirm' }))
    await waitFor(() => expect(screen.getByText('Confirmed')).toBeTruthy())
    // The stale explanation is gone: it was cleared when the second attempt was
    // made, not left standing beside a request that has since moved.
    expect(screen.queryByRole('alert')).toBeNull()
    expect(screen.getByText(/Admission confirmed/)).toBeTruthy()
    expect(calls.filter((c) => c.url.includes(`/admission-requests/${ADMISSION}/confirm`)).length).toBe(2)
  })

  it('explains the refusal to a principal who cannot read the program flag', async () => {
    // §20.5 rule 1: `requires_placement_test` belongs to the Program BC and is
    // read behind `programs.view`. Without it this screen cannot know the gate
    // exists — which is exactly why the explanation has to come from the server.
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL.filter((p) => p !== 'programs.view'))
    confirmRefusal = PLACEMENT_REFUSAL
    await clickConfirm()
    const alert = await waitFor(() => screen.getByRole('alert'))
    expect(alert.textContent).toContain(PLACEMENT_REFUSAL.message)
    expect(within(alert).getByText(GUIDANCE)).toBeTruthy()
  })

  it('neither disables Confirm on a guess nor offers a way around the gate', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByRole('button', { name: 'Confirm' })).toBeTruthy())
    const lifecycle = screen.getByText('Lifecycle').parentElement as HTMLElement

    // Confirm stays offered. A screen that pre-emptively disabled it would be
    // guessing at a flag it cannot read, and would hide a legal action from
    // every request whose program requires nothing (§20.5 rules 1 and 2).
    expect((screen.getByRole('button', { name: 'Confirm' }) as HTMLButtonElement).disabled).toBe(false)
    // And the gate is not restated, waived or overridden here: ACT-25 released
    // no such command, so there is no control to offer.
    for (const name of [/placement/i, /waive/i, /override/i, /force/i, /skip/i, /bypass/i]) {
      expect(within(lifecycle).queryByRole('button', { name })).toBeNull()
    }
    expect(lifecycle.textContent).not.toMatch(/requires a placement test/i)
  })
})

// ACT-13 — the three things Phase 2 put on the record, surfaced. Every one of
// them is display or navigation, so the load-bearing assertions come in pairs:
// what shows when the fact exists, and what does NOT show when it is absent.
// P-07 is the sharpest of them — an Arabic name that is missing must render as
// nothing, because the alternative is a romanised guess.
describe('AdmissionDetail / AdmissionForm — the repaired record (ACT-13)', () => {
  beforeEach(() => { vi.restoreAllMocks() })

  const AR_FIRST = 'آن'
  const AR_LAST = 'الطالبة'

  async function fillRequiredRefs() {
    fireEvent.change(screen.getByLabelText('Subject'), { target: { value: SUBJECT } })
    fireEvent.change(screen.getByLabelText('Program'), { target: { value: PROGRAM } })
    fireEvent.change(screen.getByLabelText('Curriculum'), { target: { value: CURRICULUM } })
    fireEvent.change(screen.getByLabelText('Level'), { target: { value: LEVEL } })
    // ACT-01 (OWNER DECISION 1) — gender joins the required set, and the select
    // opens on its empty placeholder. These tests are about the Arabic name, so
    // the gender is answered once, here, and left alone.
    fireEvent.change(screen.getByLabelText(/Gender/), { target: { value: 'FEMALE' } })
  }

  const createBody = (calls: FetchCall[]) =>
    JSON.parse(String(calls.filter((c) => c.url === '/admission-requests' && c.init?.method === 'POST')[0].init!.body))

  it('round-trips an Arabic name from the form to the record', async () => {
    const calls = renderAt('/admissions/new', <AdmissionForm />, FULL)
    await waitFor(() => expect(screen.getByLabelText('First name')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('First name'), { target: { value: 'Ann' } })
    fireEvent.change(screen.getByLabelText('Last name'), { target: { value: 'Applicant' } })
    fireEvent.change(screen.getByLabelText('الاسم بالعربية'), { target: { value: AR_FIRST } })
    fireEvent.change(screen.getByLabelText('اللقب بالعربية'), { target: { value: AR_LAST } })
    await fillRequiredRefs()
    fireEvent.click(screen.getByRole('button', { name: 'Create admission' }))

    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    // On the wire exactly as typed — no normalisation, no romanisation.
    expect(createBody(calls)).toMatchObject({ first_name_ar: AR_FIRST, last_name_ar: AR_LAST })
    // And back on the screen the form navigated to: Latin heading, Arabic beneath.
    const secondary = screen.getByTestId('admission-name-ar')
    expect(secondary.textContent).toBe(`${AR_FIRST} ${AR_LAST}`)
    expect(screen.getByRole('heading', { name: 'Ann Applicant' })).toBeTruthy()
  })

  it('carries the RTL attributes of the Student precedent on both inputs', async () => {
    renderAt('/admissions/new', <AdmissionForm />, FULL)
    await waitFor(() => expect(screen.getByLabelText('الاسم بالعربية')).toBeTruthy())
    for (const label of ['الاسم بالعربية', 'اللقب بالعربية']) {
      const input = screen.getByLabelText(label) as HTMLInputElement
      expect(input.getAttribute('dir')).toBe('rtl')
      expect(input.getAttribute('lang')).toBe('ar')
      expect(input.maxLength).toBe(100)
    }
    // The Latin pair is untouched: it stays LTR, as StudentForm has it.
    expect((screen.getByLabelText('First name') as HTMLInputElement).getAttribute('dir')).toBeNull()
  })

  it('marks the displayed Arabic name as Arabic and RTL', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    admissionArabic = { first_name_ar: AR_FIRST, last_name_ar: AR_LAST }
    const secondary = await waitFor(() => screen.getByTestId('admission-name-ar'))
    expect(secondary.getAttribute('dir')).toBe('rtl')
    expect(secondary.getAttribute('lang')).toBe('ar')
  })

  it('shows no Arabic line for a Latin-only request, and never romanises one', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    // The record carries no Arabic name, so there is no second line — not an
    // empty one, and above all not "Ann Applicant" written twice (P-07).
    expect(screen.queryByTestId('admission-name-ar')).toBeNull()
    expect(screen.getAllByText('Ann Applicant').length).toBe(1)
  })

  it('never fills one script from the other, and offers nothing that would', async () => {
    const calls = renderAt('/admissions/new', <AdmissionForm />, FULL)
    await waitFor(() => expect(screen.getByLabelText('First name')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('First name'), { target: { value: 'Ann' } })
    fireEvent.change(screen.getByLabelText('Last name'), { target: { value: 'Applicant' } })
    // Typing the Latin pair left the Arabic pair empty. P-07 forbids the
    // transliteration that would have filled it.
    expect((screen.getByLabelText('الاسم بالعربية') as HTMLInputElement).value).toBe('')
    expect((screen.getByLabelText('اللقب بالعربية') as HTMLInputElement).value).toBe('')
    // And the reverse direction is just as forbidden.
    fireEvent.change(screen.getByLabelText('الاسم بالعربية'), { target: { value: AR_FIRST } })
    expect((screen.getByLabelText('First name') as HTMLInputElement).value).toBe('Ann')
    // No control claims to do it either.
    for (const name of [/translat/i, /transliterat/i, /romanis/i, /romaniz/i, /auto.?fill/i, /copy from/i, /generate/i]) {
      expect(screen.queryByRole('button', { name })).toBeNull()
    }
    // Nothing was sent while typing: the mapping does not happen server-side on
    // a keystroke either, because no keystroke calls anything.
    expect(calls.filter((c) => c.init?.method === 'POST' && c.url === '/admission-requests').length).toBe(0)
  })

  it('keeps Latin required and Arabic optional', async () => {
    const calls = renderAt('/admissions/new', <AdmissionForm />, FULL)
    await waitFor(() => expect(screen.getByLabelText('الاسم بالعربية')).toBeTruthy())
    // Arabic alone is not a name the record accepts.
    fireEvent.change(screen.getByLabelText('الاسم بالعربية'), { target: { value: AR_FIRST } })
    fireEvent.change(screen.getByLabelText('اللقب بالعربية'), { target: { value: AR_LAST } })
    await fillRequiredRefs()
    fireEvent.click(screen.getByRole('button', { name: 'Create admission' }))
    await waitFor(() => expect(screen.getByText(/First name and last name are required/)).toBeTruthy())
    expect(calls.filter((c) => c.url === '/admission-requests' && c.init?.method === 'POST').length).toBe(0)

    // Latin alone is. A blank Arabic input sends null, not an empty string.
    fireEvent.change(screen.getByLabelText('الاسم بالعربية'), { target: { value: '' } })
    fireEvent.change(screen.getByLabelText('اللقب بالعربية'), { target: { value: '  ' } })
    fireEvent.change(screen.getByLabelText('First name'), { target: { value: 'Ann' } })
    fireEvent.change(screen.getByLabelText('Last name'), { target: { value: 'Applicant' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create admission' }))
    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    expect(createBody(calls)).toMatchObject({ first_name_ar: null, last_name_ar: null })
  })

  it('shows no enrollment link while the reference is absent', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    // A request that has not reached ENROLLED has nothing to point at, so there
    // is no link to click — the dead link this act had to avoid.
    expect(screen.queryByRole('link', { name: /View enrollment/ })).toBeNull()
    const value = screen.getByText('Enrollment').nextElementSibling
    // REPAIR-04: a bare dash left the operator to guess whether the enrollment
    // was missing, hidden or still loading. The absence is now stated.
    expect(value?.textContent?.trim()).toBe('Not enrolled yet')
  })

  it('links forward to the one enrollment, and arrives on it', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    admissionStatus = 'ENROLLED'
    admissionEnrollmentId = ENROLLMENT
    const link = await waitFor(() => screen.getByRole('link', { name: 'View enrollment ENR-2026-0007' }))
    expect(link.getAttribute('href')).toBe(`/enrollments?enrollment_id=${ENROLLMENT}`)

    // Following it lands on that enrollment and not on the whole list, which is
    // what makes it a *forward* link rather than a change of subject.
    fireEvent.click(link)
    await waitFor(() => expect(screen.getByTestId('enrollment-filter-note')).toBeTruthy())
    expect(screen.getByText('Showing one enrollment', { exact: false })).toBeTruthy()
    expect(screen.getByRole('link', { name: 'show all enrollments' })).toBeTruthy()
    expect(screen.getAllByRole('row').length).toBe(2)
  })

  it('labels the link honestly when the enrollment number cannot be read', async () => {
    // Naming the row is an Enrollment read. Without `enrollments.view` the label
    // says so; the link is still offered, because the id on the record is a fact
    // and withholding navigation would be a guess about the next screen.
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, ['admission.view'])
    admissionStatus = 'ENROLLED'
    admissionEnrollmentId = ENROLLMENT
    const link = await waitFor(() => screen.getByRole('link', { name: /View enrollment/ }))
    expect(link.textContent).toBe('View enrollment — number hidden without permission to view enrollments')
    expect(link.textContent).not.toContain('enrollments.view')
    expect(link.textContent).not.toContain(ENROLLMENT)
  })

  // The note-history card, addressed by its heading so the assertions cannot
  // drift onto the decision table beside it.
  const history = () => screen.getByText('Note history').parentElement as HTMLElement

  it('shows an honest placeholder for an empty note history', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByText('Note history')).toBeTruthy())
    // Empty is a fact, and it is stated. Not a blank card, and not a table with
    // no rows pretending to be one.
    expect(within(history()).getByText('No note has been recorded for this request.')).toBeTruthy()
    expect(within(history()).queryByRole('table')).toBeNull()
    expect(calls.filter((c) => c.url.includes(`/admission-requests/${ADMISSION}/notes`) && c.init?.method !== 'POST').length).toBeGreaterThan(0)
  })

  it('renders the history in the order the server gave it, appending each note', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByLabelText('Note (max 2000)')).toBeTruthy())

    fireEvent.change(screen.getByLabelText('Note (max 2000)'), { target: { value: 'called the guardian' } })
    fireEvent.click(screen.getByRole('button', { name: 'Add note' }))
    await waitFor(() => expect(within(history()).getByText('called the guardian')).toBeTruthy())

    fireEvent.change(screen.getByLabelText('Note (max 2000)'), { target: { value: 'documents received' } })
    fireEvent.click(screen.getByRole('button', { name: 'Add note' }))
    await waitFor(() => expect(within(history()).getByText('documents received')).toBeTruthy())

    // Both rows stand: the second did not replace the first, and the oldest is
    // still first — created_at ascending, unmodified by the client.
    const rows = within(within(history()).getByRole('table')).getAllByRole('row')
    expect(rows.length).toBe(3)
    expect(rows[1].textContent).toContain('called the guardian')
    expect(rows[2].textContent).toContain('documents received')
    expect(within(history()).getByText(/never edited and never removed/)).toBeTruthy()
  })

  it('offers no way to edit or delete a note', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByLabelText('Note (max 2000)')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Note (max 2000)'), { target: { value: 'a recorded fact' } })
    fireEvent.click(screen.getByRole('button', { name: 'Add note' }))
    await waitFor(() => expect(within(history()).getByText('a recorded fact')).toBeTruthy())
    // Add-only at every layer, including the one that would have to offer the
    // button: there is no update and no delete route behind either affordance.
    const card = history()
    for (const name of [/^Edit/, /^Delete/, /^Remove/, /^Undo/, /^Revise/, /^Save/]) {
      expect(within(card).queryByRole('button', { name })).toBeNull()
    }
    expect(within(card).queryAllByRole('textbox').length).toBe(0)
  })

  it('withholds the history from a principal without admission.view', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, ['admission.cancel'])
    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    expect(screen.queryByText('Note history')).toBeNull()
    expect(calls.filter((c) => c.url.includes(`/admission-requests/${ADMISSION}/notes`)).length).toBe(0)
  })

  // Field 14 as assertions — narrowed to what is still blocked. GOV-01 released
  // the nine-state pipeline (ACT-17/18/19/21/22), so the contact and follow-up
  // controls this test once asserted the *absence* of are now required; what it
  // still guards is the part that stayed blocked: ACT-20 demand aggregation, any
  // recommendation surface, and a status control that would let the desk write a
  // state directly instead of taking an authorized §19.4 edge.
  it('offers the released pipeline without building the blocked capabilities', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByText('Note history')).toBeTruthy())

    // No status control. The only select on the screen is ACT-21's decision
    // record, whose vocabulary is disjoint from the nine lifecycle states — so
    // the check is that no select offers a status, not that no select exists.
    // A dropdown of statuses would be a write path around the matrix.
    const STATUSES = ['NEW', 'WAITING', 'CONTACTED', 'CONTACT_SCHEDULED', 'CONFIRMED', 'DEFERRED', 'ENROLLED', 'DECLINED', 'CANCELLED']
    for (const select of Array.from(document.querySelectorAll('select'))) {
      const values = Array.from(select.options).map((o) => o.value)
      expect(values.filter((v) => STATUSES.includes(v))).toEqual([])
    }

    // The date inputs are exactly the two the state allows: ACT-19's call date
    // and ACT-24's placement date. The *record* form's own next-call date is
    // absent because §19.4 gives NEW no record-contact edge — the count is a
    // matrix assertion, not a layout one.
    const dates = Array.from(document.querySelectorAll('input[type="date"]'))
      .map((d) => document.querySelector(`label[for="${d.id}"]`)?.textContent?.trim() ?? d.id)
    expect(dates).toEqual(['Call date (required)', 'Scheduled date (optional)'])

    // No demand-recommendation panel. The scan excludes ACT-24's placement card,
    // which legitimately carries a *recommended level* — that is a placement
    // fact, not the ACT-20 recommendation this act must not build.
    const placement = screen.getByRole('region', { name: 'Placement' })
    const labels = Array.from(document.querySelectorAll('label'))
      .filter((l) => !placement.contains(l))
      .map((l) => l.textContent?.trim() ?? '')
    expect(labels.filter((l) => /recommend|demand/i.test(l))).toEqual([])

    // And no control for anything GOV-01 left blocked or ADR-033 forbids: no
    // demand or recommendation action, no reopen of a terminal request, and not
    // the `Requeue` spelling §19.6 released in favour of QueueForFollowUp.
    for (const name of [/recommend/i, /demand/i, /reopen/i, /re-?open/i, /requeue/i, /waiting list/i]) {
      expect(screen.queryByRole('button', { name })).toBeNull()
    }

    // The released half, stated positively so a regression that silently drops
    // the pipeline is a failure rather than a quiet return to field 14.
    expect(screen.getByRole('button', { name: 'Schedule call' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Queue for follow-up' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Defer' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Decline' })).toBeTruthy()
  })
})

// ACT-18/19 (ADR-033 §19.4/§19.5/§19.6) — the reception desk's own writes, which
// GOV-01 released. Every test here walks the matrix rather than setting a status:
// the mock refuses an out-of-source write with the server's 409, so a control
// offered from the wrong state fails here instead of being trusted to review.
describe('AdmissionDetail contact & follow-up (ACT-18/19)', () => {
  beforeEach(() => vi.restoreAllMocks())

  const contactCard = () => screen.getByRole('region', { name: 'Contact and follow-up' })
  const historyCard = () => screen.getByRole('region', { name: 'Contact history' })
  const followUpValue = () => screen.getByText('Follow-up').nextElementSibling?.textContent?.trim() ?? ''
  const shown = (day: string) => new Date(`${day}T00:00:00`).toLocaleDateString()

  it('schedules the next call, and the request follows the attempt', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByText('New request')).toBeTruthy())
    // §19.4 gives NEW no record-contact edge, so the desk is offered the plan and
    // not the outcome — the absence is the matrix, not a layout accident.
    expect(within(contactCard()).queryByLabelText('What happened (required)')).toBeNull()
    expect(followUpValue()).toBe('Not scheduled')

    const when = dayKey(3)
    fireEvent.change(screen.getByLabelText('Call date (required)'), { target: { value: when } })
    fireEvent.change(screen.getByLabelText('What this call is for (optional)'), {
      target: { value: 'introduce the programme' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Schedule call' }))

    await waitFor(() => expect(screen.getByText('Contact scheduled')).toBeTruthy())
    const posts = calls.filter((c) => c.url.endsWith('/schedule-contact'))
    expect(posts.length).toBe(1)
    expect(JSON.parse(String(posts[0].init!.body))).toEqual({
      next_follow_up_date: when,
      notes: 'introduce the programme',
    })

    // The date on the request is the server's projection, read back rather than
    // assumed: the 201 answered with the attempt, so the screen re-read.
    expect(followUpValue()).toContain(shown(when))
    expect(calls.filter((c) => c.url.endsWith(`/admission-requests/${ADMISSION}`)).length).toBeGreaterThan(1)

    // The form follows the state: CONTACT_SCHEDULED has no second schedule edge,
    // and now has a record edge.
    expect(within(contactCard()).queryByRole('button', { name: 'Schedule call' })).toBeNull()
    expect(within(contactCard()).getByRole('button', { name: 'Record call' })).toBeTruthy()
    expect(screen.getByText('Next step: Record the call once it happens')).toBeTruthy()

    const entries = within(historyCard()).getAllByRole('listitem')
    expect(entries.length).toBe(1)
    expect(entries[0].textContent).toContain('planned call')
    expect(entries[0].textContent).toContain('The outcome has not been recorded yet.')
  })

  /** NEW has no record-contact edge, so every recording test starts by taking the
   *  edge that does exist. Going through the UI rather than assigning a status is
   *  the point: the cycle is what §19.4 authorizes, not what the mock allows. */
  const reachScheduled = async () => {
    fireEvent.change(screen.getByLabelText('Call date (required)'), { target: { value: dayKey(0) } })
    fireEvent.click(screen.getByRole('button', { name: 'Schedule call' }))
    await waitFor(() => expect(screen.getByRole('button', { name: 'Record call' })).toBeTruthy())
  }

  it('records a call as free text, with no outcome vocabulary to pick from', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByText('New request')).toBeTruthy())
    await reachScheduled()

    // §19.7 ratified no vocabulary of contact results, so the outcome is typed.
    // A select here would be a business rule nobody wrote.
    const result = screen.getByLabelText('What happened (required)')
    expect(result.tagName).toBe('INPUT')
    expect(within(contactCard()).queryAllByRole('combobox').length).toBe(0)

    const next = dayKey(2)
    fireEvent.change(result, { target: { value: 'spoke to the mother' } })
    fireEvent.change(screen.getByLabelText('Notes (optional)'), { target: { value: 'wants a Saturday visit' } })
    fireEvent.change(screen.getByLabelText('Next call date (optional)'), { target: { value: next } })
    fireEvent.click(screen.getByRole('button', { name: 'Record call' }))

    await waitFor(() => expect(screen.getByText('Contacted')).toBeTruthy())
    const posts = calls.filter((c) => c.url.endsWith('/record-contact'))
    expect(posts.length).toBe(1)
    expect(JSON.parse(String(posts[0].init!.body))).toEqual({
      result: 'spoke to the mother',
      notes: 'wants a Saturday visit',
      next_follow_up_date: next,
    })
    expect(followUpValue()).toContain(shown(next))

    // BR-109 — a person may be contacted several times, so both attempts stand:
    // the recorded one was appended beside the planned one, not over it.
    const entries = within(historyCard()).getAllByRole('listitem')
    expect(entries.length).toBe(2)
    expect(entries[0].textContent).toContain('planned call')
    expect(entries[1].textContent).toContain('recorded call')
    expect(entries[1].textContent).toContain('spoke to the mother')
    expect(entries[1].textContent).toContain('wants a Saturday visit')

    // And no self-edge: recording again from CONTACTED would 409, so the form is
    // gone and the desk is offered the next call instead.
    expect(within(contactCard()).queryByRole('button', { name: 'Record call' })).toBeNull()
    expect(within(contactCard()).getByRole('button', { name: 'Schedule call' })).toBeTruthy()
  })

  it('clears the follow-up when a concluded call sets no next date', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByText('New request')).toBeTruthy())
    await reachScheduled()
    expect(followUpValue()).not.toBe('Not scheduled')

    fireEvent.change(screen.getByLabelText('What happened (required)'), {
      target: { value: 'enrolling elsewhere, no further call needed' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Record call' }))
    await waitFor(() => expect(screen.getByText('Contacted')).toBeTruthy())

    // The empty field is sent as null, not omitted: §19.5 makes the date a
    // projection of the latest attempt, so "no next call" has to be stated for
    // the server to clear what the scheduling wrote.
    const body = JSON.parse(String(calls.filter((c) => c.url.endsWith('/record-contact'))[0].init!.body))
    expect(body).toEqual({
      result: 'enrolling elsewhere, no further call needed',
      notes: null,
      next_follow_up_date: null,
    })
    expect(followUpValue()).toBe('Not scheduled')
    const entries = within(historyCard()).getAllByRole('listitem')
    expect(entries[1].textContent).toContain('no next call set')
  })

  it('queues for follow-up without committing to a date', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByText('New request')).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Queue for follow-up' }))

    await waitFor(() => expect(screen.getByText('Waiting for follow-up')).toBeTruthy())
    const posts = calls.filter((c) => c.url.endsWith('/queue-for-follow-up'))
    expect(posts.length).toBe(1)
    expect(JSON.parse(String(posts[0].init!.body))).toEqual({})
    // BR-107 — a request may wait indefinitely, and queueing is not an attempt:
    // no date was committed and no contact row was written.
    expect(followUpValue()).toBe('Not scheduled')
    expect(within(historyCard()).queryAllByRole('listitem').length).toBe(0)
    // WAITING has no self-edge, so the button that got here is gone.
    expect(within(contactCard()).queryByRole('button', { name: 'Queue for follow-up' })).toBeNull()
    expect(within(contactCard()).getByRole('button', { name: 'Record call' })).toBeTruthy()
  })

  it('reads overdue as arithmetic on the stored date, and expires nothing', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByText('New request')).toBeTruthy())
    const late = dayKey(-3)
    fireEvent.change(screen.getByLabelText('Call date (required)'), { target: { value: late } })
    fireEvent.click(screen.getByRole('button', { name: 'Schedule call' }))
    await waitFor(() => expect(screen.getByText('Contact scheduled')).toBeTruthy())

    // Overdue is a comparison, said as one. §29 OD-1 leaves the 90-day
    // expiration NOT_DECIDED, so nothing here may auto-defer, close or age the
    // request out — the status is exactly the one the transition wrote.
    expect(followUpValue()).toBe(`${shown(late)} · overdue by 3 days`)
    expect(within(contactCard()).getByText(
      `The follow-up was due ${shown(late)} — 3 days ago. Nothing expired: the request is still open and still waiting for the call.`,
    )).toBeTruthy()
    expect(screen.getByText('Contact scheduled')).toBeTruthy()
    expect(screen.getByText('Next step: The scheduled call is past due — record what happened')).toBeTruthy()
    // The record edge is still open: being late does not remove the way forward.
    expect(within(contactCard()).getByRole('button', { name: 'Record call' })).toBeTruthy()
  })

  it('offers no contact write to a principal without admission.create', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, ['admission.view', 'admission.decide'])
    await waitFor(() => expect(screen.getByText('New request')).toBeTruthy())
    // §19.7 keeps the two columns apart: the decision code is not the desk's
    // code, so the whole card is absent rather than present-but-disabled.
    expect(screen.queryByRole('region', { name: 'Contact and follow-up' })).toBeNull()
    for (const name of ['Schedule call', 'Record call', 'Queue for follow-up']) {
      expect(screen.queryByRole('button', { name })).toBeNull()
    }
    // Reading is `admission.view`, and it still works: the history is a record,
    // not a capability.
    expect(historyCard()).toBeTruthy()
    expect(calls.some((c) => c.url.endsWith('/contact-attempts'))).toBe(true)
  })

  it('withholds both histories from a principal without admission.view', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, ['admission.cancel'])
    await waitFor(() => expect(screen.getByText('Ann Applicant')).toBeTruthy())
    expect(screen.queryByRole('region', { name: 'Contact history' })).toBeNull()
    expect(screen.queryByRole('region', { name: 'Status history' })).toBeNull()
    expect(calls.some((c) => c.url.endsWith('/contact-attempts'))).toBe(false)
    expect(calls.some((c) => c.url.endsWith('/status-history'))).toBe(false)
  })
})

// ACT-17 (§19.4/§19.5/§19.7) — the three decision edges behind `admission.decide`,
// and the log they write. The permission is checked as a permission: no test here
// names a role, because the screen reads codes and the server re-checks them.
describe('AdmissionDetail decisions & status history (ACT-17)', () => {
  beforeEach(() => vi.restoreAllMocks())

  const log = () => screen.getByRole('region', { name: 'Status history' })

  it('defers with a reason, and a deferral is not an exit', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByText('New request')).toBeTruthy())

    fireEvent.change(screen.getByLabelText('Reason (optional)'), {
      target: { value: 'family travelling until September' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Defer' }))
    await waitFor(() => expect(screen.getByText('Deferred')).toBeTruthy())

    const posts = calls.filter((c) => c.url.endsWith('/defer'))
    expect(posts.length).toBe(1)
    expect(JSON.parse(String(posts[0].init!.body))).toEqual({ reason: 'family travelling until September' })
    // §19.5 — the reason belongs to the transition, so it reads back off the log
    // rather than having overwritten anything.
    expect(within(log()).getByText('family travelling until September')).toBeTruthy()

    // OD-1 item 4 — DEFERRED is not terminal. The way back is the queue, and it
    // is offered; nothing on the screen says the request is closed.
    expect(screen.getByText('Next step: Queue for follow-up when the family is ready')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Queue for follow-up' }))
    await waitFor(() => expect(screen.getByText('Waiting for follow-up')).toBeTruthy())
    expect(within(log()).getByText('Deferred → Waiting for follow-up')).toBeTruthy()
  })

  it('declines only behind a confirmation, and closes the request for good', async () => {
    const calls = renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    await waitFor(() => expect(screen.getByText('New request')).toBeTruthy())

    // Irreversible, so it is confirmed first — and a refused dialog writes nothing.
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(false)
    fireEvent.click(screen.getByRole('button', { name: 'Decline' }))
    expect(confirmSpy).toHaveBeenCalled()
    expect(calls.filter((c) => c.url.endsWith('/decline')).length).toBe(0)
    expect(screen.getByText('New request')).toBeTruthy()

    confirmSpy.mockReturnValue(true)
    fireEvent.click(screen.getByRole('button', { name: 'Decline' }))
    await waitFor(() => expect(screen.getByText('Declined')).toBeTruthy())
    expect(calls.filter((c) => c.url.endsWith('/decline')).length).toBe(1)

    // Terminal, with no reopen edge (OD-1 item 5): every write surface is gone
    // and the screen says why rather than leaving an inert form behind.
    expect(screen.getByText('This request is closed. It cannot be reopened — a family who comes back is a new request.')).toBeTruthy()
    expect(screen.queryByRole('region', { name: 'Contact and follow-up' })).toBeNull()
    for (const name of ['Confirm', 'Defer', 'Decline', 'Schedule call', 'Queue for follow-up', 'Cancel admission']) {
      expect(screen.queryByRole('button', { name })).toBeNull()
    }
  })

  it('appends to the status history and rewrites nothing', async () => {
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, FULL)
    // A request in NEW has already been through one transition, so the log opens
    // with the creation row rather than empty.
    await waitFor(() => expect(within(log()).getByText('Created as New request')).toBeTruthy())
    expect(within(log()).getAllByRole('listitem').length).toBe(1)

    fireEvent.click(screen.getByRole('button', { name: 'Defer' }))
    await waitFor(() => expect(within(log()).getByText('New request → Deferred')).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Queue for follow-up' }))
    await waitFor(() => expect(within(log()).getByText('Deferred → Waiting for follow-up')).toBeTruthy())

    // Three rows, oldest first, and the first one untouched: the log is a record.
    const rows = within(log()).getAllByRole('listitem')
    expect(rows.length).toBe(3)
    expect(rows[0].textContent).toContain('Created as New request')
    expect(within(log()).getByText(/no entry\s+is ever rewritten or removed/)).toBeTruthy()
    // Nothing on it can be acted on — an audit trail with an Edit button is not one.
    for (const name of [/^Edit/, /^Delete/, /^Remove/, /^Undo/, /^Revise/]) {
      expect(within(log()).queryByRole('button', { name })).toBeNull()
    }
    expect(within(log()).queryAllByRole('textbox').length).toBe(0)
  })

  it('splits reception writes from decision writes by permission, not by role', async () => {
    // `admission.create` alone: the desk records its own work and decides nothing.
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, ['admission.view', 'admission.create'])
    await waitFor(() => expect(screen.getByText('New request')).toBeTruthy())
    expect(screen.getByRole('button', { name: 'Schedule call' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Queue for follow-up' })).toBeTruthy()
    for (const name of ['Confirm', 'Defer', 'Decline']) {
      expect(screen.queryByRole('button', { name })).toBeNull()
    }
    // The reason field belongs to the two decisions, so it is absent with them.
    expect(screen.queryByLabelText('Reason (optional)')).toBeNull()
  })

  it('gives the decision controls to whoever holds admission.decide', async () => {
    // The converse of the split, and the whole of the requirement: the code
    // decides, not the role — this principal has no `admission.create` at all.
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, ['admission.view', 'admission.decide'])
    await waitFor(() => expect(screen.getByText('New request')).toBeTruthy())
    for (const name of ['Confirm', 'Defer', 'Decline']) {
      expect(screen.getByRole('button', { name })).toBeTruthy()
    }
    expect(screen.getByLabelText('Reason (optional)')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Schedule call' })).toBeNull()
  })

  it('shows a viewer the record and no decision control at all', async () => {
    // The Teacher default (no `admission.decide` granted): the request is
    // readable, and there is nothing actionable anywhere on it. The API refuses
    // the same codes — a hidden button is not the security control.
    renderAt(`/admissions/${ADMISSION}`, <AdmissionDetail />, ['admission.view'])
    await waitFor(() => expect(screen.getByText('New request')).toBeTruthy())
    expect(log()).toBeTruthy()
    expect(screen.getByRole('region', { name: 'Contact history' })).toBeTruthy()
    for (const name of ['Confirm', 'Defer', 'Decline', 'Schedule call', 'Record call', 'Queue for follow-up', 'Cancel admission']) {
      expect(screen.queryByRole('button', { name })).toBeNull()
    }
    // ACT-29 — and the enrollment handoff is not offered either: it is a link
    // now, so it has to be asserted absent as a link.
    expect(screen.queryByRole('link', { name: 'Create Enrollment' })).toBeNull()
  })
})

// ACT-19 (§19.6) — the queue the desk actually works from. The buckets are read
// from the follow-up date stored on each request, because the only server-side
// filter §19.6 ratified is "due on one exact day"; the screen says so instead of
// presenting a client-side count as the server's.
describe('AdmissionsList follow-up queue (ACT-19)', () => {
  beforeEach(() => vi.restoreAllMocks())

  const OVERDUE_DAY = dayKey(-2)
  const UPCOMING_DAY = dayKey(6)

  function seedQueue(permissions: string[]) {
    const calls = seedBackend(permissions)
    // Ann (the shared row) is due today, so the server read has something to
    // confirm; the other four cover every other bucket exactly once.
    admissionNextFollowUp = dayKey(0)
    extraAdmissionRows = [
      admissionRow({
        id: 'adm-2', first_name: 'Basma', last_name: 'Late', status: 'WAITING',
        next_follow_up_date: OVERDUE_DAY, created_at: '2026-08-10T10:00:00Z',
      }),
      admissionRow({
        id: 'adm-3', first_name: 'Cyrine', last_name: 'Soon', status: 'CONTACT_SCHEDULED',
        next_follow_up_date: UPCOMING_DAY, created_at: '2026-08-11T10:00:00Z',
      }),
      admissionRow({
        id: 'adm-4', first_name: 'Dalia', last_name: 'Quiet', status: 'CONTACTED',
        next_follow_up_date: null, created_at: '2026-08-12T10:00:00Z',
      }),
      admissionRow({
        id: 'adm-5', first_name: 'Emir', last_name: 'Gone', status: 'DECLINED',
        next_follow_up_date: null, created_at: '2026-08-13T10:00:00Z',
      }),
    ]
    return calls
  }

  async function openQueue() {
    render(
      <MemoryRouter initialEntries={['/admissions']}>
        <AuthProvider><Harness><AdmissionsList /></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByRole('tab', { name: /^All open/ })).toBeTruthy())
  }

  const names = () =>
    screen.getAllByRole('row').slice(1).map((r) => r.querySelector('a')?.textContent?.trim() ?? '')

  it('counts every bucket once, and none of them is a status', async () => {
    seedQueue(FULL)
    await openQueue()

    // Five requests, four still open. Overdue, due today and upcoming partition
    // the *dated* open ones; "needs first contact" and "awaiting decision" are
    // readings of the status, and "closed" is the terminal set.
    expect(screen.getByRole('tab', { name: 'All open (4)' })).toBeTruthy()
    expect(screen.getByRole('tab', { name: 'Needs first contact (1)' })).toBeTruthy()
    expect(screen.getByRole('tab', { name: 'Overdue (1)' })).toBeTruthy()
    expect(screen.getByRole('tab', { name: 'Due today (1)' })).toBeTruthy()
    expect(screen.getByRole('tab', { name: 'Upcoming (1)' })).toBeTruthy()
    expect(screen.getByRole('tab', { name: 'Awaiting decision (1)' })).toBeTruthy()
    expect(screen.getByRole('tab', { name: 'Confirmed (0)' })).toBeTruthy()
    expect(screen.getByRole('tab', { name: 'Closed (1)' })).toBeTruthy()

    // The one server-side read there is, reported as the server's own answer —
    // and the client-side derivation is labelled as derived.
    expect(screen.getByText(/The server confirms 1 follow-up due on/)).toBeTruthy()
    expect(screen.getByText(/the server has no overdue filter/)).toBeTruthy()
    expect(screen.getByText(/1 open request has no follow-up scheduled at all/)).toBeTruthy()
  })

  it('works the longest-waiting family first, and says how late each one is', async () => {
    seedQueue(FULL)
    await openQueue()

    // Earliest follow-up first, undated last: the order the desk works in.
    expect(names()).toEqual(['Basma Late', 'Ann Applicant', 'Cyrine Soon', 'Dalia Quiet'])

    fireEvent.click(screen.getByRole('tab', { name: 'Overdue (1)' }))
    expect(names()).toEqual(['Basma Late'])
    const row = screen.getAllByRole('row')[1]
    expect(row.textContent).toContain('Overdue by 2 days')
    // The status is still WAITING — being overdue changes no state (§29 OD-1
    // leaves expiry NOT_DECIDED), and the next step says what to do about it.
    expect(row.textContent).toContain('Waiting for follow-up')
    expect(row.textContent).toContain('Overdue — call the family and record the contact')

    fireEvent.click(screen.getByRole('tab', { name: 'Due today (1)' }))
    expect(names()).toEqual(['Ann Applicant'])
    expect(screen.getAllByRole('row')[1].textContent).toContain('Due today')

    fireEvent.click(screen.getByRole('tab', { name: 'Needs first contact (1)' }))
    expect(names()).toEqual(['Ann Applicant'])

    fireEvent.click(screen.getByRole('tab', { name: 'Closed (1)' }))
    expect(names()).toEqual(['Emir Gone'])
    // Closed rows keep no Cancel: §19.4 has no edge out of a terminal state.
    expect(screen.getAllByRole('row')[1].querySelector('button')).toBeNull()
  })
})
