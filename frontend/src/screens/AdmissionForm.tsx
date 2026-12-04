import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api, GENDERS, GUARDIAN_RELATIONSHIPS, type AdmissionCreatePayload, type Curriculum, type GenderValue, type Guardian, type GuardianRelationshipValue, type LevelRef, type Program, type Student, type Subject } from '../api/client'
import { buildLevelContext, creatableOptions, programsForSubject } from '../api/academicContext'
import { EmptyState, ErrorState } from '../components/ui'
import PageHeader from '../components/PageHeader'
import GuardianPicker from '../components/GuardianPicker'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'
import { failureText } from '../components/operatorGuidance'

// Admission create form — mirrors the certified AdmissionRequestCreate
// (extra=forbid): first_name/last_name/program_id/level_id required;
// email/phone/guardian fields optional; student_id optional (pre-filled
// from the ?studentId= query when launched from StudentDetail — the
// server resolves tenant_id; the frontend never sends it).
//
// Registration UX-01 D1: the Admission step is Subject-aware — subject_id
// is required here (the registration journey preserves the selected
// Subject before Enrollment creation) and remains consistent with the
// enrollment confirmed against this request.
//
// ACT-27 (ADR-037 §18.6) — guardian search and reuse. The picker sits beside
// the two free-text guardian fields, never over them:
//   * picking a guardian sends `guardian_id` and **does not** fill
//     `guardian_name`/`guardian_phone` — §18.6 forbids synchronisation in
//     either direction, so what the operator typed stays what they typed;
//   * typing free text does **not** search, match or create a guardian;
//   * the reference is optional, and both representations may coexist;
//   * registration is switched off here (`allowRegister={false}`): §18.10
//     item 9 leaves guardian registration from inside the admission flow
//     undecided. Reuse needs only `students.view` — ACT-27 adds no
//     permission code of its own.
//
// ACT-13 (§3.3, P-07) — the Arabic name pair ACT-04 added to the record is
// captured here. Two rules make it correct rather than merely present:
// the Latin pair stays the only required one, and the Arabic values are never
// produced from it. P-07 forbids transliteration and auto-fill *in terms*, so
// there is deliberately no derive step, no "fill from Latin" button, and no
// effect that watches `firstName`/`lastName`. An applicant with no Arabic name
// submits a request with two nulls, which the backend accepts.
//
// ACT-01 — Admission is the SINGLE operational entry point for registering a
// new student, so this form is now the only place a new student's identity is
// first typed. Two fields exist because of that, and both are REQUIRED here
// rather than optional-with-a-fallback:
//
//   * **gender** (OWNER DECISION 1). `students.gender` is NOT NULL with exactly
//     MALE/FEMALE. The mandate forbids making it nullable, forbids a default
//     and forbids inference, and names the old RegistrationWizard behaviour —
//     `gender === '' ? 'MALE' : gender` — as INVALID. So the select starts
//     EMPTY, the submit guard refuses an empty value, and there is no `||`
//     anywhere between this state and the payload. A form that does not know
//     the applicant's gender cannot be submitted; it must ask.
//
//   * **guardian relationship** (OWNER DECISION 2). It becomes
//     `student_guardians.relationship` (NOT NULL) when the Student is
//     materialized, and ADR-037 §18.5 makes it an attribute of the (student,
//     guardian) pair. So it is required exactly when a guardian is REFERENCED
//     through the picker, and refused when none is — it describes the
//     reference, not the free-text pair, which takes part in no link. The
//     control therefore appears only once a guardian is selected, and clearing
//     the selection clears it. Three labels, no fourth, and no default OTHER.
//
// Both values are captured at intake precisely so nothing downstream has to
// invent them: confirmation materializes the Student through the Student BC's
// own surface, and it can only do that when these two are already on record.

export default function AdmissionForm() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const [params] = useSearchParams()
  const studentId = params.get('studentId') ?? ''

  const canCreate = user?.permissions?.includes('admission.create') ?? false
  const canLoadRefs =
    (user?.permissions?.includes('subjects.view') ?? false) &&
    (user?.permissions?.includes('programs.view') ?? false) &&
    (user?.permissions?.includes('levels.view') ?? false)

  const [firstName, setFirstName] = useState('')
  const [lastName, setLastName] = useState('')
  // ACT-13 (§3.3, P-07): the Arabic pair the applicant gives, captured as typed.
  // Two separate pieces of state, never a projection of firstName/lastName —
  // there is no transliteration step anywhere in this file, and no effect
  // watches the Latin fields to fill these.
  const [firstNameAr, setFirstNameAr] = useState('')
  const [lastNameAr, setLastNameAr] = useState('')
  const [email, setEmail] = useState('')
  const [phone, setPhone] = useState('')
  // ACT-01 (OWNER DECISION 1): the operator's explicit choice. `''` is "not yet
  // chosen" and is REFUSED by the submit guard below — it is never translated
  // into a label. Typed as the union plus the empty string so that TypeScript
  // itself rejects any attempt to send `''` as a gender.
  const [gender, setGender] = useState<GenderValue | ''>('')
  const [guardianName, setGuardianName] = useState('')
  const [guardianPhone, setGuardianPhone] = useState('')
  // ACT-27: the operator's selection. Held as the whole row only so the picker
  // can echo who was chosen — the payload carries the id alone.
  const [guardian, setGuardian] = useState<Guardian | null>(null)
  // ACT-01 (OWNER DECISION 2): the relationship of THAT guardian to the
  // applicant. Cleared whenever the selection changes, so a relationship can
  // never survive onto a different guardian — or onto no guardian at all,
  // which the server refuses outright.
  const [relationship, setRelationship] = useState<GuardianRelationshipValue | ''>('')
  const [subjectId, setSubjectId] = useState('')
  const [programId, setProgramId] = useState('')
  const [curriculumId, setCurriculumId] = useState('')
  const [levelId, setLevelId] = useState('')
  // R-2.1/R-2.2/R-2.3: the reference rows are held in their authoritative
  // shapes, not narrowed to {id, code, name}. Curriculum carries `program_id`
  // (which the old `ReferenceItem` cast had to smuggle in), Program carries
  // `subject_id`, and all four carry `is_active` — the three facts the
  // selectors below need in order to be unambiguous and to stop offering
  // deactivated records for a new admission.
  const [subjects, setSubjects] = useState<Subject[]>([])
  const [programs, setPrograms] = useState<Program[]>([])
  const [curricula, setCurricula] = useState<Curriculum[]>([])
  const [levels, setLevels] = useState<LevelRef[]>([])
  const [currentYear, setCurrentYear] = useState<{ name: string; start_date?: string | null; end_date?: string | null } | null>(null)
  const [student, setStudent] = useState<Student | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!canLoadRefs) return
    const load = async () => {
      const [s, p, c, l] = await Promise.all([
        api.get<Subject[]>('/api/v1/subjects'),
        api.get<Program[]>('/api/v1/programs'),
        api.get<Curriculum[]>('/api/v1/curricula'),
        api.get<LevelRef[]>('/api/v1/levels'),
      ])
      if (s.ok && Array.isArray(s.data)) setSubjects(s.data ?? [])
      if (p.ok && Array.isArray(p.data)) setPrograms(p.data ?? [])
      if (c.ok && Array.isArray(c.data)) setCurricula(c.data ?? [])
      if (l.ok && Array.isArray(l.data)) setLevels(l.data ?? [])
    }
    void load()
  }, [canLoadRefs])

  // R-2.1: a Level's own code/name is not unique across the school — the live
  // catalog has six Levels coded `L1` and five named `Level 1`, each under a
  // different Program. Naming them from the authoritative Program → Curriculum
  // → Level chain (never from a hand-written string) is what makes the option
  // answerable by an operator.
  const levelContext = useMemo(() => buildLevelContext(curricula, programs), [curricula, programs])

  // R-2.3: this screen creates an admission and nothing else — every selector
  // on it is a creation selector, so a deactivated record must not be
  // offerable. `creatableOptions` keeps the currently-held value even when it
  // is inactive, which here only matters if a record is deactivated between
  // the operator's choice and their submit; nothing is hidden from history.
  const subjectOptions = useMemo(() => creatableOptions(subjects, subjectId), [subjects, subjectId])
  // R-2: once a Subject is chosen the Program selector holds *only* Programs
  // whose `subject_id` is that Subject. A Program with no recorded Subject is
  // excluded here — this screen refuses to submit without a Subject, so an
  // unassigned Program could never form a valid Subject→Program pair.
  const programOptions = useMemo(
    () => programsForSubject(creatableOptions(programs, programId), subjectId, 'exclude'),
    [programs, programId, subjectId],
  )
  const curriculumOptions = useMemo(
    () => creatableOptions(curricula, curriculumId).filter((c) => !programId || c.program_id === programId),
    [curricula, curriculumId, programId],
  )
  // The Level list is narrowed by Curriculum when one is chosen, and by the
  // chosen Program when it is not — without that second narrowing the operator
  // is offered every Level in the school, which is precisely where the
  // colliding labels bite.
  const levelOptions = useMemo(
    () =>
      creatableOptions(levels, levelId).filter((l) => {
        if (curriculumId) return l.curriculum_id === curriculumId
        if (programId) return levelContext.programOf(l)?.id === programId
        return true
      }),
    [levels, levelId, curriculumId, programId, levelContext],
  )

  // Read-only academic-year context (Registration UX-01): the identifier
  // year is the calendar year of creation, NOT the academic year — this is
  // display-only and never affects STU/ENR.
  useEffect(() => {
    const load = async () => {
      const r = await api.get<{ name: string; start_date?: string | null; end_date?: string | null; is_current?: boolean; status?: string }[]>('/api/v1/academic-years')
      if (r.ok && Array.isArray(r.data)) {
        const current = r.data.find((y) => y.is_current === true) ?? r.data.find((y) => y.status === 'ACTIVE')
        if (current) setCurrentYear(current)
      }
    }
    void load()
  }, [])

  useEffect(() => {
    if (!studentId) return
    const load = async () => {
      const s = await api.get<Student>(`/api/v1/students/${studentId}`)
      if (s.ok && s.data) {
        setStudent(s.data)
        setFirstName(s.data.first_name ?? '')
        setLastName(s.data.last_name ?? '')
        // ACT-13: the student's OWN recorded Arabic name, copied across like
        // every other prefilled field. This is not P-07 derivation — nothing is
        // generated from the Latin pair; a stored Arabic value is carried from
        // the same student record, and stays blank when the student has none.
        setFirstNameAr(s.data.first_name_ar ?? '')
        setLastNameAr(s.data.last_name_ar ?? '')
        setEmail(s.data.email ?? '')
        setPhone(s.data.phone ?? '')
        // ACT-01: the student's OWN recorded gender, carried across like the
        // Arabic pair above. This is a copy from one record, not a derivation:
        // nothing is computed from a name, and a student whose gender somehow
        // reads as neither label leaves the select empty for the operator to
        // answer rather than being rounded to one.
        setGender(
          s.data.gender === 'MALE' || s.data.gender === 'FEMALE' ? s.data.gender : '',
        )
        setGuardianName(s.data.guardian_name ?? '')
        setGuardianPhone(s.data.guardian_phone ?? '')
      }
    }
    void load()
  }, [studentId])

  if (!canCreate) {
    return <EmptyState title="No access" hint={permissionDenied('admission.create', { contact: true })} />
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!firstName.trim() || !lastName.trim()) {
      setError('First name and last name are required.')
      return
    }
    if (!subjectId || !programId || !levelId) {
      setError('Subject, program and level are required.')
      return
    }
    // ACT-01 (OWNER DECISION 1): refused, not defaulted. This is the guard that
    // replaces `gender === '' ? 'MALE' : gender`.
    if (gender === '') {
      setError('Gender is required — select male or female. It is never assumed.')
      return
    }
    // ACT-01 (OWNER DECISION 2): required exactly when a guardian is
    // referenced, because that is when a (student, guardian) pair will exist.
    if (guardian && relationship === '') {
      setError(
        'Select how this guardian is related to the applicant — father, mother or other.',
      )
      return
    }
    const empty = (v: string) => (v.trim() === '' ? null : v.trim())
    const payload: AdmissionCreatePayload = {
      first_name: firstName.trim(),
      last_name: lastName.trim(),
      // ACT-13: what was typed, or null. `empty()` is the same helper the other
      // optional fields use — a blank Arabic input sends null rather than an
      // empty string, and rather than a value built from the Latin pair.
      first_name_ar: empty(firstNameAr),
      last_name_ar: empty(lastNameAr),
      subject_id: subjectId,
      program_id: programId,
      level_id: levelId,
      email: empty(email),
      phone: empty(phone),
      // ACT-01: the selected label, and only because the guard above proved one
      // was selected. No fallback expression exists on this line by design.
      gender,
      guardian_name: empty(guardianName),
      guardian_phone: empty(guardianPhone),
      // The id and nothing else. Absent selection sends null, not a guess
      // derived from the free-text fields above (§18.6).
      guardian_id: guardian?.id ?? null,
      // ACT-01: sent only alongside a referenced guardian — the server refuses
      // a relationship with no pair to describe, and the control that sets it
      // does not exist unless a guardian is selected.
      guardian_relationship: guardian && relationship !== '' ? relationship : null,
      student_id: studentId === '' ? null : studentId,
    }
    setBusy(true)
    const r = await api.createAdmission(payload)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(failureText(r.status, r.error, 'creating the admission request'))
      return
    }
    navigate(`/admissions/${r.data.id}`, { replace: true })
  }

  return (
    <div>
      <PageHeader
        breadcrumb={
          studentId
            ? [
                { label: 'Students', to: '/students' },
                {
                  label: student ? `${student.first_name} ${student.last_name}` : 'Student',
                  to: `/students/${studentId}`,
                },
                { label: 'New admission' },
              ]
            : [{ label: 'Admissions', to: '/admissions' }, { label: 'New admission' }]
        }
        title="New admission"
        subtitle="Who is applying, how to reach them, and the academic path they are applying for. The decision comes later, on the request itself."
        meta={
          student ? (
            <span className="text-sm text-muted">
              Applicant: <strong>{student.first_name} {student.last_name}</strong> ({student.student_code})
            </span>
          ) : undefined
        }
      />
      {error ? <ErrorState message={error} /> : null}
      {currentYear ? (
        <div className="alert alert-info" role="note" style={{ marginBottom: 12 }}>
          Current academic year: <strong>{currentYear.name}</strong>
          {currentYear.start_date ? ` (${currentYear.start_date.slice(0, 10)} → ${(currentYear.end_date ?? '').slice(0, 10)})` : ''} — display context only; identifiers use the calendar year of creation.
        </div>
      ) : null}
      {!canLoadRefs ? (
        <div className="alert alert-info" role="note">
          {permissionDenied(['subjects.view', 'programs.view', 'levels.view'])} The
          admission form needs those lists to offer a subject, program and level.
        </div>
      ) : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <h2 className="form-group-title">Applicant</h2>
          <div className="field">
            <label className="label" htmlFor="first_name">First name</label>
            <input id="first_name" className="input" style={{ width: '100%' }} maxLength={100} value={firstName} onChange={(e) => setFirstName(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="last_name">Last name</label>
            <input id="last_name" className="input" style={{ width: '100%' }} maxLength={100} value={lastName} onChange={(e) => setLastName(e.target.value)} />
          </div>
          {/* ACT-13 — the Arabic pair, following the four existing Student
              surfaces exactly: `dir="rtl" lang="ar"`, maxLength 100, Arabic
              labels. Optional: the submit guard below requires the Latin pair
              and says nothing about these. No onChange on the Latin inputs
              writes here, and no onChange here writes back (P-07). */}
          <div className="field">
            <label className="label" htmlFor="first_name_ar">الاسم بالعربية</label>
            <input id="first_name_ar" className="input" style={{ width: '100%' }} dir="rtl" lang="ar" maxLength={100} value={firstNameAr} onChange={(e) => setFirstNameAr(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="last_name_ar">اللقب بالعربية</label>
            <input id="last_name_ar" className="input" style={{ width: '100%' }} dir="rtl" lang="ar" maxLength={100} value={lastNameAr} onChange={(e) => setLastNameAr(e.target.value)} />
          </div>
          {/* ACT-01 (OWNER DECISION 1) — required, and empty until answered.
              The placeholder option carries no value, so submitting without a
              choice hits the guard in `submit` instead of quietly sending a
              label. There is no "unknown" option: `students.gender` is NOT NULL
              with two labels, and the mandate forbids both a default and an
              inference, so the only honest way to not know is to ask.

              `aria-required` and not the native `required`: this form validates
              in one voice, its own. A native constraint would stop the submit
              before `submit` runs, and the browser's generic bubble would
              replace the sentence that has to be said — that nothing is assumed
              on the operator's behalf. Nothing is weakened by that: the guard
              returns before any request is built, and a test asserts no POST. */}
          <div className="field">
            <label className="label" htmlFor="gender">
              Gender <span aria-hidden="true">*</span>
            </label>
            <select
              id="gender"
              className="select"
              style={{ width: '100%' }}
              aria-required="true"
              value={gender}
              onChange={(e) => setGender(e.target.value as GenderValue | '')}
            >
              <option value="">Select gender</option>
              {GENDERS.map((g) => (
                <option key={g} value={g}>{g === 'MALE' ? 'Male' : 'Female'}</option>
              ))}
            </select>
            <p className="text-sm text-muted" style={{ marginTop: 4 }}>
              Required to register the student. Never assumed on your behalf.
            </p>
          </div>
          <h2 className="form-group-title">Contact</h2>
          <div className="field">
            <label className="label" htmlFor="email">Email</label>
            <input id="email" className="input" style={{ width: '100%' }} type="email" maxLength={255} value={email} onChange={(e) => setEmail(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="phone">Phone</label>
            <input id="phone" className="input" style={{ width: '100%' }} maxLength={50} value={phone} onChange={(e) => setPhone(e.target.value)} />
          </div>
          {/* Free text the operator owns. The optional reference to an existing
              guardian record is picked below, and neither side fills the other
              (§18.6). */}
          <h2 className="form-group-title">Guardian</h2>
          <div className="field">
            <label className="label" htmlFor="guardian_name">Guardian name</label>
            <input id="guardian_name" className="input" style={{ width: '100%' }} maxLength={150} value={guardianName} onChange={(e) => setGuardianName(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="guardian_phone">Guardian phone</label>
            <input id="guardian_phone" className="input" style={{ width: '100%' }} maxLength={50} value={guardianPhone} onChange={(e) => setGuardianPhone(e.target.value)} />
          </div>
          {/* Reuse an existing guardian, beside the free-text pair and never over
              it. `onSelect` stores the id and nothing else: it must not write
              into guardianName/guardianPhone, and the free-text fields must not
              drive it. */}
          <div className="grid-span-all">
            <GuardianPicker
              selected={guardian}
              onSelect={(g) => {
                setGuardian(g)
                // ACT-01: the relationship belongs to the pair, so changing or
                // clearing the guardian invalidates it. Never carried over.
                setRelationship('')
              }}
              disabled={busy}
              allowRegister={false}
            />
          </div>
          {/* ACT-01 (OWNER DECISION 2) — present only while a guardian is
              REFERENCED, because `student_guardians.relationship` describes the
              (student, guardian) pair (§18.5) and there is no pair otherwise.
              Three labels, no fourth, and no preselected OTHER: the submit
              guard refuses an unanswered select rather than choosing for the
              operator. The free-text guardian pair above never enables this
              control — §18.6 keeps the two representations apart.

              `aria-required` without the native `required`, for the same reason
              the gender select above gives: this form refuses in its own words,
              from `submit`, and a native constraint would pre-empt the sentence
              with a generic bubble. */}
          {guardian ? (
            <div className="field grid-span-all">
              <label className="label" htmlFor="guardian_relationship">
                Relationship to applicant <span aria-hidden="true">*</span>
              </label>
              <select
                id="guardian_relationship"
                className="select"
                style={{ width: '100%' }}
                aria-required="true"
                value={relationship}
                onChange={(e) =>
                  setRelationship(e.target.value as GuardianRelationshipValue | '')
                }
              >
                <option value="">Select relationship</option>
                {GUARDIAN_RELATIONSHIPS.map((r) => (
                  <option key={r} value={r}>
                    {r.charAt(0) + r.slice(1).toLowerCase()}
                  </option>
                ))}
              </select>
              <p className="text-sm text-muted" style={{ marginTop: 4 }}>
                How <strong>{guardian.full_name}</strong> is related to the applicant.
                Recorded on the guardian link when the student is registered.
              </p>
            </div>
          ) : null}
          <h2 className="form-group-title">Academic path</h2>
          <div className="field">
            <label className="label" htmlFor="subject_id">Subject</label>
            <select id="subject_id" className="select" style={{ width: '100%' }} value={subjectId} onChange={(e) => setSubjectId(e.target.value)}>
              <option value="">Select subject</option>
              {subjectOptions.map((s) => (
                <option key={s.id} value={s.id}>{s.code} · {s.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="program_id">Program</label>
            <select id="program_id" className="select" style={{ width: '100%' }} value={programId} onChange={(e) => {
              setProgramId(e.target.value)
              setCurriculumId('')
              setLevelId('')
            }}>
              <option value="">Select program</option>
              {programOptions.map((p) => (
                <option key={p.id} value={p.id}>{p.code} · {p.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="curriculum_id">Curriculum</label>
            <select id="curriculum_id" className="select" style={{ width: '100%' }} value={curriculumId} onChange={(e) => {
              setCurriculumId(e.target.value)
              setLevelId('')
            }}>
              <option value="">Select curriculum</option>
              {curriculumOptions.map((c) => (
                <option key={c.id} value={c.id}>{c.code} · {c.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="level_id">Level</label>
            <select id="level_id" className="select" style={{ width: '100%' }} value={levelId} onChange={(e) => setLevelId(e.target.value)}>
              <option value="">Select level</option>
              {levelOptions.map((l) => (
                <option key={l.id} value={l.id}>{levelContext.optionLabel(l)}</option>
              ))}
            </select>
          </div>
        </div>
        <div className="form-actions">
          <button className="btn btn-primary" type="submit" disabled={busy || !canLoadRefs}>
            {busy ? 'Saving…' : 'Create admission'}
          </button>
          <Link className="btn btn-secondary" to={studentId ? `/students/${studentId}` : '/admissions'}>Cancel</Link>
        </div>
      </form>
    </div>
  )
}
