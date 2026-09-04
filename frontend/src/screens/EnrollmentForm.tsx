import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  api,
  type AdmissionRequest,
  type Enrollment,
  type EnrollmentPayload,
  type LevelRef,
  type ReferenceItem,
  type Student,
  type StudentGuardian,
} from '../api/client'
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
import { failureText, loadFailureText } from '../components/operatorGuidance'

// Operational exposure — Enrollment form (student → enrollment → group).
// Mirrors the certified EnrollmentCreate contract (extra=forbid):
// student_id/subject_id/program_id/level_id/level_code/level_name required;
// group_id optional; initial_status PENDING|WAITING_PLACEMENT|WAITING_PAYMENT
// (default PENDING). level_code/level_name derive from the selected level
// record (server data, never hardcoded). No tenant_id is ever sent.
//
// ACADEMIC-01 — the selectors form a genuinely dependent chain:
//   Subject → Program → Curriculum → Level → Group
// Every downstream selector filters to values compatible with the selections
// above it, downstream selections are cleared when an upstream one changes,
// and the group selector is additionally constrained by subject + program +
// level. The backend remains authoritative (the API rejects any unrelated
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
  subject_id?: string
  program_id?: string
  level_id?: string
  min_capacity?: number
  max_capacity?: number
  status?: string
}

export default function EnrollmentForm() {
  const { studentId } = useParams<{ studentId: string }>()
  const navigate = useNavigate()
  const { user } = useAuth()

  const canCreate = user?.permissions?.includes('enrollments.create') ?? false
  const canViewStudents = user?.permissions?.includes('students.view') ?? false
  const canViewAdmissions = user?.permissions?.includes('admission.view') ?? false
  const canEnrolFromAdmission = user?.permissions?.includes('admission.enroll') ?? false
  const canLoadRefs =
    (user?.permissions?.includes('subjects.view') ?? false) &&
    (user?.permissions?.includes('programs.view') ?? false) &&
    (user?.permissions?.includes('levels.view') ?? false) &&
    (user?.permissions?.includes('groups.view') ?? false)

  const [subjects, setSubjects] = useState<ReferenceItem[] | null>(null)
  const [programs, setPrograms] = useState<ReferenceItem[] | null>(null)
  const [curricula, setCurricula] = useState<ReferenceItem[] | null>(null)
  const [levels, setLevels] = useState<LevelRef[] | null>(null)
  const [groups, setGroups] = useState<GroupRef[] | null>(null)
  const [student, setStudent] = useState<Student | null>(null)
  const [guardians, setGuardians] = useState<StudentGuardian[] | null>(null)
  const [confirmedAdmission, setConfirmedAdmission] = useState<AdmissionRequest | null>(null)
  const [refError, setRefError] = useState<string | null>(null)
  const [subjectId, setSubjectId] = useState('')
  const [programId, setProgramId] = useState('')
  const [curriculumId, setCurriculumId] = useState('')
  const [levelId, setLevelId] = useState('')
  const [groupId, setGroupId] = useState('')
  const [initialStatus, setInitialStatus] = useState('PENDING')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!canLoadRefs) return
    const load = async () => {
      const [s, p, c, l] = await Promise.all([
        api.get<ReferenceItem[]>('/api/v1/subjects'),
        api.get<ReferenceItem[]>('/api/v1/programs'),
        api.get<ReferenceItem[]>('/api/v1/curricula'),
        api.get<LevelRef[]>('/api/v1/levels'),
      ])
      const failed = [s, p, c, l].filter((r) => !r.ok)
      if (failed.length > 0) {
        // REPAIR-04 — an `HTTP 500` in the operator's face said nothing about
        // what was missing or what to do. Each failed read now names the list
        // it could not fetch, in the same categorized language as everything
        // else. Which lists loaded is unchanged.
        setRefError(failed.map((r) => loadFailureText(r.status, r.error, 'one of the reference lists')).join(' '))
      }
      if (s.ok) setSubjects(s.data ?? [])
      if (p.ok) setPrograms(p.data ?? [])
      if (c.ok) setCurricula(c.data ?? [])
      if (l.ok) setLevels(l.data ?? [])
    }
    void load()
  }, [canLoadRefs])

  // ACT-29 — the groups are narrowed by the server on whichever of the three
  // academic columns is chosen, instead of downloading a page of every group and
  // filtering it here. The old read took only `limit`/`offset`, so a compatible
  // group beyond the first page was simply invisible.
  useEffect(() => {
    if (!canLoadRefs) return
    const params: Record<string, string | number> = { limit: 100 }
    if (subjectId) params.subject_id = subjectId
    if (programId) params.program_id = programId
    if (levelId) params.level_id = levelId
    void api.get<GroupRef[]>('/api/v1/groups', params).then((r) => {
      if (r.ok) setGroups(Array.isArray(r.data) ? r.data : [])
      else setRefError(loadFailureText(r.status, r.error, 'the groups for this choice'))
    })
  }, [canLoadRefs, subjectId, programId, levelId])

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

  const loadingRefs = canLoadRefs && !refError && (
    subjects === null || programs === null || curricula === null ||
    levels === null || groups === null
  )

  // Groups constrained by the whole dependent chain. The server already applied
  // these three filters; this repeats them locally so a stale list from an
  // in-flight read can never offer an incompatible option for the instant before
  // the new one lands.
  const visibleGroups = useMemo(() => {
    if (!groups) return []
    return groups.filter((g) =>
      (!subjectId || g.subject_id === subjectId) &&
      (!programId || g.program_id === programId) &&
      (!levelId || g.level_id === levelId),
    )
  }, [groups, subjectId, programId, levelId])

  const selectedGroup = visibleGroups.find((g) => g.id === groupId) ?? null

  const resetGroup = () => setGroupId('')

  if (!studentId) return <ErrorState message="Missing student id" />
  if (!canCreate) {
    return <EmptyState title="No access" hint={permissionDenied('enrollments.create', { contact: true })} />
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    const level = (levels ?? []).find((x) => x.id === levelId)
    if (!subjectId || !programId || !curriculumId || !level) {
      setError('Subject, program, curriculum and level are required to enroll a student.')
      return
    }
    if (groupId && !visibleGroups.some((g) => g.id === groupId)) {
      setError('The selected group does not belong to the chosen subject, program and level.')
      return
    }
    const payload: EnrollmentPayload = {
      student_id: studentId,
      subject_id: subjectId,
      program_id: programId,
      level_id: levelId,
      level_code: level.code,
      level_name: level.name,
      group_id: groupId === '' ? null : groupId,
      initial_status: initialStatus as EnrollmentPayload['initial_status'],
    }
    setBusy(true)
    const r = await api.post<Enrollment>('/api/v1/enrollments', payload)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(failureText(r.status, r.error, 'the enrollment'))
      return
    }
    navigate(`/students/${studentId}`, { replace: true })
  }

  return (
    <div>
      <Link to={`/students/${studentId}`}>← Student</Link>
      <h1 style={{ marginTop: 8 }}>Enroll student</h1>
      {error ? <ErrorState message={error} /> : null}
      {!canLoadRefs ? (
        <div className="alert alert-info" role="note">
          {permissionDenied(['subjects.view', 'programs.view', 'levels.view', 'groups.view'])} The
          enrollment form needs those lists to offer a subject, program, level and group.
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
              setSubjectId(e.target.value)
              resetGroup()
            }}>
              <option value="">Select subject</option>
              {(subjects ?? []).map((s) => (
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
              resetGroup()
            }}>
              <option value="">Select program</option>
              {(programs ?? []).map((p) => (
                <option key={p.id} value={p.id}>{p.code} · {p.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="curriculum_id">Curriculum</label>
            <select id="curriculum_id" className="select" style={{ width: '100%' }} value={curriculumId} onChange={(e) => {
              setCurriculumId(e.target.value)
              setLevelId('')
              resetGroup()
            }}>
              <option value="">Select curriculum</option>
              {(curricula ?? []).filter((c) => !programId || (c as { program_id?: string }).program_id === programId).map((c) => (
                <option key={c.id} value={c.id}>{c.code} · {c.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="level_id">Level</label>
            <select id="level_id" className="select" style={{ width: '100%' }} value={levelId} onChange={(e) => {
              setLevelId(e.target.value)
              resetGroup()
            }}>
              <option value="">Select level</option>
              {(levels ?? []).filter((l) => !curriculumId || l.curriculum_id === curriculumId).map((l) => (
                <option key={l.id} value={l.id}>{l.code} · {l.name}</option>
              ))}
            </select>
            {curriculumId && !(levels ?? []).some((l) => l.curriculum_id === curriculumId) ? (
              <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
                No levels exist for this curriculum yet. Configure a level first.
              </p>
            ) : null}
          </div>
          <div className="field">
            <label className="label" htmlFor="group_id">Group (optional)</label>
            <select id="group_id" className="select" style={{ width: '100%' }} value={groupId} onChange={(e) => setGroupId(e.target.value)}>
              <option value="">No group yet</option>
              {visibleGroups.map((g) => (
                <option key={g.id} value={g.id}>{g.code} · {g.name}</option>
              ))}
            </select>
            {groups && visibleGroups.length === 0 ? (
              <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
                No groups match the selected subject, program and level. Create a compatible group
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
          <button className="btn btn-primary" type="submit" disabled={busy || !canLoadRefs || refError !== null}>
            {busy ? 'Saving…' : 'Create enrollment'}
          </button>
          <Link className="btn btn-secondary" to={`/students/${studentId}`}>Cancel</Link>
        </div>
      </form>
    </div>
  )
}
