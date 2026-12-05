import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  api,
  type Curriculum,
  type Enrollment,
  type FinanceContract,
  type FinanceContractPayload,
  type FinancePaymentPayload,
  type LevelRef,
  type Program,
  type ReferenceItem,
  type Student,
  type StudentPayload,
  type Subject,
} from '../api/client'
import { buildLevelContext, creatableOptions, programsForSubject } from '../api/academicContext'
import { EmptyState, ErrorState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// ---------------------------------------------------------------------------
// Registration Wizard — one clear workflow for reception staff:
//   Student → Academic Enrollment → Group → Finance → Confirmation
// Reuses ONLY existing certified contracts (no new endpoint). The sequence
// follows the real dependency chain. If a step fails, the exact step is shown
// in human language and NO later step runs (no fake "success").
// UUIDs are never shown; every selector and summary uses human labels.
// Grammar Friends is NOT a program here — it is a Grammar Book inside the
// Family & Friends package and never appears as a standalone selector.
//
// ACT-01 — THIS IS NO LONGER THE NEW-REGISTRATION PATH.
//
// Admission is the single operational entry point for registering a new
// student: Admission → Preliminary Registration → Placement → Placement Result
// → Recommended Level → Management Decision → Confirmation → Student →
// Enrollment → Group. This screen's first step creates a Student directly, so
// a registration started here skips placement, skips the management decision
// and skips confirmation — the three things that decide whether the student
// should be registered at all, and at which level.
//
// Two changes follow, and no more (the Academic, Group and Finance steps are
// untouched — ACT-01's scope limit names Group pricing, Group schedule and
// Finance AR as areas not to modify):
//
//   1. The navigation no longer leads here. "New Registration" in the sidebar
//      and the quick-actions menu both point at `/admissions/new`. The route
//      survives for the administrative continuation it now is, and says so.
//
//   2. **The gender fabrication is gone.** This file used to send
//      `gender: s.gender === '' ? 'MALE' : s.gender` — an operator who left the
//      select on "—" silently registered a male student. ACT-01 (OWNER
//      DECISION 1) names that behaviour INVALID in terms: `students.gender` is
//      NOT NULL, and the mandate forbids a default, forbids inference and
//      forbids fabrication. The select is now required and an unanswered one is
//      refused, here as well as on the Admission form — a fabrication is not
//      more acceptable on a demoted path than on the main one.
// ---------------------------------------------------------------------------

const STEPS = ['Student', 'Academic', 'Group', 'Finance', 'Confirmation'] as const
type Step = (typeof STEPS)[number]
const STEP_ORDER: Step[] = [...STEPS]

interface GroupRef extends ReferenceItem { subject_id?: string; program_id?: string; level_id?: string }

interface WizardState {
  step: number
  // Step 1 — Student
  firstName: string; lastName: string; firstNameAr: string; lastNameAr: string
  birthDate: string; gender: 'MALE' | 'FEMALE' | ''; phone: string; email: string; address: string
  // Step 2 — Academic (cascade)
  subjectId: string; programId: string; curriculumId: string; levelId: string
  // Step 3 — Group
  groupId: string
  // Step 4 — Finance
  baseAmount: string; discountAmount: string; discountReason: string; registrationFee: string; dueDate: string
  paidAmount: string; paymentMethod: string
  // Results (filled as steps complete) - written ONLY from a confirmed call
  // outcome, never from intent (ACT-07).
  student: Student | null; enrollment: Enrollment | null
  contract: FinanceContract | null
  groupAssigned: boolean; paymentRecorded: boolean
}

// ---------------------------------------------------------------------------
// ACT-07 - partial failure reporting. The wizard makes sequential calls with
// no transaction (hardening it into a saga presumes GD-8 and is forbidden
// here), so when one call fails the earlier ones have already committed. This
// records the failed step and reports what exists, derived from the call
// outcomes above. ``resumeStep`` is null when re-running the failed step
// would duplicate an artifact that was already written.
// ---------------------------------------------------------------------------
interface WizardFailure {
  step: Step
  message: string
  resumeStep: number | null
  resumeBlockedReason?: string
}

function fmtAmount(v: string): string {
  const n = Number(v)
  return Number.isFinite(n) ? n.toLocaleString('fr-FR') : (v || '0')
}

export default function RegistrationWizard() {
  const { user } = useAuth()
  const canCreateStudent = user?.permissions?.includes('students.create') ?? false

  const [s, setS] = useState<WizardState>({
    step: 0,
    firstName: '', lastName: '', firstNameAr: '', lastNameAr: '',
    birthDate: '', gender: '', phone: '', email: '', address: '',
    subjectId: '', programId: '', curriculumId: '', levelId: '',
    groupId: '',
    baseAmount: '', discountAmount: '', discountReason: '', registrationFee: '', dueDate: '',
    paidAmount: '', paymentMethod: 'CASH',
    student: null, enrollment: null, contract: null,
    groupAssigned: false, paymentRecorded: false,
  })
  // R-2: authoritative shapes. `Program.subject_id` is what finally lets the
  // Program step narrow to the chosen Subject — the filter at the Program
  // selector below used to end in `|| true`, i.e. it was written for a field that
  // did not exist and was neutralised so it would compile.
  const [subjects, setSubjects] = useState<Subject[]>([])
  const [programs, setPrograms] = useState<Program[]>([])
  const [curricula, setCurricula] = useState<Curriculum[]>([])
  const [levels, setLevels] = useState<LevelRef[]>([])
  const [groups, setGroups] = useState<GroupRef[]>([])
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [duplicates, setDuplicates] = useState<Student[] | null>(null)
  const [duplicatesReviewed, setDuplicatesReviewed] = useState(false)
  const [failure, setFailure] = useState<WizardFailure | null>(null)

  // ACT-07: record a *call* failure. Client-side validation never reaches
  // this - nothing was written, so there is nothing to report.
  const fail = (
    stepIndex: number, message: string,
    resumeStep: number | null, resumeBlockedReason?: string,
  ): false => {
    setError(message)
    setFailure({ step: STEP_ORDER[stepIndex], message, resumeStep, resumeBlockedReason })
    return false
  }

  useEffect(() => {
    const load = async () => {
      const [s_, p, c, l, g] = await Promise.all([
        api.get<Subject[]>('/api/v1/subjects'),
        api.get<Program[]>('/api/v1/programs'),
        api.get<Curriculum[]>('/api/v1/curricula'),
        api.get<LevelRef[]>('/api/v1/levels'),
        api.get<GroupRef[]>('/api/v1/groups'),
      ])
      if (s_.ok) setSubjects(Array.isArray(s_.data) ? s_.data : [])
      if (p.ok) setPrograms(Array.isArray(p.data) ? p.data : [])
      if (c.ok) setCurricula(Array.isArray(c.data) ? c.data : [])
      if (l.ok) setLevels(Array.isArray(l.data) ? l.data : [])
      if (g.ok) setGroups(Array.isArray(g.data) ? g.data : [])
    }
    void load()
  }, [])

  const visibleGroups = useMemo(() => groups.filter((g) =>
    (!s.subjectId || g.subject_id === s.subjectId) &&
    (!s.programId || g.program_id === s.programId) &&
    (!s.levelId || g.level_id === s.levelId),
  ), [groups, s.subjectId, s.programId, s.levelId])

  // R-2.1/R-2.2/R-2.3 — this wizard registers a NEW student, so every academic
  // selector in it creates something: deactivated records are not offerable, the
  // Program list narrows to the chosen Subject through `program.subject_id`, and
  // the Level is named from the Program → Curriculum → Level chain. The
  // narrowing is strict: a Program with no recorded Subject is excluded once a
  // Subject is chosen, because the wizard refuses to submit without one.
  const levelContext = useMemo(() => buildLevelContext(curricula, programs), [curricula, programs])
  const subjectOptions = useMemo(() => creatableOptions(subjects, s.subjectId), [subjects, s.subjectId])
  const programOptions = useMemo(
    () => programsForSubject(creatableOptions(programs, s.programId), s.subjectId, 'exclude'),
    [programs, s.programId, s.subjectId],
  )
  const curriculumOptions = useMemo(
    () => creatableOptions(curricula, s.curriculumId).filter((c) => c.program_id === s.programId),
    [curricula, s.curriculumId, s.programId],
  )
  const levelOptions = useMemo(
    () => creatableOptions(levels, s.levelId).filter((l) => l.curriculum_id === s.curriculumId),
    [levels, s.levelId, s.curriculumId],
  )

  const clean = (v: string) => (v.trim() === '' ? null : v.trim())

  // ---- Step 1: create student (with bounded duplicate review) -------------
  const submitStudent = async (): Promise<boolean> => {
    setError(null)
    setFailure(null)
    if (!s.firstName.trim() || !s.lastName.trim()) {
      setError('Please enter the student\'s first name and last name.')
      return false
    }
    // ACT-01 (OWNER DECISION 1) — refused, never defaulted. The line this
    // replaces read `gender: s.gender === '' ? 'MALE' : s.gender`.
    if (s.gender === '') {
      setError('Please select the student\'s gender. It is required and is never assumed.')
      return false
    }
    // Duplicate review — bounded client-side scan of existing students, by
    // first+last name / phone / birth date. Never auto-merge or invent.
    if (duplicates === null) {
      setBusy(true)
      const r = await api.get<Student[]>('/api/v1/students', { limit: 200 })
      setBusy(false)
      if (r.ok && Array.isArray(r.data)) {
        const first = s.firstName.trim().toLowerCase()
        const last = s.lastName.trim().toLowerCase()
        const found = r.data.filter((x) =>
          (x.first_name ?? '').toLowerCase().includes(first) &&
          (x.last_name ?? '').toLowerCase().includes(last),
        )
        setDuplicates(found)
        if (found.length > 0) {
          setError('Possible existing student found — please review before continuing.')
          return false
        }
      }
    }
    if (duplicates && duplicates.length > 0 && !duplicatesReviewed) {
      setError('Please review the possible existing student before continuing.')
      return false
    }
    setBusy(true)
    const payload: StudentPayload = {
      student_code: '',
      first_name: s.firstName.trim(),
      last_name: s.lastName.trim(),
      first_name_ar: clean(s.firstNameAr),
      last_name_ar: clean(s.lastNameAr),
      // ACT-01: the label the operator chose, and only because the guard above
      // proved they chose one. No fallback expression on this line by design.
      gender: s.gender,
      birth_date: clean(s.birthDate),
      phone: clean(s.phone),
      email: clean(s.email),
      address: clean(s.address),
    }
    const r = await api.post<Student>('/api/v1/students', payload)
    setBusy(false)
    if (!r.ok || !r.data) {
      // Nothing was written - the student step can simply be retried.
      return fail(0, r.error?.message ?? 'Failed to create the student.', 0)
    }
    setS((prev) => ({ ...prev, student: r.data!, step: 1 }))
    return true
  }

  // ---- Steps 2–3: create enrollment, then assign group --------------------
  const submitEnrollment = async (): Promise<boolean> => {
    setError(null)
    setFailure(null)
    if (!s.student || !s.subjectId || !s.programId || !s.curriculumId || !s.levelId) {
      setError('Please choose a language, program and level for the enrollment.')
      return false
    }
    const level = levels.find((l) => l.id === s.levelId)
    if (!level) { setError('The selected level is not available.'); return false }
    setBusy(true)
    const r = await api.post<Enrollment>('/api/v1/enrollments', {
      student_id: s.student.id,
      subject_id: s.subjectId,
      program_id: s.programId,
      level_id: s.levelId,
      level_code: level.code,
      level_name: level.name,
      group_id: s.groupId === '' ? null : s.groupId,
      initial_status: 'PENDING',
    })
    setBusy(false)
    if (!r.ok || !r.data) {
      // The student exists; the enrollment does not. Retrying this step
      // creates the missing enrollment without duplicating anything.
      return fail(1, r.error?.message ?? 'Failed to create the enrollment.', 1)
    }
    const enr = r.data
    // ACT-07: record the enrollment BEFORE the dependent group call, so a
    // failure there still reports the enrollment that was really created.
    setS((prev) => ({ ...prev, enrollment: enr }))
    // Assign group if one was chosen and is not already set.
    if (s.groupId !== '' && enr.group_id !== s.groupId && s.groupId) {
      setBusy(true)
      const g = await api.post<Enrollment>(`/api/v1/enrollments/${enr.id}/assign-group`, { group_id: s.groupId })
      setBusy(false)
      if (!g.ok || !g.data) {
        return fail(
          2, g.error?.message ?? 'Assigning the group failed.', null,
          'The enrollment above was already created. Re-running this step would create a second enrollment, so assign the group from the student’s record instead.',
        )
      }
      enr.group_id = g.data.group_id ?? g.data.current_group_id ?? s.groupId
      setS((prev) => ({ ...prev, enrollment: g.data ?? enr, groupAssigned: true }))
    }
    setS((prev) => ({ ...prev, step: 2 }))
    return true
  }

  // ---- Step 4: finance handoff (contract create + optional initial payment)
  const submitFinance = async (): Promise<boolean> => {
    setError(null)
    setFailure(null)
    if (!s.enrollment) { setError('No enrollment to bill.'); return false }
    const base = Number(s.baseAmount)
    if (!(base > 0)) { setError('Please enter a course price greater than zero.'); return false }
    const discount = Number(s.discountAmount || 0)
    const fee = Number(s.registrationFee || 0)
    if (!(base - discount + fee >= 0)) { setError('Course price must at least equal the discount.'); return false }
    if (discount > 0 && s.discountReason.trim() === '') { setError('A discount needs a reason — say why it was granted.'); return false }
    const due = s.dueDate || new Date().toISOString().slice(0, 10)
    const payload: FinanceContractPayload = {
      enrollment_id: s.enrollment.id,
      currency: 'DZD',
      base_amount: base,
      discount_amount: discount || undefined,
      registration_fee: fee || undefined,
      due_date: due,
    }
    if (discount > 0) payload.discount_reason = s.discountReason.trim()
    setBusy(true)
    const r = await api.createContract(payload)
    if (!r.ok || !r.data) {
      setBusy(false)
      // No contract was written; this step can be retried without duplication.
      return fail(3, r.error?.message ?? 'Failed to create the contract.', 3)
    }
    const contract = r.data
    // ACT-07: record the contract BEFORE the dependent payment call, so a
    // payment failure still reports the contract that was really created.
    setS((prev) => ({ ...prev, contract }))
    const paid = Number(s.paidAmount || 0)
    // Optional initial payment on the first invoice (existing contract).
    if (paid > 0 && contract.invoices && contract.invoices[0]) {
      const payPayload: FinancePaymentPayload = {
        amount: paid,
        method: (s.paymentMethod as FinancePaymentPayload['method']) || 'CASH',
      }
      const pr = await api.recordPayment(contract.invoices[0].id, payPayload)
      if (pr.ok) {
        const refreshed = await api.getContract(contract.id)
        if (refreshed.ok && refreshed.data) contract.invoices = refreshed.data.invoices
        setS((prev) => ({ ...prev, contract, paymentRecorded: true }))
      } else {
        setBusy(false)
        return fail(
          3, `Contract created, but recording the payment failed: ${pr.error?.message ?? 'unknown error'}`, null,
          'The contract above was already created. Re-running this step would create a second contract, so record the payment against its invoice from the Finance module instead.',
        )
      }
    }
    setBusy(false)
    setS((prev) => ({ ...prev, contract, step: 4 }))
    return true
  }

  // ---- Computed summary values (finance handoff) --------------------------
  const contractTotal = s.contract ? (
    Number(s.contract.base_amount) - Number(s.contract.discount_amount || 0) + Number(s.contract.registration_fee || 0)
  ) : (Number(s.baseAmount || 0) - Number(s.discountAmount || 0) + Number(s.registrationFee || 0))
  const invoice0 = s.contract?.invoices?.[0]
  const paidVal = s.contract
    ? (invoice0 ? Number(invoice0.amount) - Number(invoice0.balance) : Number(s.paidAmount || 0))
    : Number(s.paidAmount || 0)
  const remainingVal = s.contract ? (invoice0 ? Number(invoice0.balance) : contractTotal - paidVal) : contractTotal - paidVal
  const enrollmentLevel = levels.find((l) => l.id === s.levelId)
  const enrollmentProgram = programs.find((p) => p.id === s.programId)
  const chosenGroup = groups.find((g) => g.id === s.groupId)

  // ---- Render helpers ------------------------------------------------------
  const field = (label: string, children: React.ReactNode, required = false) => (
    <div className="field">
      <label className="label">{label}{required ? ' *' : ''}</label>
      {children}
    </div>
  )
  const setInput = (key: keyof WizardState) =>
    (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
      setS((prev) => ({ ...prev, [key]: e.target.value }) as WizardState)

  if (!canCreateStudent) {
    return <EmptyState title="No access" hint={permissionDenied('students.create', { contact: true })} />
  }

  return (
    <div>
      <Link to="/admissions">← Admissions</Link>
      <h1 style={{ marginTop: 8 }}>New Registration — تسجيل تلميذ</h1>

      {/* ACT-01 — the demotion, stated to the operator rather than only in a
          comment. A new student starts at Admission: that is where placement,
          the management decision and confirmation happen, and confirmation is
          what materializes the Student. This screen still works for the
          administrative case of a student who is already known, but it is no
          longer the way to register someone new, and nothing links to it as
          such. */}
      <div className="alert alert-warning" role="note" data-testid="wizard-admission-first" style={{ marginTop: 12 }}>
        <strong>Registering a new student? Start at Admission.</strong>
        <p style={{ margin: '6px 0' }}>
          Admission is the single entry point for a new student — it captures the
          applicant, the guardian and the gender, then runs placement and the
          management decision. Confirming the admission registers the student for
          you, and enrollment continues from there.
        </p>
        <Link className="btn btn-primary" to="/admissions/new">Start an admission</Link>
      </div>

      {/* Stepper */}
      <div className="toolbar" style={{ flexWrap: 'wrap', gap: 4, margin: '12px 0' }}>
        {STEP_ORDER.map((step, i) => (
          <span key={step} className="badge" style={{ opacity: i <= s.step ? 1 : 0.5 }}>
            {i + 1}. {step}
          </span>
        ))}
      </div>

      {error && !failure ? <ErrorState message={error} /> : null}

      {/* ACT-07 - partial-failure summary. Every line is derived from a
          confirmed call outcome in state; it can never assert an artifact
          the call did not actually create. */}
      {failure ? (
        <div className="alert alert-danger" role="alert" data-testid="wizard-failure-summary" style={{ marginTop: 12 }}>
          <strong>Step failed at {failure.step}.</strong>
          <p style={{ margin: '6px 0' }}>{failure.message}</p>
          <p style={{ margin: '6px 0' }}>What was saved so far:</p>
          <ul style={{ margin: 8 }}>
            <li>Student &mdash; {s.student ? `created (${s.student.first_name} ${s.student.last_name})` : 'not created'}</li>
            <li>Enrollment &mdash; {s.enrollment ? `created (${enrollmentProgram?.name ?? ''} — ${enrollmentLevel?.name ?? ''})` : 'not created'}</li>
            <li>Group &mdash; {s.groupAssigned && chosenGroup ? `assigned (${chosenGroup.name})` : 'not assigned'}</li>
            <li>Contract &mdash; {s.contract ? `created (total ${fmtAmount(String(contractTotal))} DA)` : 'not created'}</li>
            <li>Initial payment &mdash; {s.paymentRecorded ? `recorded (${fmtAmount(String(paidVal))} DA)` : 'not recorded'}</li>
          </ul>
          {failure.resumeBlockedReason ? (
            <p className="text-muted" style={{ margin: '6px 0', fontSize: 13 }}>{failure.resumeBlockedReason}</p>
          ) : null}
          <div className="toolbar" style={{ marginTop: 8 }}>
            {failure.resumeStep !== null ? (
              <button type="button" className="btn btn-primary" onClick={() => {
                const resume = failure.resumeStep!
                setFailure(null); setError(null); setS((p) => ({ ...p, step: resume }))
              }}>Resume from {STEP_ORDER[failure.resumeStep]}</button>
            ) : null}
            {s.student ? <Link className="btn btn-secondary" to={`/students/${s.student.id}`}>View student</Link> : null}
            {s.groupAssigned && chosenGroup ? <Link className="btn btn-secondary" to={`/groups/${chosenGroup.id}`}>View group</Link> : null}
          </div>
        </div>
      ) : null}

      {/* STEP 1 — STUDENT */}
      {s.step === 0 && (
        <form className="card" onSubmit={(e) => { e.preventDefault(); void submitStudent() }}>
          <h2>Student Information</h2>
          <div className="detail-grid">
            {field('First Name', <input className="input" value={s.firstName} onChange={setInput('firstName')} />, true)}
            {field('Last Name', <input className="input" value={s.lastName} onChange={setInput('lastName')} />, true)}
            {field('الاسم بالعربية', <input className="input" dir="rtl" lang="ar" value={s.firstNameAr} onChange={setInput('firstNameAr')} />)}
            {field('اللقب بالعربية', <input className="input" dir="rtl" lang="ar" value={s.lastNameAr} onChange={setInput('lastNameAr')} />)}
            {field('Date of Birth', <input className="input" type="date" value={s.birthDate} onChange={setInput('birthDate')} />)}
            {field('Gender', (
              <select className="select" required aria-required="true" value={s.gender} onChange={setInput('gender')}>
                <option value="">Select gender</option><option value="MALE">Male</option><option value="FEMALE">Female</option>
              </select>
            ), true)}
            {field('Phone', <input className="input" value={s.phone} onChange={setInput('phone')} />)}
            {field('Email', <input className="input" type="email" value={s.email} onChange={setInput('email')} />)}
            {field('Address', <input className="input" value={s.address} onChange={setInput('address')} />)}
          </div>

          {duplicates && duplicates.length > 0 ? (
            <div className="alert alert-warning" role="note" style={{ marginTop: 12 }}>
              <strong>Possible existing student found.</strong>
              <ul style={{ margin: 8 }}>
                {duplicates.map((d) => (
                  <li key={d.id}>{d.first_name} {d.last_name}{d.birth_date ? ` · ${d.birth_date}` : ''}</li>
                ))}
              </ul>
              <label>
                <input type="checkbox" checked={duplicatesReviewed} onChange={(e) => setDuplicatesReviewed(e.target.checked)} />
                {' '}This is a distinct student — continue as a new student. (Existing records are never merged or overwritten.)
              </label>
            </div>
          ) : null}

          <div className="toolbar" style={{ marginTop: 16 }}>
            <button className="btn btn-primary" type="submit" disabled={busy}>
              {busy ? 'Saving…' : 'Save Student & Continue'}
            </button>
          </div>
        </form>
      )}

      {/* STEP 2 — ACADEMIC ENROLLMENT */}
      {s.step === 1 && (
        <form className="card" onSubmit={(e) => { e.preventDefault(); void submitEnrollment() }}>
          <h2>Academic Enrollment</h2>
          <div className="detail-grid">
            {field('Student', <span style={{ paddingTop: 6 }}>{s.student?.first_name} {s.student?.last_name}</span>)}
            {field('Language / Subject', (
              <select className="select" value={s.subjectId} onChange={(e) => setS((p) => ({ ...p, subjectId: e.target.value, programId: '', curriculumId: '', levelId: '', groupId: '' }))}>
                <option value="">Select…</option>
                {subjectOptions.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}
              </select>
            ))}
            {field('Program', (
              <select className="select" value={s.programId} onChange={(e) => setS((p) => ({ ...p, programId: e.target.value, curriculumId: '', levelId: '', groupId: '' }))}>
                <option value="">Select…</option>
                {programOptions.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}
              </select>
            ))}
            {field('Curriculum', (
              <select className="select" value={s.curriculumId} onChange={(e) => setS((p) => ({ ...p, curriculumId: e.target.value, levelId: '', groupId: '' }))}>
                <option value="">Select…</option>
                {curriculumOptions.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}
              </select>
            ))}
            {field('Level', (
              <select className="select" value={s.levelId} onChange={(e) => setS((p) => ({ ...p, levelId: e.target.value, groupId: '' }))}>
                <option value="">Select…</option>
                {levelOptions.map((x) => <option key={x.id} value={x.id}>{levelContext.optionLabel(x)}</option>)}
              </select>
            ))}
          </div>
          <div className="toolbar" style={{ marginTop: 16 }}>
            <button type="button" className="btn btn-secondary" onClick={() => setS((p) => ({ ...p, step: 0 }))}>Back</button>
            <button className="btn btn-primary" type="submit" disabled={busy}>Save Enrollment & Continue</button>
          </div>
        </form>
      )}

      {/* STEP 3 — GROUP */}
      {s.step === 2 && (
        <form className="card" onSubmit={(e) => { e.preventDefault(); setS((p) => ({ ...p, step: 3 })) }}>
          <h2>Group</h2>
          <p className="text-muted">Choose a compatible group for this level, or skip for now.</p>
          <div className="detail-grid">
            {field('Group', (
              <select className="select" value={s.groupId} onChange={setInput('groupId')}>
                <option value="">No group for now</option>
                {(visibleGroups ?? []).map((g) => <option key={g.id} value={g.id}>{g.name} — {g.code}</option>)}
              </select>
            ))}
          </div>
          {visibleGroups.length === 0 ? (
            <p className="text-muted" style={{ fontSize: 13, marginTop: 8 }}>
              No compatible groups found. You can assign a group later from the student&apos;s record.
            </p>
          ) : null}
          <div className="toolbar" style={{ marginTop: 16 }}>
            <button type="button" className="btn btn-secondary" onClick={() => setS((p) => ({ ...p, step: 1 }))}>Back</button>
            <button className="btn btn-primary" type="submit">Continue to Finance</button>
          </div>
        </form>
      )}

      {/* STEP 4 — FINANCE HANDSOFF */}
      {s.step === 3 && (
        <form className="card" onSubmit={(e) => { e.preventDefault(); void submitFinance() }}>
          <h2>Finance</h2>
          <p className="text-muted">Course pricing and initial payment (handoff only — full finance in Finance module).</p>
          <div className="detail-grid">
            {field('Course price (DA)', <input className="input" type="number" min={0} value={s.baseAmount} onChange={setInput('baseAmount')} />, true)}
            {field('Discount (DA)', <input className="input" type="number" min={0} value={s.discountAmount} onChange={setInput('discountAmount')} />)}
            {field('Discount reason', <input className="input" maxLength={300} value={s.discountReason} onChange={setInput('discountReason')} placeholder="Required when a discount is applied" />)}
            {field('Registration fee (DA)', <input className="input" type="number" min={0} value={s.registrationFee} onChange={setInput('registrationFee')} />)}
            {field('Due date', <input className="input" type="date" value={s.dueDate} onChange={setInput('dueDate')} />)}
            {field('Amount paid now (DA)', <input className="input" type="number" min={0} value={s.paidAmount} onChange={setInput('paidAmount')} />)}
            {field('Payment method', (
              <select className="select" value={s.paymentMethod} onChange={setInput('paymentMethod')}>
                <option value="CASH">Cash</option><option value="CHEQUE">Cheque</option><option value="CARD">Card</option>
                <option value="BANK_TRANSFER">Bank transfer</option><option value="ONLINE">Online</option>
              </select>
            ))}
          </div>
          <div className="alert alert-info" role="note" style={{ marginTop: 12 }}>
            Course price: <strong>{fmtAmount(String(contractTotal))} DA</strong> · Paid: <strong>{fmtAmount(String(paidVal))} DA</strong> · Remaining: <strong>{fmtAmount(String(remainingVal))} DA</strong>
          </div>
          <div className="toolbar" style={{ marginTop: 16 }}>
            <button type="button" className="btn btn-secondary" onClick={() => setS((p) => ({ ...p, step: 2 }))}>Back</button>
            <button className="btn btn-primary" type="submit" disabled={busy}>{busy ? 'Saving…' : 'Create Contract & Finish'}</button>
          </div>
        </form>
      )}

      {/* STEP 5 — CONFIRMATION */}
      {s.step === 4 && (
        <div className="card">
          <div className="alert alert-success">Registration completed successfully.</div>
          <h2>Summary</h2>
          <div className="detail-grid">
            <div className="field"><label className="label">Student</label><span>{s.student?.first_name} {s.student?.last_name}</span></div>
            {s.student?.first_name_ar || s.student?.last_name_ar ? (
              <div className="field"><label className="label">الاسم / اللقب</label><span>{s.student?.first_name_ar} {s.student?.last_name_ar}</span></div>
            ) : null}
            <div className="field"><label className="label">Enrollment</label><span>{enrollmentProgram?.name ?? ''} — {enrollmentLevel?.name ?? ''}</span></div>
            <div className="field"><label className="label">Group</label><span>{chosenGroup ? `${chosenGroup.name} (${chosenGroup.code})` : 'Not assigned'}</span></div>
            {s.contract ? (
              <div className="field"><label className="label">Contract</label><span>Total {fmtAmount(String(contractTotal))} DA · Remaining {fmtAmount(String(remainingVal))} DA</span></div>
            ) : null}
          </div>
          <div className="toolbar" style={{ marginTop: 16 }}>
            {s.student ? <Link className="btn btn-secondary" to={`/students/${s.student.id}`}>View Student</Link> : null}
            {s.enrollment ? <Link className="btn btn-secondary" to={`/students/${s.student?.id}`}>View Enrollment</Link> : null}
            {chosenGroup ? <Link className="btn btn-secondary" to={`/groups/${chosenGroup.id}`}>View Group</Link> : null}
            <Link className="btn btn-primary" to="/students">Done</Link>
          </div>
        </div>
      )}
    </div>
  )
}