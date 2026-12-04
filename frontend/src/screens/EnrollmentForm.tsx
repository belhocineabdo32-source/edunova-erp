import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  api,
  type AdmissionRequest,
  type Curriculum,
  type Enrollment,
  type EnrollmentPayload,
  type LevelRef,
  type Program,
  type ReferenceItem,
  type Student,
  type StudentGuardian,
  type Subject,
} from '../api/client'
import { buildLevelContext, creatableOptions, programsForSubject, UNASSIGNED_SUBJECT_MARKER } from '../api/academicContext'
import { studentDisplayName } from '../api/studentSearch'
import {
  EmptyState,
  ErrorState,
  GUARDIAN_RELATIONSHIP_LABELS,
  STATUS_LABELS,
  StatusBadge,
} from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied, permissionRequiredNote } from '../auth/permissionMessages'
import { failureText, loadFailureText, enrollmentGroupGuidance, studentEnrollmentsPath } from '../components/operatorGuidance'

// Operational exposure — Enrollment form (student → enrollment → group).
// D2 flexible academic depth: subject_id is always required; program_id and
// level_id are optional and are omitted when the real structure does not use
// them. When a level is present, curriculum is the UI-only parent used to
// choose it, and level_code/level_name derive from the selected level record
// (server data, never hardcoded). group_id remains optional;
// initial_status PENDING|WAITING_PLACEMENT|WAITING_PAYMENT (default PENDING).
// No tenant_id is ever sent.
//
// ACADEMIC-01 + D2 — the selectors form a dependent chain where each downstream
// coordinate is optional:
//   Subject → [Program → Curriculum → Level] → Group
// Every downstream selector filters to values compatible with the selections
// above it, downstream selections are cleared when an upstream one changes,
// and the group selector matches the exact nullable subject/program/level
// coordinates. The backend remains authoritative (the API rejects any unrelated
// combination), so this is a usability layer, never a security boundary.
//
// ACT-29 (Enrollment V2) — this is the enrolment that starts from a STUDENT,
// with no admission behind it, and it stays that way. What changed here:
//   * the initial status is offered in words, not as the raw enum token;
//   * the guardian is shown as context, read from the student's own links —
//     never re-typed, and carrying nothing financial (no payer, no billing, no
//     discount: §16.2 blockers 2-4 are undecided);
//   * the compatible groups are narrowed BY THE SERVER on the three columns a
//     group carries, so a match beyond the first unfiltered page is still found;
//   * when the student already has a confirmed admission, this screen says so
//     and points at it, because that path carries the placement and the academic
//     path across and this one cannot.
const INITIAL_STATUSES = ['PENDING', 'WAITING_PLACEMENT', 'WAITING_PAYMENT']

/** Group reference row carries its academic context (subject/program/level) and
 *  the two facts worth showing beside its name: the capacity range it DECLARES
 *  (G-7 leaves live seat enforcement undecided, so this is not "seats free") and
 *  its own status. */
interface GroupRef extends ReferenceItem {
  subject_id?: string | null
  program_id?: string | null
  level_id?: string | null
  min_capacity?: number
  max_capacity?: number
  status?: string
}

export default function EnrollmentForm() {
  const { studentId } = useParams<{ studentId: string }>()
  const navigate = useNavigate()
  const { user } = useAuth()

  const canCreate = user?.permissions?.includes('enrollments.create') ?? false
  // PILOT-HARDENING-F1 — read only, to decide what the success panel may promise.
  // `enrollments.update` is the claim that gates Assign group on the Student 360
  // Enrollments tab, so it is the same claim that decides whether this screen
  // can offer that as a next step. Nothing here grants, widens or reinterprets
  // it: a principal without it is told so, in the permission language the rest
  // of the app already uses, and is not handed a button that would be refused.
  const canAssignGroup = user?.permissions?.includes('enrollments.update') ?? false
  const canViewStudents = user?.permissions?.includes('students.view') ?? false
  const canViewAdmissions = user?.permissions?.includes('admission.view') ?? false
  const canEnrolFromAdmission = user?.permissions?.includes('admission.enroll') ?? false
  const canViewSubjects = user?.permissions?.includes('subjects.view') ?? false
  const canViewPrograms = user?.permissions?.includes('programs.view') ?? false
  const canViewCurricula = user?.permissions?.includes('curriculum.view') ?? false
  const canViewLevels = user?.permissions?.includes('levels.view') ?? false
  const canViewGroups = user?.permissions?.includes('groups.view') ?? false
  // D2: only Subject is required. Optional academic lists and the optional group
  // list are loaded when permitted, but their absence does not block enrollment.
  const canLoadRefs = canViewSubjects
  const canLoadAnyRefs = canViewSubjects || canViewPrograms || canViewCurricula || canViewLevels || canViewGroups

  // R-2: authoritative shapes. Curriculum carries `program_id`, Program carries
  // `subject_id` — which is what finally lets the Subject → Program link in the
  // header comment above be real rather than aspirational — and all of them
  // carry `is_active`.
  const [subjects, setSubjects] = useState<Subject[] | null>(null)
  const [programs, setPrograms] = useState<Program[] | null>(null)
  const [curricula, setCurricula] = useState<Curriculum[] | null>(null)
  const [levels, setLevels] = useState<LevelRef[] | null>(null)
  const [groups, setGroups] = useState<GroupRef[] | null>(null)
  const [student, setStudent] = useState<Student | null>(null)
  const [guardians, setGuardians] = useState<StudentGuardian[] | null>(null)
  const [confirmedAdmission, setConfirmedAdmission] = useState<AdmissionRequest | null>(null)
  const [refError, setRefError] = useState<string | null>(null)
  const [groupError, setGroupError] = useState<string | null>(null)
  const [subjectId, setSubjectId] = useState('')
  const [programId, setProgramId] = useState('')
  const [curriculumId, setCurriculumId] = useState('')
  const [levelId, setLevelId] = useState('')
  const [groupId, setGroupId] = useState('')
  const [initialStatus, setInitialStatus] = useState('PENDING')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  // PILOT-HARDENING-F1 — set only when a creation SUCCEEDED and the enrollment
  // it created has no group. It replaces the form, the same "done" pattern
  // AdmissionEnroll already uses, so the operator reads one outcome and cannot
  // create a second enrollment by pressing the same button again.
  const [created, setCreated] = useState<Enrollment | null>(null)

  useEffect(() => {
    if (!canLoadAnyRefs) return
    const load = async () => {
      const [s, p, c, l] = await Promise.all([
        canViewSubjects ? api.get<Subject[]>('/api/v1/subjects') : api.noop<Subject[]>(),
        canViewPrograms ? api.get<Program[]>('/api/v1/programs') : api.noop<Program[]>(),
        canViewCurricula ? api.get<Curriculum[]>('/api/v1/curricula') : api.noop<Curriculum[]>(),
        canViewLevels ? api.get<LevelRef[]>('/api/v1/levels') : api.noop<LevelRef[]>(),
      ])
      const failed = [s, p, c, l].filter((r) => !r.ok)
      if (failed.length > 0) {
        // REPAIR-04 — an `HTTP 500` in the operator's face said nothing about
        // what was missing or what to do. Each failed read now names the list
        // it could not fetch, in the same categorized language as everything
        // else. Which lists loaded is unchanged.
        setRefError(failed.map((r) => loadFailureText(r.status, r.error, 'one of the reference lists')).join(' '))
      }
      setSubjects(s.ok ? (s.data ?? []) : [])
      setPrograms(p.ok ? (p.data ?? []) : [])
      setCurricula(c.ok ? (c.data ?? []) : [])
      setLevels(l.ok ? (l.data ?? []) : [])
    }
    void load()
  }, [canLoadAnyRefs, canViewSubjects, canViewPrograms, canViewCurricula, canViewLevels])

  // ACT-29 + D2 — the groups are narrowed by the server on whichever academic
  // coordinates are present. Absent program/level are themselves coordinates: the
  // server cannot filter for NULL, so the local exact-match filter below removes
  // groups that carry a program/level when the enrollment intentionally has none.
  useEffect(() => {
    if (!canViewGroups || !subjectId) {
      setGroups(null)
      setGroupError(null)
      return
    }
    const params: Record<string, string | number> = { limit: 100, subject_id: subjectId }
    if (programId) params.program_id = programId
    if (levelId) params.level_id = levelId
    void api.get<GroupRef[]>('/api/v1/groups', params).then((r) => {
      if (r.ok) {
        setGroups(Array.isArray(r.data) ? r.data : [])
        setGroupError(null)
      } else {
        setGroups(null)
        setGroupError(loadFailureText(r.status, r.error, 'the groups for this choice'))
      }
    })
  }, [canViewGroups, subjectId, programId, levelId])

  // The student, by name — never by id. `students.view` owns this read, so
  // without it the form still works and simply says so.
  useEffect(() => {
    if (!studentId || !canViewStudents) return
    void api.get<Student>(`/api/v1/students/${studentId}`).then((r) => {
      if (r.ok && r.data && typeof r.data.id === 'string') setStudent(r.data)
    })
  }, [studentId, canViewStudents])

  // Guardian context (ADR-037 §18): the student's own links, read rather than
  // re-typed, and shown with the relationship in words. Nothing financial hangs
  // off this — no payer, no family account, no sibling discount.
  useEffect(() => {
    if (!studentId || !canViewStudents) return
    void api.get<StudentGuardian[]>(`/api/v1/students/${studentId}/guardians`).then((r) => {
      setGuardians(r.ok && Array.isArray(r.data) ? r.data : null)
    })
  }, [studentId, canViewStudents])

  // ACT-29 — if a confirmed admission already exists for this student, the
  // admission path is the better one: it carries the academic path and the
  // placement reading across, and this form cannot. Read through the identity
  // filter added for exactly this, and only with `admission.view`.
  useEffect(() => {
    if (!studentId || !canViewAdmissions) return
    void api.get<AdmissionRequest[]>('/api/v1/admission-requests', { student_id: studentId }).then((r) => {
      const rows = r.ok && Array.isArray(r.data) ? r.data : []
      setConfirmedAdmission(rows.find((a) => a.status === 'CONFIRMED') ?? null)
    })
  }, [studentId, canViewAdmissions])

  const loadingRefs = canLoadAnyRefs && !refError && (
    (canViewSubjects && subjects === null) ||
    (canViewPrograms && programs === null) ||
    (canViewCurricula && curricula === null) ||
    (canViewLevels && levels === null) ||
    (canViewGroups && subjectId !== '' && groups === null)
  )

  // Groups constrained by the whole dependent chain, including intentionally empty
  // program/level coordinates. A group with a program cannot be assigned to a
  // subject-only enrollment, and vice versa.
  const visibleGroups = useMemo(() => {
    if (!groups || !subjectId) return []
    return groups.filter((g) =>
      (g.subject_id ?? null) === subjectId &&
      (g.program_id ?? null) === (programId || null) &&
      (g.level_id ?? null) === (levelId || null),
    )
  }, [groups, subjectId, programId, levelId])

  const selectedGroup = visibleGroups.find((g) => g.id === groupId) ?? null

  // R-2.1 — the Level is named from Program → Curriculum → Level. Without it the
  // chain's last step offers "L1" six times over.
  const levelContext = useMemo(() => buildLevelContext(curricula, programs), [curricula, programs])

  // R-2.2/R-2.3 — the dependent chain the header comment describes, now actually
  // dependent at its first link: the Program list narrows to the chosen Subject
  // through `program.subject_id`, which did not exist before this repair. A
  // Program with no recorded Subject stays offerable (see `programsForSubject`).
  // Every list is a creation selector here, so deactivated records are out.
  const subjectOptions = useMemo(() => creatableOptions(subjects, subjectId), [subjects, subjectId])
  const programOptions = useMemo(
    () =>
      subjectId
        ? programsForSubject(creatableOptions(programs, programId), subjectId)
        : [],
    [programs, programId, subjectId],
  )
  const curriculumOptions = useMemo(
    () =>
      programId
        ? creatableOptions(curricula, curriculumId).filter((c) => c.program_id === programId)
        : [],
    [curricula, curriculumId, programId],
  )
  const levelOptions = useMemo(
    () =>
      programId && curriculumId
        ? creatableOptions(levels, levelId).filter((l) => l.curriculum_id === curriculumId)
        : [],
    [levels, levelId, curriculumId, programId],
  )

  const resetGroup = () => setGroupId('')

  if (!studentId) return <ErrorState message="Missing student id" />
  if (!canCreate) {
    return <EmptyState title="No access" hint={permissionDenied('enrollments.create', { contact: true })} />
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!subjectId) {
      setError('Subject is required to enroll a student.')
      return
    }
    const level = levelId ? (levels ?? []).find((x) => x.id === levelId) : undefined
    if (levelId && (!programId || !curriculumId)) {
      setError('A level requires its program and curriculum.')
      return
    }
    if (levelId && !level) {
      setError('The selected level could not be loaded.')
      return
    }
    if (groupId && !visibleGroups.some((g) => g.id === groupId)) {
      setError('The selected group does not match the chosen subject, program and level exactly.')
      return
    }
    const payload: EnrollmentPayload = {
      student_id: studentId,
      subject_id: subjectId,
      group_id: groupId === '' ? null : groupId,
      initial_status: initialStatus as EnrollmentPayload['initial_status'],
    }
    if (programId) payload.program_id = programId
    if (level && levelId) {
      payload.level_id = levelId
      payload.level_code = level.code
      payload.level_name = level.name
    }
    setBusy(true)
    const r = await api.post<Enrollment>('/api/v1/enrollments', payload)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(failureText(r.status, r.error, 'the enrollment'))
      return
    }
    // PILOT-HARDENING-F1 — the created record decides what happens next, because
    // what the server stored is what the operator now has to work with. The group
    // is read the same way the Enrollments tab reads it
    // (`group_id ?? current_group_id`), falling back to what was submitted only
    // if the response names neither.
    const createdEnrollment = r.data
    const hasGroup = Boolean(
      createdEnrollment.group_id ?? createdEnrollment.current_group_id ?? payload.group_id,
    )
    if (hasGroup) {
      // Existing success behavior, untouched: an enrollment that already has its
      // group needs no guidance, so the operator goes straight to the student.
      navigate(`/students/${studentId}`, { replace: true })
      return
    }
    // No group. Stay and say what the next step is, rather than navigating into a
    // workspace where the operator has to rediscover it for themselves.
    //
    // This is guidance only. No group is assigned here and the enrollment is not
    // activated: those stay the two separate commands they already are, performed
    // by the operator on the tab that owns them.
    setCreated(createdEnrollment)
  }

  // PILOT-HARDENING-F1 — the outcome of a creation that finished with no group.
  // It REPLACES the form rather than sitting above it: the creation is done, and
  // leaving a live form behind the outcome would invite a second enrollment for
  // the same student.
  if (created) {
    // Derived from the created record, never from what the form believes it sent.
    const guidance = enrollmentGroupGuidance(
      Boolean(created.group_id ?? created.current_group_id),
      { canAssignGroup },
    )
    return (
      <div>
        <Link to={`/students/${studentId}`}>← Student</Link>
        <div className="card" style={{ marginTop: 8 }} role="status">
          <h1 style={{ marginTop: 0 }}>{guidance?.state ?? 'Enrollment created'}</h1>
          {created.status ? (
            <p className="text-muted">
              Status: <StatusBadge status={created.status} />
            </p>
          ) : null}
          {guidance ? (
            <>
              <p>{guidance.why}</p>
              {/* The next step is offered only to a principal who can actually
                  take it. Without `enrollments.update` there is no Assign group
                  control on the destination tab, so pointing at one would be a
                  promise the app cannot keep. The operator is told which
                  permission is missing, in the app's own permission language,
                  and is offered no workaround — granting the claim is a
                  governance decision, not something this panel may imply. */}
              {canAssignGroup ? (
                <>
                  {guidance.next ? <p className="text-muted">{guidance.next}</p> : null}
                  <Link className="btn btn-primary" to={studentEnrollmentsPath(studentId)}>
                    Assign group / continue enrollment
                  </Link>
                </>
              ) : (
                <p className="text-muted">
                  {permissionDenied('enrollments.update')} Assigning a group is done on the
                  student&apos;s Enrollments tab by a colleague who has it.
                </p>
              )}
            </>
          ) : null}
        </div>
      </div>
    )
  }

  return (
    <div>
      <Link to={`/students/${studentId}`}>← Student</Link>
      <h1 style={{ marginTop: 8 }}>Enroll student</h1>
      {error ? <ErrorState message={error} /> : null}
      {!canLoadRefs ? (
        <div className="alert alert-info" role="note">
          {permissionDenied('subjects.view')} The enrollment form needs the subject list because
          subject is required. Program, level and group are optional (D2 flexible academic depth).
        </div>
      ) : (!canViewPrograms || !canViewCurricula || !canViewLevels || !canViewGroups) ? (
        <div className="alert alert-info" role="note">
          {permissionDenied(
            [
              !canViewPrograms && 'programs.view',
              !canViewCurricula && 'curriculum.view',
              !canViewLevels && 'levels.view',
              !canViewGroups && 'groups.view',
            ].filter((p): p is string => Boolean(p)),
          )} The missing lists are optional. A subject-only enrollment can still be created.
        </div>
      ) : null}
      {refError ? (
        <ErrorState message={`Some academic reference lists could not be loaded: ${refError}`} />
      ) : null}
      {/* ACT-29 — the same student, reached the better way. Enrolling from the
          confirmed admission carries the academic path and the placement reading
          across; starting here does not, so this says so rather than letting the
          desk retype what already exists. */}
      {confirmedAdmission ? (
        <div className="alert alert-info" role="note">
          This student has a confirmed admission. Enrolling from it carries the academic path
          and the placement decision across, so nothing is entered twice.{' '}
          {canEnrolFromAdmission ? (
            <Link to={`/admissions/${confirmedAdmission.id}/enroll`}>
              Enroll from the confirmed admission
            </Link>
          ) : (
            <Link to={`/admissions/${confirmedAdmission.id}`}>Open the admission</Link>
          )}
        </div>
      ) : null}
      {/* Guardian context — read, never re-typed, and never financial. */}
      {guardians && guardians.length > 0 ? (
        <div className="card">
          <h3>Guardian</h3>
          <p className="text-muted" role="note">
            Already on the student, so it is not asked for again. None of these is a
            &ldquo;primary&rdquo; guardian and none of them is a payer: enrolling creates no
            billing arrangement of any kind.
          </p>
          <table className="table">
            <thead>
              <tr>
                <th scope="col">Guardian</th>
                <th scope="col">Relationship</th>
                <th scope="col">Phone</th>
              </tr>
            </thead>
            <tbody>
              {guardians.map((row) => (
                <tr key={row.id}>
                  <td>
                    <Link to={`/guardians/${row.guardian_id}`}>
                      {row.guardian?.full_name ?? 'Guardian'}
                    </Link>
                  </td>
                  <td>{GUARDIAN_RELATIONSHIP_LABELS[row.relationship] ?? row.relationship}</td>
                  <td>{row.guardian?.phone ?? '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label">Student</label>
            <span className="text-muted">
              {student
                ? studentDisplayName(student)
                : canViewStudents
                  ? 'Loading…'
                  : `the selected student — ${permissionRequiredNote('students.view')}`}
            </span>
            {student && (student.first_name_ar || student.last_name_ar) ? (
              <span lang="ar" dir="rtl" className="text-muted" style={{ display: 'block' }}>
                {[student.first_name_ar, student.last_name_ar].filter(Boolean).join(' ')}
              </span>
            ) : null}
          </div>
          <div className="field">
            <label className="label" htmlFor="subject_id">Subject</label>
            <select id="subject_id" className="select" style={{ width: '100%' }} value={subjectId} onChange={(e) => {
              // R-2.2: the Subject is now a real upstream link, so the three
              // selections below it are cleared like every other upstream change
              // in this chain — otherwise a Program belonging to the previous
              // Subject would stay selected and the backend would reject it.
              setSubjectId(e.target.value)
              setProgramId('')
              setCurriculumId('')
              setLevelId('')
              resetGroup()
            }}>
              <option value="">Select subject</option>
              {subjectOptions.map((s) => (
                <option key={s.id} value={s.id}>{s.code} · {s.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="program_id">Program</label>
            <select
              id="program_id"
              className="select"
              style={{ width: '100%' }}
              value={programId}
              disabled={!subjectId || !canViewPrograms}
              onChange={(e) => {
                setProgramId(e.target.value)
                setCurriculumId('')
                setLevelId('')
                resetGroup()
              }}
            >
              <option value="">No program</option>
              {programOptions.map((p) => (
                <option key={p.id} value={p.id}>{p.code} · {p.name}{p.subject_id ? '' : UNASSIGNED_SUBJECT_MARKER}</option>
              ))}
            </select>
            <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
              Optional — choose only if this enrollment belongs to a program.
            </p>
          </div>
          <div className="field">
            <label className="label" htmlFor="curriculum_id">Curriculum</label>
            <select
              id="curriculum_id"
              className="select"
              style={{ width: '100%' }}
              value={curriculumId}
              disabled={!programId || !canViewCurricula}
              onChange={(e) => {
                setCurriculumId(e.target.value)
                setLevelId('')
                resetGroup()
              }}
            >
              <option value="">No curriculum</option>
              {curriculumOptions.map((c) => (
                <option key={c.id} value={c.id}>{c.code} · {c.name}</option>
              ))}
            </select>
            <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
              Optional — required only when a level is selected.
            </p>
          </div>
          <div className="field">
            <label className="label" htmlFor="level_id">Level</label>
            <select
              id="level_id"
              className="select"
              style={{ width: '100%' }}
              value={levelId}
              disabled={!programId || !curriculumId || !canViewLevels}
              onChange={(e) => {
                setLevelId(e.target.value)
                resetGroup()
              }}
            >
              <option value="">No level</option>
              {levelOptions.map((l) => (
                <option key={l.id} value={l.id}>{levelContext.optionLabel(l)}</option>
              ))}
            </select>
            <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
              Optional — choose only if this enrollment belongs to a level.
            </p>
            {curriculumId && levelOptions.length === 0 ? (
              <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
                No levels exist for this curriculum yet. Configure a level first, or leave level empty.
              </p>
            ) : null}
          </div>
          <div className="field">
            <label className="label" htmlFor="group_id">Group (optional)</label>
            <select
              id="group_id"
              className="select"
              style={{ width: '100%' }}
              value={groupId}
              disabled={!subjectId || !canViewGroups || groups === null}
              onChange={(e) => setGroupId(e.target.value)}
            >
              <option value="">No group yet</option>
              {visibleGroups.map((g) => (
                <option key={g.id} value={g.id}>{g.code} · {g.name}</option>
              ))}
            </select>
            {!canViewGroups ? (
              <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
                Group assignment is unavailable without permission to view groups. The enrollment can
                still be created and assigned later.
              </p>
            ) : null}
            {groupError ? (
              <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
                {groupError} The enrollment can still be created without a group.
              </p>
            ) : null}
            {groups && visibleGroups.length === 0 ? (
              <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
                No groups match this exact subject, program and level. Create a compatible group
                or leave the group empty (it can be assigned later).
              </p>
            ) : null}
            {/* The two facts worth reading beside a group's name. The capacity is
                the range the group declares — not a count of free seats, which
                nothing here can know (G-7). */}
            {selectedGroup ? (
              <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
                <Link to={`/groups/${selectedGroup.id}`}>Open the group</Link>
                {' for its teacher, schedule and roster'}
                {selectedGroup.min_capacity != null && selectedGroup.max_capacity != null
                  ? ` · declared capacity ${selectedGroup.min_capacity}–${selectedGroup.max_capacity}`
                  : ''}
                {selectedGroup.status ? <>{' · '}<StatusBadge status={selectedGroup.status} /></> : null}
              </p>
            ) : null}
          </div>
          <div className="field">
            <label className="label" htmlFor="initial_status">Initial status</label>
            {/* P-11 — the three states an enrollment may START in, in the
                operator's words. The tokens are what goes on the wire. */}
            <select id="initial_status" className="select" style={{ width: '100%' }} value={initialStatus} onChange={(e) => setInitialStatus(e.target.value)}>
              {INITIAL_STATUSES.map((s) => (
                <option key={s} value={s}>{STATUS_LABELS[s] ?? s}</option>
              ))}
            </select>
          </div>
        </div>
        {loadingRefs ? (
          <p className="text-muted" style={{ marginTop: 16 }}>Loading academic references…</p>
        ) : null}
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy || !canLoadRefs || refError !== null || loadingRefs}>
            {busy ? 'Saving…' : 'Create enrollment'}
          </button>
          <Link className="btn btn-secondary" to={`/students/${studentId}`}>Cancel</Link>
        </div>
      </form>
    </div>
  )
}
