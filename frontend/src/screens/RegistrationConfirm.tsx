import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type Enrollment, type Group, type LevelRef, type ReferenceItem, type Student, type Subject } from '../api/client'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// Registration UX-01 — read-only confirmation of a completed registration.
//
// Displays the canonical identifiers (Student reference STU, Enrollment
// number ENR, Group operational code) as read-only. Nothing here can be
// edited; the identifiers are immutable and the server is authoritative.
// Used by both the new-student and existing-student flows (the student is
// never re-created here).

export default function RegistrationConfirm() {
  const { studentId = '', enrollmentId = '' } = useParams<{ studentId: string; enrollmentId: string }>()
  const { user } = useAuth()
  const canView =
    (user?.permissions?.includes('students.view') ?? false) &&
    (user?.permissions?.includes('enrollments.view') ?? false)
  // F5 — the handoff INTO Finance, on the screen where a registration ends.
  // ACT-29 is authoritative: confirming a registration creates no contract, no
  // invoice and no payment, so the enrollment this screen reports is complete
  // and still financially unstarted. This is the existing gate on the existing
  // destination — `/finance/contracts/new?enrollment_id=` — which `ContractForm`
  // already reads, loads and duplicate-checks. Nothing is created here: the link
  // navigates, and an operator without the claim sees no link at all rather than
  // a refusal, because there is no action on this screen being refused.
  const canCreateContract = user?.permissions?.includes('finance.contract_create') ?? false

  const [student, setStudent] = useState<Student | null>(null)
  const [enrollment, setEnrollment] = useState<Enrollment | null>(null)
  const [group, setGroup] = useState<Group | null>(null)
  const [subjects, setSubjects] = useState<ReferenceItem[]>([])
  const [programs, setPrograms] = useState<ReferenceItem[]>([])
  const [curricula, setCurricula] = useState<ReferenceItem[]>([])
  const [levels, setLevels] = useState<LevelRef[]>([])
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(true)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const [sRes, eRes, subs, progs, curs, levs] = await Promise.all([
        api.get<Student>(`/api/v1/students/${studentId}`),
        api.get<Enrollment>(`/api/v1/enrollments/${enrollmentId}`),
        api.get<Subject[]>('/api/v1/subjects'),
        api.get<ReferenceItem[]>('/api/v1/programs'),
        api.get<ReferenceItem[]>('/api/v1/curricula'),
        api.get<LevelRef[]>('/api/v1/levels'),
      ])
      if (!sRes.ok || !sRes.data || !eRes.ok || !eRes.data) {
        setError(sRes.error?.message ?? eRes.error?.message ?? 'Registration data not found')
        setBusy(false)
        return
      }
      setStudent(sRes.data)
      setEnrollment(eRes.data)
      if (subs.ok && Array.isArray(subs.data)) setSubjects(subs.data)
      if (progs.ok && Array.isArray(progs.data)) setPrograms(progs.data)
      if (curs.ok && Array.isArray(curs.data)) setCurricula(curs.data)
      if (levs.ok && Array.isArray(levs.data)) setLevels(levs.data)
      const groupId = eRes.data.group_id ?? eRes.data.current_group_id
      if (groupId) {
        const gRes = await api.get<Group>(`/api/v1/groups/${groupId}`)
        if (gRes.ok && gRes.data) setGroup(gRes.data)
      }
      setBusy(false)
    }
    void load()
  }, [studentId, enrollmentId])

  if (!canView) {
    return <EmptyState title="No access" hint={permissionDenied(['students.view', 'enrollments.view'], { contact: true })} />
  }
  if (busy) return <LoadingState label="Loading registration…" />
  if (error || !student || !enrollment) {
    return <ErrorState message={error ?? 'Registration data not found'} />
  }

  const code = (list: { id: string; code: string; name: string }[], id?: string | null) => {
    const item = id ? list.find((x) => x.id === id) : undefined
    return item ? `${item.code} · ${item.name}` : '—'
  }
  const level = levels.find((l) => l.id === enrollment.level_id)
  const curriculumId = level?.curriculum_id

  return (
    <div>
      <Link to={`/students/${studentId}`}>← Student</Link>
      <h1 style={{ marginTop: 8 }}>Registration confirmation</h1>
      {canCreateContract ? (
        <div className="toolbar" style={{ marginTop: 8 }}>
          <Link
            className="btn btn-primary"
            data-testid="finance-handoff"
            to={`/finance/contracts/new?enrollment_id=${enrollmentId}`}
          >
            Create contract
          </Link>
        </div>
      ) : null}
      <div className="card">
        <div className="detail-grid">
          <div className="field">
            <label className="label">Student reference</label>
            <div>{student.student_code ?? '—'}</div>
          </div>
          <div className="field">
            <label className="label">Student name</label>
            <div>{student.first_name} {student.last_name}</div>
          </div>
          <div className="field">
            <label className="label">Subject</label>
            <div>{code(subjects, enrollment.subject_id)}</div>
          </div>
          <div className="field">
            <label className="label">Program</label>
            <div>{code(programs, enrollment.program_id)}</div>
          </div>
          <div className="field">
            <label className="label">Curriculum</label>
            <div>{code(curricula, curriculumId)}</div>
          </div>
          <div className="field">
            <label className="label">Level</label>
            <div>{enrollment.level_code ? `${enrollment.level_code} · ${enrollment.level_name ?? ''}` : code(levels, enrollment.level_id)}</div>
          </div>
          <div className="field">
            <label className="label">Enrollment number</label>
            <div>{enrollment.enrollment_number ?? '—'}</div>
          </div>
          <div className="field">
            <label className="label">Group</label>
            <div>{group ? <Link to={`/groups/${group.id}`}>{group.code} · {group.name}</Link> : 'Not assigned'}</div>
          </div>
          <div className="field">
            <label className="label">Group operational code</label>
            <div>{group ? <code>{group.code}</code> : '—'}</div>
          </div>
        </div>
        <p className="text-muted" style={{ marginTop: 12 }}>
          Canonical identifiers (STU / ENR / group code) are read-only, immutable and server-generated.
        </p>
      </div>
    </div>
  )
}
