import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api, type AssessmentCreatePayload, type Curriculum, type LevelRef, type Program, type ReferenceItem, type Student, type Subject } from '../api/client'
import { buildLevelContext, creatableOptions, programsForSubject, UNASSIGNED_SUBJECT_MARKER } from '../api/academicContext'
import { EmptyState, ErrorState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// Assessment create form — D2-C optional academic depth.
// `student_ids` (min 1) is required. At least one academic anchor is required:
// either `subject_id` or `program_id`; `level_id` requires `program_id`.
// Curriculum is UI-only navigation and is never sent. `group_id` and
// `scheduled_date` remain optional. Roster is selected from the server student
// list; ?studentId= pre-selects one student (StudentDetail integration).

export default function AssessmentForm() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const [params] = useSearchParams()
  const preselectedStudent = params.get('studentId') ?? ''

  const canCreate = user?.permissions?.includes('assessment.create') ?? false
  const canViewSubjects = user?.permissions?.includes('subjects.view') ?? false
  const canViewPrograms = user?.permissions?.includes('programs.view') ?? false
  const canViewCurricula = user?.permissions?.includes('curriculum.view') ?? false
  const canViewLevels = user?.permissions?.includes('levels.view') ?? false
  const canViewStudents = user?.permissions?.includes('students.view') ?? false
  const canViewGroups = user?.permissions?.includes('groups.view') ?? false
  // D2-C: students are required for the roster, and at least one academic anchor
  // list (Subject or Program) is required to choose the anchor.
  const canLoadRefs = canViewStudents && (canViewSubjects || canViewPrograms)

  // R-2.1/R-2.2/R-2.3: authoritative shapes, not {id, code, name} — see
  // AdmissionForm. `groups` stays a ReferenceItem list: Group lifecycle is a
  // status enum outside the academic chain, and R-2 does not touch it.
  const [subjects, setSubjects] = useState<Subject[] | null>(null)
  const [programs, setPrograms] = useState<Program[] | null>(null)
  const [curricula, setCurricula] = useState<Curriculum[] | null>(null)
  const [levels, setLevels] = useState<LevelRef[] | null>(null)
  const [students, setStudents] = useState<Student[] | null>(null)
  const [groups, setGroups] = useState<ReferenceItem[] | null>(null)
  const [subjectId, setSubjectId] = useState('')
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
      const [sub, p, c, l, s, g] = await Promise.all([
        canViewSubjects ? api.get<Subject[]>('/api/v1/subjects') : api.noop<Subject[]>(),
        canViewPrograms ? api.get<Program[]>('/api/v1/programs') : api.noop<Program[]>(),
        canViewCurricula ? api.get<Curriculum[]>('/api/v1/curricula') : api.noop<Curriculum[]>(),
        canViewLevels ? api.get<LevelRef[]>('/api/v1/levels') : api.noop<LevelRef[]>(),
        canViewStudents ? api.get<Student[]>('/api/v1/students') : api.noop<Student[]>(),
        canViewGroups ? api.get<ReferenceItem[]>('/api/v1/groups') : api.noop<ReferenceItem[]>(),
      ])
      setSubjects(sub.ok ? (sub.data ?? []) : [])
      setPrograms(p.ok ? (p.data ?? []) : [])
      setCurricula(c.ok ? (c.data ?? []) : [])
      setLevels(l.ok ? (l.data ?? []) : [])
      setStudents(s.ok ? (s.data ?? []) : [])
      setGroups(g.ok ? (g.data ?? []) : [])
    }
    void load()
  }, [canLoadRefs, canViewSubjects, canViewPrograms, canViewCurricula, canViewLevels, canViewStudents, canViewGroups])

  // R-2.1: name the Level from the Program → Curriculum → Level chain, so
  // "L1" is never offered on its own. R-2.3: this screen only creates an
  // assessment, so deactivated academic records are not offerable.
  const levelContext = useMemo(() => buildLevelContext(curricula, programs), [curricula, programs])
  const subjectOptions = useMemo(() => creatableOptions(subjects, subjectId), [subjects, subjectId])
  const programOptions = useMemo(
    () =>
      subjectId
        ? programsForSubject(creatableOptions(programs, programId), subjectId)
        : creatableOptions(programs, programId),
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
  const loadingRefs = students === null || (canViewSubjects && subjects === null) || (canViewPrograms && programs === null)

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
    if (!subjectId && !programId) {
      setError('Choose a subject, or a program when the assessment has no subject-only anchor.')
      return
    }
    if (levelId && (!programId || !curriculumId)) {
      setError('A level requires its program and curriculum.')
      return
    }
    if (roster.size === 0) {
      setError('Select at least one student for the assessment roster.')
      return
    }
    const payload: AssessmentCreatePayload = {
      student_ids: Array.from(roster),
      group_id: groupId === '' ? null : groupId,
      scheduled_date: scheduledDate === '' ? null : scheduledDate,
    }
    if (subjectId) payload.subject_id = subjectId
    if (programId) payload.program_id = programId
    if (levelId) payload.level_id = levelId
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
          {permissionDenied(
            [
              !canViewStudents && 'students.view',
              !canViewSubjects && !canViewPrograms && 'subjects.view',
              !canViewSubjects && !canViewPrograms && 'programs.view',
            ].filter((p): p is string => Boolean(p)),
          )} The assessment form needs the student roster and at least one academic anchor list
          (subjects or programs).
        </div>
      ) : (!canViewSubjects || !canViewPrograms || !canViewCurricula || !canViewLevels || !canViewGroups) ? (
        <div className="alert alert-info" role="note">
          {permissionDenied(
            [
              !canViewSubjects && 'subjects.view',
              !canViewPrograms && 'programs.view',
              !canViewCurricula && 'curriculum.view',
              !canViewLevels && 'levels.view',
              !canViewGroups && 'groups.view',
            ].filter((p): p is string => Boolean(p)),
          )} The missing academic and group lists are optional; subject-only or program-only
          assessments can still be created when the required anchor list is available.
        </div>
      ) : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          {canViewSubjects ? (
            <div className="field">
              <label className="label" htmlFor="subject_id">Subject</label>
              <select
                id="subject_id"
                className="select"
                style={{ width: '100%' }}
                value={subjectId}
                onChange={(e) => {
                  setSubjectId(e.target.value)
                  setProgramId('')
                  setCurriculumId('')
                  setLevelId('')
                }}
              >
                <option value="">No subject anchor</option>
                {subjectOptions.map((s) => (
                  <option key={s.id} value={s.id}>{s.code} · {s.name}</option>
                ))}
              </select>
              <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
                Required for a subject-only assessment unless a program is chosen.
              </p>
            </div>
          ) : null}
          <div className="field">
            <label className="label" htmlFor="program_id">Program</label>
            <select
              id="program_id"
              className="select"
              style={{ width: '100%' }}
              value={programId}
              disabled={!canViewPrograms || (canViewSubjects && subjects === null)}
              onChange={(e) => {
                setProgramId(e.target.value)
                setCurriculumId('')
                setLevelId('')
              }}
            >
              <option value="">No program</option>
              {programOptions.map((p) => (
                <option key={p.id} value={p.id}>{p.code} · {p.name}{p.subject_id ? '' : UNASSIGNED_SUBJECT_MARKER}</option>
              ))}
            </select>
            <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
              Optional — choose only if this assessment belongs to a program.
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
              onChange={(e) => setLevelId(e.target.value)}
            >
              <option value="">No level</option>
              {levelOptions.map((l) => (
                <option key={l.id} value={l.id}>{levelContext.optionLabel(l)}</option>
              ))}
            </select>
            <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
              Optional — choose only if this assessment belongs to a level.
            </p>
          </div>
          <div className="field">
            <label className="label" htmlFor="group_id">Group (optional)</label>
            <select
              id="group_id"
              className="select"
              style={{ width: '100%' }}
              value={groupId}
              disabled={!canViewGroups || groups === null}
              onChange={(e) => setGroupId(e.target.value)}
            >
              <option value="">No group</option>
              {(groups ?? []).map((g) => (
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
        {loadingRefs ? <p className="text-muted">Loading academic references…</p> : null}
        <div style={{ maxHeight: 240, overflowY: 'auto' }}>
          {(students ?? []).map((s) => (
            <label key={s.id} style={{ display: 'block', marginBottom: 4 }}>
              <input type="checkbox" checked={roster.has(s.id)} onChange={() => toggleStudent(s.id)} />{' '}
              {s.student_code} · {s.first_name} {s.last_name}
            </label>
          ))}
        </div>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy || !canLoadRefs || loadingRefs}>
            {busy ? 'Saving…' : 'Create assessment'}
          </button>
          <Link className="btn btn-secondary" to="/assessments">Cancel</Link>
        </div>
      </form>
    </div>
  )
}
