import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, type Curriculum, type Lesson, type LessonPayload, type LevelRef, type Program, type ReferenceItem, type TeacherRef } from '../api/client'
import { buildLevelContext, creatableOptions } from '../api/academicContext'
import { EmptyState, ErrorState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'
// Operational exposure — Lesson creation form.
// Mirrors the certified LessonCreate contract (extra=forbid):
// group_id + lesson_number + level_code + program_code + teacher_id +
// teacher_name required; unit_number/date/start_time optional.
// level_code/program_code derive from the selected level/program records;
// teacher_id/teacher_name derive from the selected teacher record
// (server data only — nothing hardcoded, no tenant_id ever sent).

export default function LessonForm() {
  const navigate = useNavigate()
  const { user } = useAuth()

  const canCreate = user?.permissions?.includes('teaching.create') ?? false
  const canCreateTeacher = user?.permissions?.includes('teachers.create') ?? false
  const canLoadRefs =
    (user?.permissions?.includes('groups.view') ?? false) &&
    (user?.permissions?.includes('programs.view') ?? false) &&
    (user?.permissions?.includes('levels.view') ?? false) &&
    (user?.permissions?.includes('teachers.view') ?? false)

  const [groups, setGroups] = useState<ReferenceItem[] | null>(null)
  // R-2: authoritative shapes — `program_id` on the Curriculum, `is_active` on
  // both, so the chain below can narrow and exclude correctly.
  const [programs, setPrograms] = useState<Program[] | null>(null)
  const [curricula, setCurricula] = useState<Curriculum[] | null>(null)
  const [levels, setLevels] = useState<LevelRef[] | null>(null)
  const [teachers, setTeachers] = useState<TeacherRef[] | null>(null)
  const [groupId, setGroupId] = useState('')
  const [lessonNumber, setLessonNumber] = useState('1')
  const [programId, setProgramId] = useState('')
  const [curriculumId, setCurriculumId] = useState('')
  const [levelId, setLevelId] = useState('')
  const [teacherId, setTeacherId] = useState('')
  const [unitNumber, setUnitNumber] = useState('')
  const [date, setDate] = useState('')
  const [startTime, setStartTime] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!canLoadRefs) return
    const load = async () => {
      const [g, p, c, l, t] = await Promise.all([
        api.get<ReferenceItem[]>('/api/v1/groups'),
        api.get<Program[]>('/api/v1/programs'),
        api.get<Curriculum[]>('/api/v1/curricula'),
        api.get<LevelRef[]>('/api/v1/levels'),
        // TeacherListResponse is a wrapped object {items: [...]}.
        api.get<{ items: TeacherRef[] }>('/api/v1/teachers/'),
      ])
      if (g.ok) setGroups(g.data ?? [])
      if (p.ok) setPrograms(p.data ?? [])
      if (c.ok) setCurricula(c.data ?? [])
      if (l.ok) setLevels(l.data ?? [])
      if (t.ok) setTeachers(t.data?.items ?? [])
    }
    void load()
  }, [canLoadRefs])

  // R-2.1 — the Level named from Program → Curriculum → Level; R-2.3 — this form
  // only schedules a new lesson, so the academic selectors are creation
  // selectors and deactivated records are excluded.
  const levelContext = useMemo(() => buildLevelContext(curricula, programs), [curricula, programs])
  const programOptions = useMemo(() => creatableOptions(programs, programId), [programs, programId])
  const curriculumOptions = useMemo(
    () => creatableOptions(curricula, curriculumId).filter((c) => !programId || c.program_id === programId),
    [curricula, curriculumId, programId],
  )
  const levelOptions = useMemo(
    () =>
      creatableOptions(levels, levelId).filter((l) => {
        if (curriculumId) return l.curriculum_id === curriculumId
        if (programId) return levelContext.programOf(l)?.id === programId
        return true
      }),
    [levels, levelId, curriculumId, programId, levelContext],
  )

  if (!canCreate) {
    return <EmptyState title="No access" hint={permissionDenied('teaching.create', { contact: true })} />
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    const program = (programs ?? []).find((x) => x.id === programId)
    const level = (levels ?? []).find((x) => x.id === levelId)
    const teacher = (teachers ?? []).find((x) => x.id === teacherId)
    const number = Number(lessonNumber)
    if (!groupId || !Number.isInteger(number) || number < 1) {
      setError('Group and a positive whole lesson number are required.')
      return
    }
    if (!program || !level) {
      setError('Program, curriculum and level are required (they supply program_code/level_code).')
      return
    }
    if (!teacher) {
      setError('Teacher is required (the contract needs teacher_id and teacher_name).')
      return
    }
    const toIso = (v: string) => (v.trim() === '' ? null : new Date(v).toISOString())
    const payload: LessonPayload = {
      group_id: groupId,
      lesson_number: number,
      level_code: level.code,
      program_code: program.code,
      teacher_id: teacher.id,
      teacher_name: `${teacher.first_name} ${teacher.last_name}`.trim(),
      unit_number: unitNumber.trim() === '' ? null : Number(unitNumber),
      date: toIso(date),
      start_time: toIso(startTime),
    }
    setBusy(true)
    const r = await api.post<Lesson>('/api/v1/lessons', payload)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Failed to schedule lesson')
      return
    }
    navigate(`/lessons/${r.data.id}`, { replace: true })
  }

  return (
    <div>
      <Link to="/lessons">← Lessons</Link>
      <h1 style={{ marginTop: 8 }}>Schedule lesson</h1>
      {error ? <ErrorState message={error} /> : null}
      {!canLoadRefs ? (
        <div className="alert alert-info" role="note">
          {permissionDenied(['groups.view', 'programs.view', 'levels.view', 'teachers.view'])} The
          lesson form needs those lists to offer a group, program, level and teacher.
        </div>
      ) : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="group_id">Group</label>
            <select id="group_id" className="select" style={{ width: '100%' }} value={groupId} onChange={(e) => setGroupId(e.target.value)}>
              <option value="">Select group</option>
              {(groups ?? []).map((g) => (
                <option key={g.id} value={g.id}>{g.code} · {g.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="lesson_number">Lesson number</label>
            <input id="lesson_number" className="input" style={{ width: '100%' }} type="number" min={1} value={lessonNumber} onChange={(e) => setLessonNumber(e.target.value)} />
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
          <div className="field">
            <label className="label" htmlFor="teacher_id">Teacher</label>
            <select id="teacher_id" className="select" style={{ width: '100%' }} value={teacherId} onChange={(e) => setTeacherId(e.target.value)}>
              <option value="">Select teacher</option>
              {(teachers ?? []).map((t) => (
                <option key={t.id} value={t.id}>
                  {t.first_name} {t.last_name}{t.employee_code ? ` · ${t.employee_code}` : ''}
                </option>
              ))}
            </select>
            {(teachers ?? []).length === 0 ? (
              <p className="text-muted" role="note" style={{ marginTop: 4 }}>
                No teachers available. Create a teacher before scheduling a lesson.{' '}
                {canCreateTeacher ? <Link to="/teachers/new">Create Teacher</Link> : null}
              </p>
            ) : null}
          </div>
          <div className="field">
            <label className="label" htmlFor="unit_number">Unit number (optional)</label>
            <input id="unit_number" className="input" style={{ width: '100%' }} type="number" min={1} value={unitNumber} onChange={(e) => setUnitNumber(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="date">Date (optional)</label>
            <input id="date" className="input" style={{ width: '100%' }} type="date" value={date} onChange={(e) => setDate(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="start_time">Start time (optional)</label>
            <input id="start_time" className="input" style={{ width: '100%' }} type="datetime-local" value={startTime} onChange={(e) => setStartTime(e.target.value)} />
          </div>
        </div>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy || !canLoadRefs}>
            {busy ? 'Saving…' : 'Schedule lesson'}
          </button>
          <Link className="btn btn-secondary" to="/lessons">Cancel</Link>
        </div>
      </form>
    </div>
  )
}
