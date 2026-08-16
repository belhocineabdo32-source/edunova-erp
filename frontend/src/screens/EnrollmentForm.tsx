import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type Enrollment, type EnrollmentPayload, type LevelRef, type ReferenceItem } from '../api/client'
import { EmptyState, ErrorState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// Operational exposure — Enrollment form (student → enrollment → group).
// Mirrors the certified EnrollmentCreate contract (extra=forbid):
// student_id/subject_id/program_id/level_id/level_code/level_name required;
// group_id optional; initial_status PENDING|WAITING_PLACEMENT|WAITING_PAYMENT
// (default PENDING). level_code/level_name derive from the selected level
// record (server data, never hardcoded). No tenant_id is ever sent.

const INITIAL_STATUSES = ['PENDING', 'WAITING_PLACEMENT', 'WAITING_PAYMENT']

export default function EnrollmentForm() {
  const { studentId } = useParams<{ studentId: string }>()
  const navigate = useNavigate()
  const { user } = useAuth()

  const canCreate = user?.permissions?.includes('enrollments.create') ?? false
  const canLoadRefs =
    (user?.permissions?.includes('subjects.view') ?? false) &&
    (user?.permissions?.includes('programs.view') ?? false) &&
    (user?.permissions?.includes('levels.view') ?? false) &&
    (user?.permissions?.includes('groups.view') ?? false)

  const [subjects, setSubjects] = useState<ReferenceItem[] | null>(null)
  const [programs, setPrograms] = useState<ReferenceItem[] | null>(null)
  const [curricula, setCurricula] = useState<ReferenceItem[] | null>(null)
  const [levels, setLevels] = useState<LevelRef[] | null>(null)
  const [groups, setGroups] = useState<ReferenceItem[] | null>(null)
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
      const [s, p, c, l, g] = await Promise.all([
        api.get<ReferenceItem[]>('/api/v1/subjects'),
        api.get<ReferenceItem[]>('/api/v1/programs'),
        api.get<ReferenceItem[]>('/api/v1/curricula'),
        api.get<LevelRef[]>('/api/v1/levels'),
        api.get<ReferenceItem[]>('/api/v1/groups'),
      ])
      if (s.ok) setSubjects(s.data ?? [])
      if (p.ok) setPrograms(p.data ?? [])
      if (c.ok) setCurricula(c.data ?? [])
      if (l.ok) setLevels(l.data ?? [])
      if (g.ok) setGroups(g.data ?? [])
    }
    void load()
  }, [canLoadRefs])

  if (!studentId) return <ErrorState message="Missing student id" />
  if (!canCreate) {
    return <EmptyState title="No access" hint="You need enrollments.create to enroll students." />
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    const level = (levels ?? []).find((x) => x.id === levelId)
    if (!subjectId || !programId || !curriculumId || !level) {
      setError('Subject, program, curriculum and level are required to enroll a student.')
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
      setError(r.error?.message ?? 'Failed to create enrollment')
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
          You need subjects.view, programs.view, levels.view and groups.view to load the
          enrollment reference data required by the backend contract.
        </div>
      ) : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label">Student</label>
            <span className="text-muted">{studentId.slice(0, 8)}…</span>
          </div>
          <div className="field">
            <label className="label" htmlFor="subject_id">Subject</label>
            <select id="subject_id" className="select" style={{ width: '100%' }} value={subjectId} onChange={(e) => setSubjectId(e.target.value)}>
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
            }}>
              <option value="">Select curriculum</option>
              {(curricula ?? []).filter((c) => !programId || (c as { program_id?: string }).program_id === programId).map((c) => (
                <option key={c.id} value={c.id}>{c.code} · {c.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="level_id">Level</label>
            <select id="level_id" className="select" style={{ width: '100%' }} value={levelId} onChange={(e) => setLevelId(e.target.value)}>
              <option value="">Select level</option>
              {(levels ?? []).filter((l) => !curriculumId || l.curriculum_id === curriculumId).map((l) => (
                <option key={l.id} value={l.id}>{l.code} · {l.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="group_id">Group (optional)</label>
            <select id="group_id" className="select" style={{ width: '100%' }} value={groupId} onChange={(e) => setGroupId(e.target.value)}>
              <option value="">No group yet</option>
              {(groups ?? []).map((g) => (
                <option key={g.id} value={g.id}>{g.code} · {g.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="initial_status">Initial status</label>
            <select id="initial_status" className="select" style={{ width: '100%' }} value={initialStatus} onChange={(e) => setInitialStatus(e.target.value)}>
              {INITIAL_STATUSES.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </div>
        </div>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy || !canLoadRefs}>
            {busy ? 'Saving…' : 'Create enrollment'}
          </button>
          <Link className="btn btn-secondary" to={`/students/${studentId}`}>Cancel</Link>
        </div>
      </form>
    </div>
  )
}
