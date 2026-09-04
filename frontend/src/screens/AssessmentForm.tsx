import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api, type AssessmentCreatePayload, type LevelRef, type ReferenceItem, type Student } from '../api/client'
import { EmptyState, ErrorState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// Assessment create form — mirrors the certified AssessmentCreate
// (extra=forbid): program_id*, level_id*, student_ids* (min 1),
// group_id?, scheduled_date?. Roster is selected from the server student
// list; ?studentId= pre-selects one student (StudentDetail integration).

export default function AssessmentForm() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const [params] = useSearchParams()
  const preselectedStudent = params.get('studentId') ?? ''

  const canCreate = user?.permissions?.includes('assessment.create') ?? false
  const canLoadRefs =
    (user?.permissions?.includes('programs.view') ?? false) &&
    (user?.permissions?.includes('levels.view') ?? false) &&
    (user?.permissions?.includes('students.view') ?? false) &&
    (user?.permissions?.includes('groups.view') ?? false)

  const [programs, setPrograms] = useState<ReferenceItem[]>([])
  const [curricula, setCurricula] = useState<ReferenceItem[]>([])
  const [levels, setLevels] = useState<LevelRef[]>([])
  const [students, setStudents] = useState<Student[]>([])
  const [groups, setGroups] = useState<ReferenceItem[]>([])
  const [programId, setProgramId] = useState('')
  const [curriculumId, setCurriculumId] = useState('')
  const [levelId, setLevelId] = useState('')
  const [groupId, setGroupId] = useState('')
  const [scheduledDate, setScheduledDate] = useState('')
  const [roster, setRoster] = useState<Set<string>>(new Set(preselectedStudent ? [preselectedStudent] : []))
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!canLoadRefs) return
    const load = async () => {
      const [p, c, l, s, g] = await Promise.all([
        api.get<ReferenceItem[]>('/api/v1/programs'),
        api.get<ReferenceItem[]>('/api/v1/curricula'),
        api.get<LevelRef[]>('/api/v1/levels'),
        api.get<Student[]>('/api/v1/students'),
        api.get<ReferenceItem[]>('/api/v1/groups'),
      ])
      if (p.ok) setPrograms(p.data ?? [])
      if (c.ok) setCurricula(c.data ?? [])
      if (l.ok) setLevels(l.data ?? [])
      if (s.ok) setStudents(s.data ?? [])
      if (g.ok) setGroups(g.data ?? [])
    }
    void load()
  }, [canLoadRefs])

  const toggleStudent = (id: string) => {
    setRoster((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  if (!canCreate) {
    return <EmptyState title="No access" hint={permissionDenied('assessment.create', { contact: true })} />
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!programId || !curriculumId || !levelId) {
      setError('Program, curriculum and level are required.')
      return
    }
    if (roster.size === 0) {
      setError('Select at least one student for the assessment roster.')
      return
    }
    const payload: AssessmentCreatePayload = {
      program_id: programId,
      level_id: levelId,
      student_ids: Array.from(roster),
      group_id: groupId === '' ? null : groupId,
      scheduled_date: scheduledDate === '' ? null : scheduledDate,
    }
    setBusy(true)
    const r = await api.createAssessment(payload)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Failed to create assessment')
      return
    }
    navigate(`/assessments/${r.data.id}`, { replace: true })
  }

  return (
    <div>
      <Link to="/assessments">← Assessments</Link>
      <h1 style={{ marginTop: 8 }}>New assessment</h1>
      {error ? <ErrorState message={error} /> : null}
      {!canLoadRefs ? (
        <div className="alert alert-info" role="note">
          {permissionDenied(['programs.view', 'levels.view', 'students.view', 'groups.view'])} The
          assessment form needs those lists to offer a program, level, student and group.
        </div>
      ) : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="program_id">Program</label>
            <select id="program_id" className="select" style={{ width: '100%' }} value={programId} onChange={(e) => {
              setProgramId(e.target.value)
              setCurriculumId('')
              setLevelId('')
            }}>
              <option value="">Select program</option>
              {programs.map((p) => (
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
              {curricula.filter((c) => !programId || (c as { program_id?: string }).program_id === programId).map((c) => (
                <option key={c.id} value={c.id}>{c.code} · {c.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="level_id">Level</label>
            <select id="level_id" className="select" style={{ width: '100%' }} value={levelId} onChange={(e) => setLevelId(e.target.value)}>
              <option value="">Select level</option>
              {levels.filter((l) => !curriculumId || l.curriculum_id === curriculumId).map((l) => (
                <option key={l.id} value={l.id}>{l.code} · {l.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="group_id">Group (optional)</label>
            <select id="group_id" className="select" style={{ width: '100%' }} value={groupId} onChange={(e) => setGroupId(e.target.value)}>
              <option value="">No group</option>
              {groups.map((g) => (
                <option key={g.id} value={g.id}>{g.code} · {g.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="scheduled_date">Scheduled date</label>
            <input id="scheduled_date" className="input" style={{ width: '100%' }} type="date" value={scheduledDate} onChange={(e) => setScheduledDate(e.target.value)} />
          </div>
        </div>
        <h3 style={{ marginTop: 16 }}>Student roster ({roster.size} selected)</h3>
        <div style={{ maxHeight: 240, overflowY: 'auto' }}>
          {students.map((s) => (
            <label key={s.id} style={{ display: 'block', marginBottom: 4 }}>
              <input type="checkbox" checked={roster.has(s.id)} onChange={() => toggleStudent(s.id)} />{' '}
              {s.student_code} · {s.first_name} {s.last_name}
            </label>
          ))}
        </div>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy || !canLoadRefs}>
            {busy ? 'Saving…' : 'Create assessment'}
          </button>
          <Link className="btn btn-secondary" to="/assessments">Cancel</Link>
        </div>
      </form>
    </div>
  )
}
