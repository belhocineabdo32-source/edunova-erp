import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type AdmissionContactAttempt, type AdmissionManagementDecision, type AdmissionManagementDecisionValue, type AdmissionNote, type AdmissionRequest, type AdmissionStatusHistoryEntry, type AdmissionStatusValue, type ApiResult, type Curriculum, type Enrollment, type Guardian, type LevelRef, type Program } from '../api/client'
import { DetailItem, ErrorState, GENDER_LABELS, GUARDIAN_RELATIONSHIP_LABELS, LoadingState, STATUS_LABELS, StatusBadge } from '../components/ui'
import {
  admissionEnrollmentGuidance,
  failureText,
  loadFailureText,
} from '../components/operatorGuidance'
import DataTable, { type Column } from '../components/DataTable'
import PageHeader from '../components/PageHeader'
import PlacementPanel from '../components/PlacementPanel'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied, permissionRequiredNote } from '../auth/permissionMessages'
import { buildLevelContext } from '../api/academicContext'
import {
  CONFIRM_SOURCE_STATES,
  DECLINE_SOURCE_STATES,
  DEFER_SOURCE_STATES,
  QUEUE_SOURCE_STATES,
  RECORD_CONTACT_SOURCE_STATES,
  SCHEDULE_CONTACT_SOURCE_STATES,
  admissionFollowUpBucket,
  admissionNextStep,
  daysOverdue,
  isTerminalAdmission,
  localDayKey,
} from '../api/admissionFollowUp'

// Admission detail — certified surface. Lifecycle (ADR-033 §19.3/§19.4, the
// nine-state pipeline): CONFIRMED → ENROLLED (terminal; POST /{id}/enroll) or
// CANCELLED (terminal; POST /{id}/cancel — NO body). Notes are add-only
// (POST /{id}/notes, content 1–2000).
//
// ACT-22 (ADR-033 §8) restores the documented handoff direction, and this
// screen is where it shows: enrolling is one button with no body. Admission
// *requests* the enrollment and the Enrollment BC creates it, so the operator
// no longer has to open the Enrollment surface, create a row there and hand its
// id back — the select-an-existing-enrollment control that used to stand here
// existed only to serve the inverted ordering.
//
// Admission V2 completes the pipeline surface ACT-17 field 8 deferred. The
// deferral was of the UI, not of the routes — queue-for-follow-up,
// schedule-contact, record-contact, defer and decline have existed on
// `app/api/v1/admission.py` since ACT-17/18/19, and GOV-01 (ADR-033 Amendment
// A1, 2026-08-24) authorized the workflow they belong to. So they are called
// here, under two rules taken from the amendment rather than from convenience:
//
//   - every control is rendered only from the source states §19.4 actually
//     allows, read off the exhaustive matrix in `api/admissionFollowUp.ts`. A
//     control that would 409 is not shown, and a control the matrix allows is
//     not hidden on a guess. CONFIRMED, in particular, has exactly two targets
//     (ENROLLED, CANCELLED), so a confirmed request shows no defer and no
//     decline;
//   - the §19.7 permission split is kept as it was ratified: the three reception
//     writes are `admission.create` — the desk recording its own work — while
//     confirm, defer and decline are `admission.decide`, the single new code.
//     Neither column borrows the other's.
//
// What is still deliberately absent: no status dropdown (a status is the result
// of a transition, never a field to pick), no contact-result vocabulary (§19.7
// ratified none, so the result is the operator's own words), no ACT-20 demand
// recommendation panel (no threshold is specified — §8.2 G-2), and no reopen
// control of any kind (§19.4 has no edge out of a terminal state).
//
// ACT-21 (ADR-033 §19.5) adds the management-decision record: a decision
// control for `admission.decide` holders plus the decision history. Recording
// a decision EXECUTES NOTHING — it opens no group, writes no enrollment and
// moves no status — so the control lives in its own card, deliberately apart
// from the Lifecycle card, and the screen shows no status change after it.
//
// ACT-25 (ADR-033 §20.7) adds no control at all. BR-005 is a precondition on
// confirmation, so the only thing to build is honesty about a refusal: the
// server's explanation, which names the missing placement, shown beside the
// Confirm button instead of blanking the screen. The button stays enabled
// because whether the gate fires is the Program BC's fact (§20.5 rule 1) and
// this screen may not read it — a pre-emptively disabled button would be a
// guess, and a wrong guess either hides a legal action or promises an illegal
// one. The gate is not recomputed here, and no placement state is derived.
//
// ACT-13 surfaces the three things Phase 2 added to the record: the Arabic name
// is display, the enrollment link is navigation, and the note history is read.
// It added no control of its own — at the time the surrounding workflow was
// GOV-01-blocked, so approximating it here would have built it in the layer
// nobody audits. GOV-01 has since landed; the pipeline above is that workflow
// arriving through its own routes, not an approximation of it.

// The six ratified values (ADR-033:466), with plain-language labels. These are
// NOT the ACT-20 recommendation labels, and the copy says what each records
// rather than what it would do — because it does nothing.
const DECISION_OPTIONS: ReadonlyArray<{ value: AdmissionManagementDecisionValue; label: string }> = [
  { value: 'open_group', label: 'Open a group' },
  { value: 'delay', label: 'Delay' },
  { value: 'reject', label: 'Reject' },
  { value: 'merge', label: 'Merge demand' },
  { value: 'open_multiple', label: 'Open multiple groups' },
  { value: 'split', label: 'Split the level' },
]

const DECISION_LABELS = new Map(DECISION_OPTIONS.map((o) => [o.value, o.label]))

// FRONTEND V2 §6, §24 PHASE 4 — the two append-only histories on this screen
// render through the shared <DataTable>. Both column sets are module-level
// because neither closes over state: the cells are pure readings of the row the
// server sent, in the order the server sent them. Nothing is sorted, filtered or
// re-numbered here — a history that reordered itself would stop being a record.
//
// The provenance sentence each table used to carry as a bottom-side <caption>
// now sits beside the table as a <p className="history-note">: DataTable spends
// the caption on the table's accessible name (§20), and hiding those two
// sentences from sighted operators would have removed the one line that says
// why a superseded decision is still on screen.
const DECISION_COLUMNS: Column<AdmissionManagementDecision>[] = [
  { key: 'decision', header: 'Decision', cell: (d) => DECISION_LABELS.get(d.decision) ?? d.decision },
  {
    key: 'decided',
    header: 'Decided',
    className: 'col-nowrap',
    cell: (d) => (d.decided_at ? new Date(d.decided_at).toLocaleString() : '—'),
  },
  { key: 'by', header: 'By', cell: (d) => d.decided_by ?? '—' },
  // The waiting count as it stood when the decision was taken — a recorded
  // fact, not a live number, so it is never recomputed from today's queue.
  { key: 'pending', header: 'Waiting then', align: 'end', cell: (d) => d.pending_demand_count },
  { key: 'rationale', header: 'Rationale', className: 'col-prose', cell: (d) => d.rationale ?? '—' },
]

const NOTE_COLUMNS: Column<AdmissionNote>[] = [
  // `col-prewrap` replaces the inline `whiteSpace: 'pre-wrap'`: a note is the
  // operator's own text, and the line breaks they typed are part of it.
  { key: 'content', header: 'Note', className: 'col-prewrap', cell: (n) => n.content },
  {
    key: 'created',
    header: 'Recorded',
    className: 'col-nowrap',
    cell: (n) => (n.created_at ? new Date(n.created_at).toLocaleString() : '—'),
  },
  { key: 'by', header: 'By', cell: (n) => n.created_by ?? '—' },
]

// ADR-033 §19.4 — the source-state tables live in `api/admissionFollowUp.ts`,
// transcribed once from the exhaustive matrix and shared with the queue, so the
// two surfaces cannot drift into offering different edges for the same request.
// Nothing is re-derived here: a control that would 409 is not rendered, and a
// control the matrix allows is not hidden.
//
// The journey strip is orientation, not state. It is a reading of the status the
// server already sent — no stage is stored, computed by the backend or written
// back. Placement is deliberately NOT a stage: §20.5 rule 1 makes
// `requires_placement_test` a Program fact this screen may not read, so a strip
// that showed a placement step would be asserting a requirement it cannot know
// about. It is a card of its own instead, which is honest about being optional.
const JOURNEY: ReadonlyArray<string> = ['1 · Inquiry', '2 · Contact', '3 · Decision', '4 · Enrollment']

// Which stage each of the nine states has reached. DECLINED sits on Decision
// because declining *is* the decision; DEFERRED stays on Contact because §19.4
// keeps it reachable back to WAITING (OD-1 item 4) — a deferral is not an exit.
// CANCELLED is -1: cancellation is legal from every non-terminal state, so the
// record does not say how far the request had got, and the strip does not guess.
const JOURNEY_STAGE: Record<AdmissionStatusValue, number> = {
  NEW: 0,
  WAITING: 1,
  CONTACT_SCHEDULED: 1,
  CONTACTED: 1,
  DEFERRED: 1,
  CONFIRMED: 2,
  DECLINED: 2,
  ENROLLED: 3,
  CANCELLED: -1,
}

/** A stored `YYYY-MM-DD` shown in the operator's locale. Parsed at LOCAL
 *  midnight — `new Date('2026-09-01')` is UTC and prints the day before in any
 *  negative offset, which would make an on-time call look overdue. */
function localDate(day: string): string {
  const d = new Date(`${day}T00:00:00`)
  return Number.isNaN(d.getTime()) ? day : d.toLocaleDateString()
}

export default function AdmissionDetail() {
  const { admissionId } = useParams<{ admissionId: string }>()
  const { user } = useAuth()
  const canCancel = user?.permissions?.includes('admission.cancel') ?? false
  const canEnroll = user?.permissions?.includes('admission.enroll') ?? false
  const canNote = user?.permissions?.includes('admission.create') ?? false
  const canView = user?.permissions?.includes('admission.view') ?? false
  // ADR-033 §19.7 — the one new code the A1 acts may create. It gates
  // confirm/defer/decline AND the decision record: one authority, one code.
  const canDecide = user?.permissions?.includes('admission.decide') ?? false
  const canViewPrograms = user?.permissions?.includes('programs.view') ?? false
  const canViewLevels = user?.permissions?.includes('levels.view') ?? false
  // R-2.1: curricula are read only to connect a level to its program for the
  // label. Nothing on this screen chooses or shows a curriculum, and without the
  // code the level label simply loses that segment.
  //
  // The code is `curriculum.view` (singular): that is the only one
  // `seed_identity_roles.py` grants and the only one `/api/v1/curricula`
  // enforces. `curricula.view` is a shipped phrase with no shipped grant —
  // PA-01 recorded it as a permission-scope naming defect in AdmissionEnroll,
  // and gating on it here would mean this label never resolves for anybody.
  const canViewCurricula = user?.permissions?.includes('curriculum.view') ?? false
  // ACT-27 (ADR-037 §18.6/§18.9): resolving the guardian reference to a name is
  // a Students read, so it rides on students.view. No `guardians.*` code
  // exists, and none is introduced here.
  const canViewGuardians = user?.permissions?.includes('students.view') ?? false
  // ACT-13 — naming the enrollment is an Enrollment read. Without this code the
  // link still works (the route is permission-checked on arrival); only the
  // label degrades, so navigation is never withheld on a guess.
  const canViewEnrollments = user?.permissions?.includes('enrollments.view') ?? false
  const [admission, setAdmission] = useState<AdmissionRequest | null>(null)
  const [programMap, setProgramMap] = useState<Map<string, string>>(new Map())
  // ACT-24: the placement pickers need the levels themselves, not only their
  // labels — a recommended level is chosen from this list by a human, because
  // §20.6 forbids deriving one.
  const [levels, setLevels] = useState<LevelRef[]>([])
  // R-2.1: the level rows alone cannot label a level ("L1 · Level 1" names five
  // of them), so the program rows and the curricula that connect the two are
  // read as well and the label is composed from the chain. The `levelMap` of
  // pre-rendered `code · name` strings this screen used to keep is gone: a label
  // that needs three tables cannot be built one table at a time.
  const [programs, setPrograms] = useState<Program[]>([])
  const [curricula, setCurricula] = useState<Curriculum[]>([])
  // ACT-27: the referenced guardian, resolved for display only. The request
  // itself carries an id and nothing else (§18.6), so the name is fetched from
  // the owner rather than stored on the admission record.
  const [guardian, setGuardian] = useState<Guardian | null>(null)
  const [note, setNote] = useState('')
  // ACT-13 — the add-only history behind the "Add note" box. `null` means not
  // loaded yet, which is not the same as `[]`: an empty array is the honest
  // "nothing has been recorded", and the two must not render alike.
  const [notes, setNotes] = useState<AdmissionNote[] | null>(null)
  // ACT-13 — the enrollment this request ended at, resolved for its label only.
  // The screen must not print a uuid as the link text (P-06), and it has no
  // other way to name the row.
  const [enrollment, setEnrollment] = useState<Enrollment | null>(null)
  const [decisions, setDecisions] = useState<AdmissionManagementDecision[]>([])
  const [decision, setDecision] = useState<AdmissionManagementDecisionValue>('open_group')
  const [rationale, setRationale] = useState('')
  const [error, setError] = useState<string | null>(null)
  // ACT-25 (ADR-033 §20.7) — the refusal of a decision write is kept apart from
  // `error`, which replaces the whole screen with an ErrorState. A placement
  // gate is the one refusal the operator can act on *here*: the Placement card
  // is a few centimetres below, so blanking the page would take away the only
  // thing they need. It shows in the Lifecycle card instead, beside the button
  // that produced it. Admission V2 routes defer and decline through the same
  // slot — same card, same authority, and only one of the three can be in
  // flight at a time, so the card never shows two competing explanations.
  const [decisionError, setDecisionError] = useState<string | null>(null)
  // The reception writes get their own slot in their own card, for the same
  // reason: a 409 on "record the call" is answered by scheduling the next one,
  // which is the form directly above the message. Every handler clears both
  // slots, so at most one refusal is on screen at any time.
  const [pipelineError, setPipelineError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  // ACT-17/18 — the two append-only logs, each on its own route. `null` means
  // "not loaded", which is not `[]`: an empty log is the honest "nothing has
  // happened yet", and a failed read must not be dressed up as one.
  const [history, setHistory] = useState<AdmissionStatusHistoryEntry[] | null>(null)
  const [attempts, setAttempts] = useState<AdmissionContactAttempt[] | null>(null)
  // ACT-19 — the scheduling form. The date is required by the route (§19.4: "a
  // scheduled date is required"), so the button stays disabled until it is set
  // rather than sending a body the server will reject.
  const [scheduleDate, setScheduleDate] = useState('')
  const [scheduleNotes, setScheduleNotes] = useState('')
  // ACT-18 — recording what happened. `result` is required FREE TEXT: §19.7
  // ratified no vocabulary of outcomes, so this is an input and never a select.
  // A dropdown here would be a business rule nobody wrote.
  const [contactResult, setContactResult] = useState('')
  const [contactNotes, setContactNotes] = useState('')
  const [contactNext, setContactNext] = useState('')
  // The optional reason on a §19.4 transition. It belongs to the transition
  // being made — it is never an edit of an earlier row (§19.5).
  const [transitionReason, setTransitionReason] = useState('')
  const today = useMemo(() => localDayKey(), [])

  const load = async () => {
    if (!admissionId) return
    setError(null)
    const r = await api.getAdmission(admissionId)
    if (!r.ok || !r.data) {
      setError(loadFailureText(r.status, r.error, 'this admission request'))
      return
    }
    setAdmission(r.data)
  }

  // The decision record is read separately from the request, because it is a
  // separate append-only table and not a field on the aggregate. Guarded with
  // Array.isArray so a principal without admission.view (or a stub response)
  // cannot put a non-array into the list.
  const loadDecisions = async () => {
    if (!admissionId || !canView) return
    const r = await api.listAdmissionManagementDecisions(admissionId)
    if (r.ok && Array.isArray(r.data)) setDecisions(r.data)
  }

  // ACT-13 — the note history (ACT-06's read half). Read separately from the
  // request for the same reason the decisions are: it is its own append-only
  // table, not a field on the aggregate. A failed read leaves `notes` at null
  // so the card says the history could not be loaded, rather than claiming an
  // empty history — silence and emptiness are different facts.
  const loadNotes = async () => {
    if (!admissionId || !canView) return
    const r = await api.listAdmissionNotes(admissionId)
    if (r.ok && Array.isArray(r.data)) setNotes(r.data)
  }

  // ACT-17 — the permanent transition log. Read, never written: the rows are
  // produced inside the same unit of work as the transitions above, so a status
  // shown on the request and the last row here cannot disagree. Same
  // Array.isArray guard as the other two logs, and the same meaning for a
  // failure: `null`, which the card reports as unread rather than as empty.
  const loadHistory = async () => {
    if (!admissionId || !canView) return
    const r = await api.listAdmissionStatusHistory(admissionId)
    if (r.ok && Array.isArray(r.data)) setHistory(r.data)
  }

  // ACT-18 — the BR-105/109 contact log. Separate from the note history: notes
  // are free commentary on /notes, attempts are the calls themselves and carry
  // the follow-up date the request projects.
  const loadAttempts = async () => {
    if (!admissionId || !canView) return
    const r = await api.listAdmissionContactAttempts(admissionId)
    if (r.ok && Array.isArray(r.data)) setAttempts(r.data)
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [admissionId])

  useEffect(() => {
    void loadHistory()
    void loadAttempts()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [admissionId, canView])

  useEffect(() => {
    void loadDecisions()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [admissionId, canView])

  useEffect(() => {
    void loadNotes()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [admissionId, canView])

  // P-06 (ACT-02): resolve program/level names where permitted; otherwise an
  // honest placeholder — never a raw UUID as a primary label.
  const codeName = (code?: string | null, name?: string | null) => [code, name].filter(Boolean).join(' · ')
  useEffect(() => {
    if (!canViewPrograms) return
    void api.get<Program[]>('/api/v1/programs').then((r) => {
      if (r.ok && Array.isArray(r.data)) {
        setPrograms(r.data)
        setProgramMap(new Map(r.data.map((pr) => [pr.id, codeName(pr.code, pr.name)])))
      }
    })
  }, [canViewPrograms])
  useEffect(() => {
    if (!canViewCurricula) return
    void api.get<Curriculum[]>('/api/v1/curricula').then((r) => {
      if (r.ok && Array.isArray(r.data)) setCurricula(r.data)
    })
  }, [canViewCurricula])
  useEffect(() => {
    if (!canViewLevels) return
    void api.get<LevelRef[]>('/api/v1/levels').then((r) => {
      if (r.ok && Array.isArray(r.data)) setLevels(r.data)
    })
  }, [canViewLevels])

  // R-2.1 — the one level label on this screen. Degrades a segment at a time: no
  // `curriculum.view` leaves the level's own name, no `levels.view` leaves the
  // honest placeholder, and neither ever prints a uuid.
  const levelContext = useMemo(() => buildLevelContext(curricula, programs), [curricula, programs])
  const levelLabel = (id?: string | null) => {
    const level = id ? levels.find((l) => l.id === id) : undefined
    if (level) return levelContext.optionLabel(level)
    return canViewLevels ? '—' : `— ${permissionRequiredNote('levels.view')}`
  }

  // ACT-27 — resolve the reference to a name (P-06: never show a uuid as a
  // label). One read of the owner's endpoint, and only when there is something
  // to resolve: no reference means no request, and a failed read leaves the
  // reference shown as present-but-unresolved rather than inventing a name.
  useEffect(() => {
    const id = admission?.guardian_id
    if (!id || !canViewGuardians) {
      setGuardian(null)
      return
    }
    void api.get<Guardian>(`/api/v1/guardians/${id}`).then((r) => {
      setGuardian(r.ok && r.data && typeof r.data.id === 'string' ? r.data : null)
    })
  }, [admission?.guardian_id, canViewGuardians])

  // ACT-13 — resolve the enrollment reference to something a human can read.
  // Same shape as the guardian resolve above: one read of the owner's endpoint,
  // only when there is a reference, and a failure leaves the link present with
  // a generic label rather than inventing an enrollment number.
  useEffect(() => {
    const id = admission?.enrollment_id
    if (!id || !canViewEnrollments) {
      setEnrollment(null)
      return
    }
    void api.get<Enrollment>(`/api/v1/enrollments/${id}`).then((r) => {
      setEnrollment(r.ok && r.data && typeof r.data.id === 'string' ? r.data : null)
    })
  }, [admission?.enrollment_id, canViewEnrollments])

  // Every §19.4 transition refreshes the same two things and reports failure
  // into the same slot, so one helper carries all of them. What differs per
  // button is only the route, the permission that gates it and the sentence it
  // reports — never how much of the record is re-read. `reason` is sent when the
  // operator wrote one and omitted when they did not; nothing defaults it.
  const runTransition = async (
    call: () => Promise<ApiResult<AdmissionRequest>>,
    done: string,
    // REPAIR-04 — was a fallback sentence for the message-less case. It is now
    // the name of the act, in the operator's words, so the refusal can be framed
    // by category: a lost connection, a refusal from the current state and a
    // missing value are three different sentences, and the server's own reason
    // is carried after the house one rather than standing alone.
    action: string,
    slot: (message: string) => void,
  ) => {
    setBusy(true); setError(null); setDecisionError(null); setPipelineError(null); setNotice(null)
    const r = await call()
    setBusy(false)
    if (!r.ok || !r.data) { slot(failureText(r.status, r.error, action)); return }
    setTransitionReason('')
    setNotice(done)
    // The status-history row was written inside the same unit of work as the
    // transition, so both are re-read rather than one being assumed.
    await Promise.all([load(), loadHistory()])
  }

  const reasonBody = () => {
    const reason = transitionReason.trim()
    return reason ? { reason } : {}
  }

  const cancel = async () => {
    if (!admissionId) return
    if (!window.confirm('Cancel this admission? This closes the record permanently.')) return
    setBusy(true); setError(null); setDecisionError(null); setPipelineError(null); setNotice(null)
    const r = await api.cancelAdmission(admissionId)
    setBusy(false)
    if (!r.ok || !r.data) { setError(failureText(r.status, r.error, 'cancelling this request')); return }
    setNotice('Admission cancelled')
    await Promise.all([load(), loadHistory()])
  }

  // ACT-22 — Confirm, the one §19.4 transition this screen exposes: it is the
  // only source state the enrollment request accepts.
  //
  // ACT-25 (ADR-033 §20.7) — confirmation may now be refused because the
  // program requires a placement test that has not been completed. The button
  // is NOT pre-emptively disabled: whether the gate fires depends on
  // `programs.requires_placement_test`, which the Program BC owns and this
  // screen cannot read without `programs.view` (§20.5 rule 1). A UI that
  // guessed would either hide a legal action or promise an illegal one, so the
  // request is made and the server's own explanation is shown verbatim — it
  // names the missing placement, which is exactly what a UI cannot derive.
  const confirmRequest = async () => {
    if (!admissionId) return
    await runTransition(
      () => api.confirmAdmissionRequest(admissionId),
      'Admission confirmed — it can now be enrolled',
      'confirming this request',
      setDecisionError,
    )
  }

  // ACT-17 — DEFERRED is **not** terminal (OD-1 item 4): the applicant stays in
  // history and comes back through the follow-up queue, which is why the copy
  // says "later" and not "closed" and why no confirmation dialog stands in front
  // of it. `admission.decide`.
  const deferRequest = async () => {
    if (!admissionId) return
    await runTransition(
      () => api.deferAdmissionRequest(admissionId, reasonBody()),
      'Admission deferred — queue it for follow-up when the family is ready',
      'deferring this request',
      setDecisionError,
    )
  }

  // ACT-17 — DECLINED is terminal and §19.4 has no reopen edge, so this is the
  // one decision the screen confirms first. The dialog says what "no reopen"
  // means in the operator's terms rather than quoting the rule.
  const declineRequest = async () => {
    if (!admissionId) return
    if (!window.confirm(
      'Decline this admission? Declining closes the request permanently — it cannot be '
      + 'reopened, and a family who comes back later is a new request.',
    )) return
    await runTransition(
      () => api.declineAdmissionRequest(admissionId, reasonBody()),
      'Admission declined (final)',
      'declining this request',
      setDecisionError,
    )
  }

  // ACT-17/19 — WAITING, "we will call them back". A reception write
  // (`admission.create`), so its refusal goes to the reception slot. BR-107: a
  // request may stay in WAITING indefinitely, and nothing here expires it.
  const queueForFollowUp = async () => {
    if (!admissionId) return
    await runTransition(
      () => api.queueAdmissionForFollowUp(admissionId, reasonBody()),
      'Added to the follow-up queue',
      'adding this request to the follow-up queue',
      setPipelineError,
    )
  }

  // ACT-29 — the enrollment handoff moved to its own screen. It used to be a
  // one-click `requestAdmissionEnrollment` behind a `window.confirm`, which was
  // honest about what it did but gave the desk nowhere to see the student, the
  // guardian, the academic path, the placement reading or a compatible group
  // before a final, irreversible act — and nowhere to pick the group up
  // afterwards (E-5 creates the enrollment without one). The CTA below therefore
  // opens `/admissions/:id/enroll`, which shows all of that and then posts the
  // very same request. No second way to enrol exists: one act, one place.

  // ACT-19 — CONTACT_SCHEDULED. The attempt and the projected follow-up date are
  // written in one unit of work by the server (§19.5), so the reply is the
  // attempt and the request has to be re-read to see the new status and date:
  // the screen never patches either locally.
  const scheduleContact = async () => {
    if (!admissionId) return
    if (!scheduleDate) { setPipelineError('A date is required to schedule a call.'); return }
    setBusy(true); setError(null); setDecisionError(null); setPipelineError(null); setNotice(null)
    const r = await api.scheduleAdmissionContact(admissionId, {
      next_follow_up_date: scheduleDate,
      notes: scheduleNotes.trim() ? scheduleNotes.trim() : null,
    })
    setBusy(false)
    if (!r.ok || !r.data) { setPipelineError(failureText(r.status, r.error, 'scheduling the call')); return }
    setScheduleDate(''); setScheduleNotes('')
    setNotice('Call scheduled — the follow-up date on the request now points at it')
    await Promise.all([load(), loadHistory(), loadAttempts()])
  }

  // ACT-18 — CONTACTED. `result` is required free text and there is no self-edge:
  // recording twice in a row is a 409, which is why the form disappears from
  // CONTACTED and the desk schedules the next call instead (BR-109's cycle).
  // Leaving the next date empty is meaningful — it clears the follow-up on the
  // request, because a concluded conversation needs no further call.
  const recordContact = async () => {
    if (!admissionId) return
    if (!contactResult.trim()) { setPipelineError('Say what happened on the call before recording it.'); return }
    setBusy(true); setError(null); setDecisionError(null); setPipelineError(null); setNotice(null)
    const r = await api.recordAdmissionContact(admissionId, {
      result: contactResult.trim(),
      notes: contactNotes.trim() ? contactNotes.trim() : null,
      next_follow_up_date: contactNext ? contactNext : null,
    })
    setBusy(false)
    if (!r.ok || !r.data) { setPipelineError(failureText(r.status, r.error, 'recording the call')); return }
    setContactResult(''); setContactNotes(''); setContactNext('')
    setNotice(contactNext ? 'Call recorded, and the next one is scheduled' : 'Call recorded')
    await Promise.all([load(), loadHistory(), loadAttempts()])
  }

  const addNote = async () => {
    if (!admissionId) return
    if (!note.trim()) { setError('Note cannot be empty.'); return }
    setBusy(true); setError(null); setNotice(null)
    const r = await api.addAdmissionNote(admissionId, note.trim())
    setBusy(false)
    if (!r.ok || !r.data) { setError(failureText(r.status, r.error, 'adding the note')); return }
    setNote(''); setNotice('Note added')
    // ACT-13 — re-read rather than push the response onto the list: the server
    // owns the ordering, and an add-only history is only trustworthy if what is
    // shown came back from the table.
    await loadNotes()
  }

  // ACT-21 — record the decision, nothing more. No confirm dialog: unlike
  // cancel and enroll there is nothing irreversible to warn about, because the
  // POST has no side effect and a changed mind is simply another row.
  const recordDecision = async () => {
    if (!admissionId) return
    setBusy(true); setError(null); setNotice(null)
    const r = await api.recordAdmissionManagementDecision(admissionId, {
      decision,
      rationale: rationale.trim() ? rationale.trim() : null,
    })
    setBusy(false)
    if (!r.ok || !r.data) { setError(failureText(r.status, r.error, 'recording the decision')); return }
    setRationale('')
    setNotice('Decision recorded — nothing was executed')
    await loadDecisions()
  }

  if (error) return <ErrorState message={error} />
  if (!admission) return <LoadingState label="Loading admission…" />

  // Everything below is derived from the record the server sent — no second
  // read, no write, and no status inferred from anything but `admission.status`.
  const status = admission.status
  const terminal = isTerminalAdmission(status)
  const stage = JOURNEY_STAGE[status] ?? -1
  const bucket = admissionFollowUpBucket(admission, today)
  const late = daysOverdue(admission, today)
  // One helper, six answers, all read off the shared §19.4 tables. The
  // permission and the source state are ANDed, never substituted for each other:
  // a state check is not authorization, and a permission is not a legal edge.
  const allow = (states: readonly AdmissionStatusValue[]) => states.includes(status)
  const mayConfirm = canDecide && allow(CONFIRM_SOURCE_STATES)
  const mayDefer = canDecide && allow(DEFER_SOURCE_STATES)
  const mayDecline = canDecide && allow(DECLINE_SOURCE_STATES)
  const maySchedule = canNote && allow(SCHEDULE_CONTACT_SOURCE_STATES)
  const mayRecord = canNote && allow(RECORD_CONTACT_SOURCE_STATES)
  const mayQueue = canNote && allow(QUEUE_SOURCE_STATES)
  // REPAIR-04 — why enrolling is or is not available, from the same tables. The
  // claims are passed so the wording never names a control this role lacks;
  // only `why` is rendered here, because the controls it would point at are on
  // this very card a few lines up.
  const enrollGuidance = admissionEnrollmentGuidance(status, { canDecide, canNote })

  // ACT-01 (OWNER DECISION 3) — what this request still owes before it can
  // produce a student, in the operator's words. The list is the server's own
  // derivation, read here and never recomputed: a screen that worked it out
  // locally would be free to work it out in the direction that invents a value.
  // The tokens `gender` and `guardian_relationship` are the API's and are not
  // printed.
  const missingIntake = admission.missing_intake_data ?? []
  const missingIntakeWords = [
    missingIntake.includes('gender') ? 'the applicant’s gender' : '',
    missingIntake.includes('guardian_relationship') ? 'the guardian’s relationship to the applicant' : '',
  ].filter(Boolean).join(' and ')
  // Whether confirming this request would create a student. Mirrors the
  // backend's own `_materializes_student` gate — a confirmation with no gender
  // captured materializes nothing and leaves the request CONFIRMED — so the
  // operator is told BEFORE pressing Confirm rather than surprised after it.
  const confirmWillNotCreateStudent =
    !admission.student_id && missingIntake.includes('gender')

  return (
    <div>
      {/* ACT-13 — Latin primary, Arabic secondary, following StudentAccounts:
          the Latin pair is the heading and the Arabic pair sits beneath it in
          its own RTL block, now the header's `meta` row. Rendered only when at
          least one Arabic value exists, so a Latin-only request shows no empty
          second line. Nothing here falls back to the Latin name (P-07).
          The trail's last crumb is "Request" and NOT the applicant's name: the
          name is the <h1>, and repeating it above would print it twice. */}
      <PageHeader
        breadcrumb={[{ label: 'Admissions', to: '/admissions' }, { label: 'Request' }]}
        title={`${admission.first_name} ${admission.last_name}`}
        subtitle="One request, from the first enquiry to the enrollment it hands off. Every control below is offered only from the states the pipeline allows."
        meta={
          admission.first_name_ar || admission.last_name_ar ? (
            <div dir="rtl" lang="ar" className="text-muted" data-testid="admission-name-ar">
              {[admission.first_name_ar, admission.last_name_ar].filter(Boolean).join(' ')}
            </div>
          ) : undefined
        }
      />
      {notice ? <div className="alert alert-success">{notice}</div> : null}
      {/* Where the request has got to, and the one thing to do next. Both are
          readings of the status; neither is stored, and neither promises a
          capability the matrix withholds — the next step for a NEW request says
          "schedule or queue" because §19.4 gives NEW no edge to CONTACTED. */}
      <div className="card journey-card">
        <nav
          aria-label="Admission progress"
          data-testid="admission-journey"
          className="journey-strip"
        >
          {JOURNEY.map((label, i) => (
            <span
              key={label}
              className={`badge ${stage >= i ? 'badge-success' : 'badge-neutral'}`}
              aria-current={stage === i ? 'step' : undefined}
            >
              {label}
            </span>
          ))}
        </nav>
        <p className="text-muted journey-next">
          {terminal
            ? 'This request is closed. It cannot be reopened — a family who comes back is a new request.'
            : `Next step: ${admissionNextStep(admission, today)}`}
        </p>
      </div>
      <div className="card" style={{ marginTop: 16 }}>
        <h3>Request record</h3>
        <div className="detail-grid">
          <DetailItem label="Status" value={<StatusBadge status={admission.status} />} />
          <DetailItem label="Program" value={programMap.get(admission.program_id) ?? (canViewPrograms ? '—' : `— ${permissionRequiredNote('programs.view')}`)} />
          <DetailItem label="Level" value={levelLabel(admission.level_id)} />
          <DetailItem label="Email" value={admission.email} />
          <DetailItem label="Phone" value={admission.phone} />
          <DetailItem label="Guardian" value={admission.guardian_name} />
          <DetailItem label="Guardian phone" value={admission.guardian_phone} />
          {/* ACT-27 — the guardian *record* this request points at, shown
              beside the free-text fields and never instead of them: the two are
              independent facts, and neither is derived from the other (§18.6).
              A name, never the id (P-06). */}
          <DetailItem
            label="Guardian record"
            value={
              admission.guardian_id
                ? guardian
                  ? [guardian.full_name, guardian.phone].filter(Boolean).join(' · ')
                  : canViewGuardians
                    ? 'Linked'
                    : `Linked — ${permissionRequiredNote('students.view')}`
                : 'None linked'
            }
          />
          {/* ACT-01 — the two intake answers Admission now owns, shown as the
              facts they are. Both are words, never tokens, and neither has a
              placeholder standing in for an answer: where one is absent the
              card says it is absent and why that matters, because a bare dash
              is how an operator comes to believe the system filled it in. */}
          <DetailItem
            label="Gender"
            value={
              admission.gender
                ? GENDER_LABELS[admission.gender] ?? admission.gender
                : admission.student_id
                  ? <span className="text-muted">Not captured on this request — the student record holds it</span>
                  : <span className="text-muted">Not captured — required to create the student</span>
            }
          />
          <DetailItem
            label="Guardian relationship"
            value={
              !admission.guardian_id
                ? <span className="text-muted">No guardian is linked</span>
                : admission.guardian_relationship
                  ? GUARDIAN_RELATIONSHIP_LABELS[admission.guardian_relationship] ?? admission.guardian_relationship
                  : <span className="text-muted">Not captured — required to link the guardian</span>
            }
          />
          <DetailItem label="Created" value={admission.created_at ? new Date(admission.created_at).toLocaleString() : '—'} />
          {/* ACT-19 — the follow-up date the request carries, which is a stored
              projection of the latest contact attempt and not a field anyone
              types here. The words beside it are arithmetic against today, not a
              rule: nothing expires a request and nothing auto-defers it, so a
              date in the past means "you have not called them yet". */}
          <DetailItem
            label="Follow-up"
            value={
              admission.next_follow_up_date
                ? `${localDate(admission.next_follow_up_date)}${
                    bucket === 'OVERDUE'
                      ? ` · overdue by ${late} day${late === 1 ? '' : 's'}`
                      : bucket === 'DUE_TODAY'
                        ? ' · due today'
                        : ''
                  }`
                : 'Not scheduled'
            }
          />
          <DetailItem
            label="Student"
            value={
              admission.student_id
                ? <Link to={`/students/${admission.student_id}`}>View student</Link>
                : 'Not on this request yet'
            }
          />
          {/* ACT-05 forward traceability, populated by the ACT-22 handoff and
              surfaced by ACT-13: the enrollment this request ended at, absent
              until ENROLLED. The link is *forward* — it carries the id, so the
              Enrollments screen opens on this one row instead of the whole
              list, which is what "view the enrollment" has to mean when there
              is no enrollment detail route. The label is the enrollment number
              where it can be read, never the uuid (P-06); no reference means no
              link at all, so there is nothing dead to click. */}
          <DetailItem
            label="Enrollment"
            value={
              admission.enrollment_id ? (
                <Link to={`/enrollments?enrollment_id=${encodeURIComponent(admission.enrollment_id)}`}>
                  {enrollment?.enrollment_number
                    ? `View enrollment ${enrollment.enrollment_number}`
                    : canViewEnrollments
                      ? 'View enrollment'
                      : `View enrollment — ${permissionRequiredNote('enrollments.view', 'number')}`}
                </Link>
              ) : (
                'Not enrolled yet'
              )
            }
          />
        </div>
      </div>
      {/* -------------------------------------------------------------------
          ACT-01 (OWNER DECISION 3) — the request that owes its intake data,
          named on the page where the request lives.

          Requests CONFIRMED before ACT-01 required a gender and a guardian
          relationship are still CONFIRMED: nothing was backfilled, nothing was
          inferred and no default was written into them. What this card does is
          the second half of that ruling — *"the UI/API must clearly identify
          which required information is missing"* — and it says it in the
          operator's words, with the reason attached, because an operator told
          only that something is missing is an operator about to invent it.

          It points at ONE place to supply the data: the enrollment card, which
          posts to this admission and produces the student from it. There is no
          second form here and no bulk action anywhere — a route that completed
          many requests at once would be the backfill this decision forbids. */}
      {missingIntakeWords ? (
        <div className="card" style={{ marginTop: 16 }} data-testid="missing-intake-notice">
          <h3>Student intake incomplete</h3>
          <p className="text-muted" role="note">
            {admission.status === 'CONFIRMED'
              ? `This admission was confirmed before ${missingIntakeWords} was required, so it is still needed. It has not been filled in on your behalf and nothing on this record has been changed: it is confirmed exactly as it was.`
              : `This request still needs ${missingIntakeWords}. Confirming it will record the decision but will not create a student until that is supplied — nothing is assumed in the meantime.`}
          </p>
          {admission.status === 'CONFIRMED' && !admission.student_id ? (
            <div className="toolbar">
              {canEnroll ? (
                <Link className="btn btn-primary" to={`/admissions/${admissionId}/enroll`}>
                  Supply it and create the student
                </Link>
              ) : null}
              <span className="text-muted text-sm">
                {canEnroll
                  ? 'Opens the enrollment card, which asks for exactly what is missing and creates one student from this admission — never a second registration form, and never a search through every student on file.'
                  : `${permissionDenied('admission.enroll')} The enrollment card is where this is supplied.`}
              </span>
            </div>
          ) : null}
        </div>
      ) : null}
      {/* ACT-18/19 — the reception desk's own card: the calls, and the date the
          next one is due. Everything in it is `admission.create`, and every
          control is state-gated, so the operator is never shown a form whose POST
          would 409. Absent entirely for a closed request, where no attempt can
          legally be appended. */}
      {canNote && !terminal ? (
        <section className="card" style={{ marginTop: 16 }} aria-label="Contact and follow-up">
          <h3>Contact &amp; follow-up</h3>
          <p className="text-muted" style={{ marginTop: 0 }}>
            {admission.next_follow_up_date
              ? bucket === 'OVERDUE'
                ? `The follow-up was due ${localDate(admission.next_follow_up_date)} — ${late} day${late === 1 ? '' : 's'} ago. Nothing expired: the request is still open and still waiting for the call.`
                : bucket === 'DUE_TODAY'
                  ? `The follow-up is due today, ${localDate(admission.next_follow_up_date)}.`
                  : `The next call is scheduled for ${localDate(admission.next_follow_up_date)}.`
              : 'No follow-up date is set on this request. Schedule a call, or add it to the queue, so it does not go quiet.'}
          </p>
          {pipelineError ? (
            <div className="alert alert-error" role="alert" style={{ marginBottom: 8 }}>{pipelineError}</div>
          ) : null}
          {maySchedule ? (
            <div className="form-block">
              <h4 className="form-group-title">Plan the next call</h4>
              <div className="detail-grid">
                <div className="field">
                  <label className="label" htmlFor="contact-date">Call date (required)</label>
                  <input
                    id="contact-date"
                    className="input"
                    type="date"
                    value={scheduleDate}
                    onChange={(e) => setScheduleDate(e.target.value)}
                  />
                </div>
                <div className="field">
                  <label className="label" htmlFor="contact-plan">What this call is for (optional)</label>
                  <input
                    id="contact-plan"
                    className="input"
                    value={scheduleNotes}
                    onChange={(e) => setScheduleNotes(e.target.value)}
                  />
                </div>
              </div>
              <div className="form-actions">
                <button className="btn btn-secondary" disabled={busy || !scheduleDate} onClick={scheduleContact}>
                  Schedule call
                </button>
              </div>
            </div>
          ) : null}
          {mayRecord ? (
            <div className="form-block">
              <h4 className="form-group-title">Log a call that happened</h4>
              <div className="detail-grid">
                <div className="field grid-span-all">
                  <label className="label" htmlFor="contact-result">What happened (required)</label>
                  {/* Free text, and an input rather than a select on purpose:
                      §19.7 ratified no vocabulary of contact results, so a dropdown
                      of outcomes here would invent the business rule it looks like
                      it is reading. */}
                  <input
                    id="contact-result"
                    className="input"
                    value={contactResult}
                    onChange={(e) => setContactResult(e.target.value)}
                    placeholder="e.g. spoke to the mother, wants to visit on Saturday"
                  />
                </div>
                <div className="field">
                  <label className="label" htmlFor="contact-notes">Notes (optional)</label>
                  <input
                    id="contact-notes"
                    className="input"
                    value={contactNotes}
                    onChange={(e) => setContactNotes(e.target.value)}
                  />
                </div>
                <div className="field">
                  <label className="label" htmlFor="contact-next">Next call date (optional)</label>
                  <input
                    id="contact-next"
                    className="input"
                    type="date"
                    value={contactNext}
                    onChange={(e) => setContactNext(e.target.value)}
                  />
                  <span className="text-muted field-hint">
                    Leave it empty if the conversation is concluded — the follow-up on the request
                    is then cleared rather than carried over.
                  </span>
                </div>
              </div>
              <div className="form-actions">
                <button className="btn btn-secondary" disabled={busy || !contactResult.trim()} onClick={recordContact}>
                  Record call
                </button>
              </div>
            </div>
          ) : null}
          {/* WAITING — "we will call them back", with no date yet. This is also
              the only way back from a deferral, which is why a DEFERRED request
              shows it (OD-1 item 4). BR-107: a request may wait indefinitely. */}
          {mayQueue ? (
            <div className="form-block">
              <h4 className="form-group-title">Queue without a date</h4>
              <p className="text-muted text-sm" style={{ margin: '0 0 8px' }}>
                Marks the family as waiting for a call, without committing to a date. Nothing
                expires a waiting request.
              </p>
              <button className="btn btn-secondary" disabled={busy} onClick={queueForFollowUp}>
                Queue for follow-up
              </button>
            </div>
          ) : null}
          {/* CONFIRMED is the one open state with no reception write available:
              §19.4 leaves it only ENROLLED and CANCELLED, so no further attempt
              can be appended. Said plainly, because an empty card reads as a bug. */}
          {!maySchedule && !mayRecord && !mayQueue ? (
            <p className="text-muted" role="note">
              Nothing further can be recorded against this request at the desk. A confirmed
              request moves on to enrolment.
            </p>
          ) : null}
        </section>
      ) : null}
      {/* ACT-18 (BR-105/109) — the calls themselves, oldest first, in the order
          the server gave them. A list and not a table on purpose: this is a
          history to read, and each entry carries a different amount of fact —
          a planned call has no outcome yet, and pretending otherwise with an
          empty cell would read as a missing value rather than a future call. */}
      {canView ? (
        <section className="card" style={{ marginTop: 16 }} aria-label="Contact history">
          <h3>Contact history</h3>
          {attempts === null ? (
            <p className="text-muted">The contact history could not be loaded.</p>
          ) : attempts.length === 0 ? (
            <p className="text-muted">No call has been planned or recorded for this request yet.</p>
          ) : (
            <ul style={{ margin: 0, paddingLeft: 18 }}>
              {attempts.map((a) => (
                <li key={a.id} style={{ marginBottom: 10 }}>
                  <div>
                    <strong>{a.attempted_at ? new Date(a.attempted_at).toLocaleString() : '—'}</strong>
                    {a.result ? ' · recorded call' : ' · planned call'}
                  </div>
                  <div>{a.result ?? 'The outcome has not been recorded yet.'}</div>
                  {a.notes ? <div className="text-muted">{a.notes}</div> : null}
                  <div className="text-muted">
                    {a.attempted_by ? `Handled by ${a.attempted_by}` : 'Responsible user not recorded'}
                    {a.next_follow_up_date
                      ? ` · next call ${localDate(a.next_follow_up_date)}`
                      : ' · no next call set'}
                  </div>
                </li>
              ))}
            </ul>
          )}
          <p className="text-muted" style={{ margin: '8px 0 0' }}>
            Append-only: a call is never edited or removed. A correction is the next entry, and
            the newest one is at the bottom.
          </p>
        </section>
      ) : null}
      {terminal ? null : (
        <div className="card" style={{ marginTop: 16 }}>
          <h3>Lifecycle</h3>
          {/* The three decision edges, each offered only from its own source
              states and all three behind `admission.decide`. Confirm first
              because it is the one the desk is usually waiting for; Decline last
              because it is the only one of the three that cannot be undone.
              One row, so the cluster reads as one choice — and the row itself is
              absent when the state offers none of the three, rather than
              standing empty (`.toolbar` carries a bottom margin). */}
          {mayConfirm || mayDefer || mayDecline ? (
            <div className="toolbar">
              {mayConfirm ? (
                <button className="btn btn-primary" disabled={busy} onClick={confirmRequest}>Confirm</button>
              ) : null}
              {mayDefer ? (
                <button className="btn btn-secondary" disabled={busy} onClick={deferRequest}>Defer</button>
              ) : null}
              {mayDecline ? (
                <button className="btn btn-danger" disabled={busy} onClick={declineRequest}>Decline</button>
              ) : null}
            </div>
          ) : null}
          {/* ACT-01 — said BEFORE the click, because confirming is the step the
              desk expects to produce the student and this one will not. The
              backend skips materialization rather than refusing (OWNER DECISION
              3: the request reaches CONFIRMED and the operator completes it
              later), so silence here would read as a bug afterwards. The
              button stays enabled: confirming is still a legal and useful act,
              it simply does not create a student yet. */}
          {mayConfirm && confirmWillNotCreateStudent ? (
            <p className="text-muted" role="note" data-testid="confirm-creates-no-student">
              Confirming records the decision but will not create a student yet —{' '}
              {missingIntakeWords} has not been captured, and nothing is assumed in its place.
              The student is created from the enrollment card once the request is confirmed.
            </p>
          ) : null}
          {/* One optional reason, shared by the two decisions that take one.
              §19.5 attaches it to the transition being made, so it is not an
              edit of anything already recorded — and it is not sent at all when
              left blank, rather than being stored as an empty string. */}
          {mayDefer || mayDecline ? (
            <div className="field" style={{ marginTop: 8 }}>
              <label className="label" htmlFor="transition-reason">Reason (optional)</label>
              <input
                id="transition-reason"
                className="input"
                value={transitionReason}
                onChange={(e) => setTransitionReason(e.target.value)}
                placeholder="Why the request is being deferred or declined"
              />
            </div>
          ) : null}
          {canDecide && !mayConfirm && !mayDefer && !mayDecline ? (
            <p className="text-muted" role="note">
              A confirmed request has only two ways on: enrol it, or cancel it. Deferring and
              declining are no longer available.
            </p>
          ) : null}
          {/* ACT-25 (ADR-033 §20.7) — why approval is unavailable, in the
              server's words. The refusal message names the missing placement,
              so it is shown as it came rather than replaced by a house
              sentence. The line beneath it says where to act, and appears only
              for a placement refusal: a §19.4 conflict is a different problem
              and pointing at the Placement card would be a wrong answer.
              Nothing here recomputes the gate. */}
          {decisionError ? (
            <div className="alert alert-error" role="alert" style={{ marginTop: 8 }}>
              <p style={{ margin: 0 }}>{decisionError}</p>
              {/placement/i.test(decisionError) ? (
                <p className="text-muted" style={{ margin: '4px 0 0' }}>
                  Placement is recorded in the Placement card below — schedule the test, then
                  record its result. Confirmation becomes available once a result exists.
                </p>
              ) : null}
            </div>
          ) : null}
          {canEnroll && admission.status === 'CONFIRMED' ? (
            <div className="toolbar">
              <Link className="btn btn-primary" to={`/admissions/${admissionId}/enroll`}>
                Create Enrollment
              </Link>
              <span className="text-muted text-sm">
                {missingIntakeWords
                  ? `Opens the enrollment card, which asks for ${missingIntakeWords} and creates the student from this admission before enrolling it. The guardian, academic path, placement and the compatible groups are already there, so nothing else is typed twice.`
                  : 'Opens the enrollment card: the student, guardian, academic path, placement and the compatible groups are already there, so nothing is typed twice.'}
              </span>
            </div>
          ) : null}
          {canEnroll && admission.status !== 'CONFIRMED' ? (
            /* REPAIR-04 — this line used to read "Enrolling becomes available
               once the request is confirmed (ADR-033 §19.4)" for every
               non-confirmed state. Two of the states it renders for cannot be
               confirmed at all — a scheduled call has to be logged first, and a
               deferred request has to come back through the queue — so the
               sentence was untrue for them, and the citation was never the
               desk's business. The reason now comes from the same source-state
               tables that decide which buttons are above. */
            <p className="text-muted" role="note">
              {enrollGuidance.why}
            </p>
          ) : null}
          {/* Cancellation is legal from every non-terminal state, so it is the
              one control here that is not state-gated — and it is the only one
              that cannot be undone. Set below a rule, apart from the decisions
              above it, so it is never the button reached for by momentum. */}
          {canCancel ? (
            <div className="form-actions">
              <button className="btn btn-secondary" disabled={busy} onClick={cancel}>Cancel admission</button>
            </div>
          ) : null}
        </div>
      )}
      {/* ACT-24 (ADR-033 §20.6) — placement sits between the lifecycle controls
          and the management decision, in its own card for the same reason the
          decision record does: recording a placement result executes nothing, so
          it must not read as a step in the pipeline above it. */}
      {admissionId ? (
        <PlacementPanel
          admissionId={admissionId}
          levels={levels}
          canViewLevels={canViewLevels}
          curricula={curricula}
          programs={programs}
        />
      ) : null}
      {canDecide ? (
        <div className="card" style={{ marginTop: 16 }}>
          <h3>Management decision</h3>
          <p className="text-muted" role="note">
            Recording a decision does not carry it out: no group is opened, no enrollment
            is written and the request&apos;s status does not change. Reject does not decline
            the request and Delay does not defer it.
          </p>
          <div className="detail-grid">
            <div className="field">
              <label className="label" htmlFor="decision">Decision</label>
              <select
                id="decision"
                className="select"
                value={decision}
                onChange={(e) => setDecision(e.target.value as AdmissionManagementDecisionValue)}
              >
                {DECISION_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>{o.label}</option>
                ))}
              </select>
            </div>
            <div className="field grid-span-all">
              <label className="label" htmlFor="rationale">Rationale (optional, max 500)</label>
              <textarea
                id="rationale"
                className="input"
                style={{ width: '100%' }}
                rows={2}
                maxLength={500}
                value={rationale}
                onChange={(e) => setRationale(e.target.value)}
              />
            </div>
          </div>
          <div className="form-actions">
            <button className="btn btn-primary" disabled={busy} onClick={recordDecision}>Record decision</button>
          </div>
        </div>
      ) : null}
      {canView ? (
        <div className="card" style={{ marginTop: 16 }}>
          <h3>Decision history</h3>
          {decisions.length === 0 ? (
            <p className="text-muted">No management decision has been recorded for this request.</p>
          ) : (
            <>
              <DataTable
                rows={decisions}
                rowKey={(d) => d.id}
                columns={DECISION_COLUMNS}
                caption="Management decisions recorded for this request"
              />
              <p className="text-muted text-sm history-note">
                Append-only — a superseded decision stays here beside the one that replaced it.
              </p>
            </>
          )}
        </div>
      ) : null}
      {canNote ? (
        <div className="card" style={{ marginTop: 16 }}>
          <h3>Add note</h3>
          <div className="field">
            <label className="label" htmlFor="note">Note (max 2000)</label>
            <textarea id="note" className="input" style={{ width: '100%' }} rows={3} maxLength={2000} value={note} onChange={(e) => setNote(e.target.value)} />
          </div>
          <div className="form-actions">
            <button className="btn btn-secondary" disabled={busy || !note.trim()} onClick={addNote}>Add note</button>
          </div>
        </div>
      ) : null}
      {/* ACT-13 — the note history, read-only by construction. There is no edit
          control and no delete control here because there is no route behind
          either: notes are add-only (OD-1), and an affordance the backend
          refuses is worse than none. Order is the server's, created_at
          ascending, so the oldest note stays at the top and the list reads as a
          record rather than a feed. */}
      {canView ? (
        <div className="card" style={{ marginTop: 16 }}>
          <h3>Note history</h3>
          {notes === null ? (
            <p className="text-muted">The note history could not be loaded.</p>
          ) : notes.length === 0 ? (
            <p className="text-muted">No note has been recorded for this request.</p>
          ) : (
            <>
              <DataTable
                rows={notes}
                rowKey={(n) => n.id}
                columns={NOTE_COLUMNS}
                caption="Notes recorded on this request, oldest first"
              />
              <p className="text-muted text-sm history-note">
                Add-only — a note is never edited and never removed.
              </p>
            </>
          )}
        </div>
      ) : null}
      {/* ACT-17 — the permanent transition log, last on the page because it is
          the audit trail rather than a task: it explains how the request got
          here, and nothing on it can be acted on. Each entry is one sentence, so
          a transition reads as a transition instead of as two lookups. */}
      {canView ? (
        <section className="card" style={{ marginTop: 16 }} aria-label="Status history">
          <h3>Status history</h3>
          {history === null ? (
            <p className="text-muted">The status history could not be loaded.</p>
          ) : history.length === 0 ? (
            <p className="text-muted">No status change has been recorded for this request.</p>
          ) : (
            <ul style={{ margin: 0, paddingLeft: 18 }}>
              {history.map((h) => (
                <li key={h.id} style={{ marginBottom: 8 }}>
                  <div>
                    {h.from_status
                      ? `${STATUS_LABELS[h.from_status] ?? h.from_status} → ${STATUS_LABELS[h.to_status] ?? h.to_status}`
                      : `Created as ${STATUS_LABELS[h.to_status] ?? h.to_status}`}
                  </div>
                  <div className="text-muted">
                    {h.changed_at ? new Date(h.changed_at).toLocaleString() : '—'}
                    {h.changed_by ? ` · by ${h.changed_by}` : ''}
                  </div>
                  {h.reason ? <div>{h.reason}</div> : null}
                </li>
              ))}
            </ul>
          )}
          <p className="text-muted" style={{ margin: '8px 0 0' }}>
            Append-only: waiting, deferred and declined requests stay in the record, and no entry
            is ever rewritten or removed.
          </p>
        </section>
      ) : null}
    </div>
  )
}
