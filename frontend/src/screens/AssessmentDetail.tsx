import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type Assessment, type AssessmentResultPayload, type Group, type LevelRef, type Program, type Student, type Subject } from '../api/client'
import { DetailItem, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionRequiredNote } from '../auth/permissionMessages'

// Assessment detail — the operational center.
// Certified lifecycle (assessment_status.py):
// SCHEDULED →(start) IN_PROGRESS →(complete) COMPLETED →(publish, terminal) PUBLISHED;
// IN_PROGRESS →(reschedule) SCHEDULED; COMPLETED →(reopen) IN_PROGRESS.
// Results are recorded per student (AssessmentResultRecord — extra=forbid:
// overall_score Decimal(6,2), overall_grade ≤2 chars, pass_fail PASS|FAIL,
// teacher_comments). Notes: content 1–2000.

export default function AssessmentDetail() {
  const { assessmentId } = useParams<{ assessmentId: string }>()
  const { user } = useAuth()
  const canUpdate = user?.permissions?.includes('assessment.update') ?? false
  const canGrade = user?.permissions?.includes('assessment.grade') ?? false
  const canPublish = user?.permissions?.includes('assessment.result') ?? false
  const canViewSubjects = user?.permissions?.includes('subjects.view') ?? false
  const canViewPrograms = user?.permissions?.includes('programs.view') ?? false
  const canViewLevels = user?.permissions?.includes('levels.view') ?? false
  const canViewGroups = user?.permissions?.includes('groups.view') ?? false
  const [assessment, setAssessment] = useState<Assessment | null>(null)
  const [students, setStudents] = useState<Student[]>([])
  const [subjectMap, setSubjectMap] = useState<Map<string, string>>(new Map())
  const [programMap, setProgramMap] = useState<Map<string, string>>(new Map())
  const [levelMap, setLevelMap] = useState<Map<string, string>>(new Map())
  const [groupMap, setGroupMap] = useState<Map<string, string>>(new Map())
  const [gradeStudent, setGradeStudent] = useState('')
  const [score, setScore] = useState('')
  const [grade, setGrade] = useState('')
  const [passFail, setPassFail] = useState('')
  const [comments, setComments] = useState('')
  const [note, setNote] = useState('')
  const [rescheduleDate, setRescheduleDate] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const load = async () => {
    if (!assessmentId) return
    setError(null)
    const r = await api.getAssessment(assessmentId)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Assessment not found')
      return
    }
    setAssessment(r.data)
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [assessmentId])

  const codeName = (code?: string | null, name?: string | null) => [code, name].filter(Boolean).join(' · ')

  useEffect(() => {
    if (!canViewSubjects) return
    void api.get<Subject[]>('/api/v1/subjects').then((r) => {
      if (r.ok && Array.isArray(r.data)) setSubjectMap(new Map(r.data.map((s) => [s.id, codeName(s.code, s.name)])))
    })
  }, [canViewSubjects])

  useEffect(() => {
    if (!canViewPrograms) return
    void api.get<Program[]>('/api/v1/programs').then((r) => {
      if (r.ok && Array.isArray(r.data)) setProgramMap(new Map(r.data.map((p) => [p.id, codeName(p.code, p.name)])))
    })
  }, [canViewPrograms])
  useEffect(() => {
    if (!canViewLevels) return
    void api.get<LevelRef[]>('/api/v1/levels').then((r) => {
      if (r.ok && Array.isArray(r.data)) setLevelMap(new Map(r.data.map((l) => [l.id, codeName(l.code, l.name)])))
    })
  }, [canViewLevels])

  // P-06: the group id must never appear as a raw UUID label. Resolve it through
  // groups.view when permitted; otherwise the permission note explains the gap.
  useEffect(() => {
    if (!canViewGroups) return
    void api.get<Group[]>('/api/v1/groups', { limit: 100 }).then((r) => {
      if (r.ok && Array.isArray(r.data)) setGroupMap(new Map(r.data.map((g) => [g.id, codeName(g.code, g.name)])))
    })
  }, [canViewGroups])

  useEffect(() => {
    if (!canGrade) return
    const loadStudents = async () => {
      const s = await api.get<Student[]>('/api/v1/students')
      if (s.ok) setStudents(s.data ?? [])
    }
    void loadStudents()
  }, [canGrade])

  const run = async (fn: () => Promise<{ ok: boolean; error?: { message?: string } }>, success: string) => {
    setBusy(true); setError(null); setNotice(null)
    const r = await fn()
    setBusy(false)
    if (!r.ok) {
      setError(r.error?.message ?? 'Action failed')
      return
    }
    setNotice(success)
    await load()
  }

  const gradeSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!gradeStudent) { setError('Select a student to record a result.'); return }
    const scoreNumber = score.trim() === '' ? null : Number(score)
    if (score.trim() !== '' && (Number.isNaN(scoreNumber) || scoreNumber! < 0)) {
      setError('Score must be a non-negative number.')
      return
    }
    if (grade.length > 2) { setError('Grade is at most 2 characters.'); return }
    if (passFail !== '' && passFail !== 'PASS' && passFail !== 'FAIL') {
      setError('Pass/fail must be PASS or FAIL.')
      return
    }
    const payload: AssessmentResultPayload = {
      student_id: gradeStudent,
      overall_score: scoreNumber,
      overall_grade: grade.trim() === '' ? null : grade.trim(),
      pass_fail: passFail === '' ? null : (passFail as 'PASS' | 'FAIL'),
      teacher_comments: comments.trim() === '' ? null : comments.trim(),
    }
    await run(() => api.recordAssessmentResult(assessmentId ?? '', payload), 'Result recorded')
    setScore(''); setGrade(''); setPassFail(''); setComments('')
  }

  if (error) return <ErrorState message={error} />
  if (!assessment) return <LoadingState label="Loading assessment…" />

  return (
    <div>
      <Link to="/assessments">← Assessments</Link>
      <h1 style={{ marginTop: 8 }}>Assessment</h1>
      {notice ? <div className="alert alert-success">{notice}</div> : null}
      <div className="card">
        <div className="detail-grid">
          <DetailItem label="Status" value={<StatusBadge status={assessment.status} />} />
          <DetailItem label="Subject" value={!assessment.subject_id ? 'Not set' : subjectMap.get(assessment.subject_id) ?? (canViewSubjects ? '—' : `— ${permissionRequiredNote('subjects.view')}`)} />
          <DetailItem label="Program" value={!assessment.program_id ? 'Not set' : programMap.get(assessment.program_id) ?? (canViewPrograms ? '—' : `— ${permissionRequiredNote('programs.view')}`)} />
          <DetailItem label="Level" value={!assessment.level_id ? 'Not set' : levelMap.get(assessment.level_id) ?? (canViewLevels ? '—' : `— ${permissionRequiredNote('levels.view')}`)} />
          <DetailItem
            label="Group"
            value={
              !assessment.group_id
                ? 'Not set'
                : groupMap.get(assessment.group_id) ?? (canViewGroups ? '—' : `— ${permissionRequiredNote('groups.view')}`)
            }
          />
          <DetailItem label="Scheduled" value={assessment.scheduled_date ?? '—'} />
        </div>
        {canUpdate && assessment.status === 'SCHEDULED' ? (
          <div className="toolbar" style={{ marginTop: 12, padding: 0 }}>
            <button className="btn btn-primary" disabled={busy} onClick={() => run(() => api.startAssessment(assessmentId ?? ''), 'Assessment started')}>Start</button>
            {canPublish === false ? null : null}
            {assessment.scheduled_date ? null : null}
          </div>
        ) : null}
        {canUpdate && assessment.status === 'IN_PROGRESS' ? (
          <div className="toolbar" style={{ marginTop: 12, padding: 0 }}>
            <button className="btn btn-primary" disabled={busy} onClick={() => run(() => api.completeAssessment(assessmentId ?? ''), 'Assessment completed')}>Complete</button>
            <input className="input" type="date" aria-label="New scheduled date" value={rescheduleDate} onChange={(e) => setRescheduleDate(e.target.value)} />
            <button className="btn btn-secondary" disabled={busy || !rescheduleDate} onClick={() => run(() => api.rescheduleAssessment(assessmentId ?? '', rescheduleDate), 'Assessment rescheduled')}>Reschedule</button>
          </div>
        ) : null}
        {canUpdate && assessment.status === 'COMPLETED' ? (
          <div className="toolbar" style={{ marginTop: 12, padding: 0 }}>
            <button className="btn btn-secondary" disabled={busy} onClick={() => { if (window.confirm('Reopen this assessment? It returns to IN_PROGRESS.')) void run(() => api.reopenAssessment(assessmentId ?? ''), 'Assessment reopened') }}>Reopen</button>
          </div>
        ) : null}
        {canPublish && assessment.status === 'COMPLETED' ? (
          <div className="toolbar" style={{ marginTop: 12, padding: 0 }}>
            <button className="btn btn-primary" disabled={busy} onClick={() => { if (window.confirm('Publish these results? Publishing is final.')) void run(() => api.publishAssessment(assessmentId ?? ''), 'Assessment published') }}>Publish (final)</button>
          </div>
        ) : null}
      </div>
      <h2 style={{ marginTop: 24 }}>Results</h2>
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        {assessment.results.length === 0 ? (
          <p className="text-muted" style={{ padding: 16 }}>No results recorded yet.</p>
        ) : (
          <table className="table">
            <thead>
              <tr><th>Student</th><th>Score</th><th>Grade</th><th>Pass/Fail</th><th>Comments</th></tr>
            </thead>
            <tbody>
              {assessment.results.map((r) => {
                const studentLabel = students.find((s) => s.id === r.student_id) ? `${students.find((s) => s.id === r.student_id)!.student_code} · ${students.find((s) => s.id === r.student_id)!.first_name} ${students.find((s) => s.id === r.student_id)!.last_name}` : `— ${permissionRequiredNote('students.view')}`
                return (
                <tr key={r.id}>
                  <td>{studentLabel}</td>
                  <td>{r.overall_score ?? '—'}</td>
                  <td>{r.overall_grade ?? '—'}</td>
                  <td><StatusBadge status={r.pass_fail ?? undefined} /></td>
                  <td>{r.teacher_comments ?? '—'}</td>
                </tr>
              )
              })}
            </tbody>
          </table>
        )}
      </div>
      {canGrade && assessment.status === 'IN_PROGRESS' ? (
        <div className="card" style={{ marginTop: 16 }}>
          <h3>Record result</h3>
          <form onSubmit={gradeSubmit}>
            <div className="detail-grid">
              <div className="field">
                <label className="label" htmlFor="grade_student">Student</label>
                <select id="grade_student" className="select" style={{ width: '100%' }} value={gradeStudent} onChange={(e) => setGradeStudent(e.target.value)}>
                  <option value="">Select student</option>
                  {students.map((s) => (
                    <option key={s.id} value={s.id}>{s.student_code} · {s.first_name} {s.last_name}</option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label className="label" htmlFor="score">Score (0–9999.99)</label>
                <input id="score" className="input" style={{ width: '100%' }} type="number" min={0} step="0.01" value={score} onChange={(e) => setScore(e.target.value)} />
              </div>
              <div className="field">
                <label className="label" htmlFor="grade">Grade (max 2 chars)</label>
                <input id="grade" className="input" style={{ width: '100%' }} maxLength={2} value={grade} onChange={(e) => setGrade(e.target.value)} />
              </div>
              <div className="field">
                <label className="label" htmlFor="pass_fail">Pass/Fail</label>
                <select id="pass_fail" className="select" style={{ width: '100%' }} value={passFail} onChange={(e) => setPassFail(e.target.value)}>
                  <option value="">—</option>
                  <option value="PASS">PASS</option>
                  <option value="FAIL">FAIL</option>
                </select>
              </div>
            </div>
            <div className="field" style={{ marginTop: 8 }}>
              <label className="label" htmlFor="comments">Teacher comments</label>
              <textarea id="comments" className="input" style={{ width: '100%' }} rows={2} value={comments} onChange={(e) => setComments(e.target.value)} />
            </div>
            <button className="btn btn-primary" style={{ marginTop: 8 }} disabled={busy}>Record result</button>
          </form>
        </div>
      ) : null}
      {canUpdate ? (
        <div className="card" style={{ marginTop: 16 }}>
          <h3>Add note</h3>
          <div className="field">
            <label className="label" htmlFor="note">Note (max 2000)</label>
            <textarea id="note" className="input" style={{ width: '100%' }} rows={2} maxLength={2000} value={note} onChange={(e) => setNote(e.target.value)} />
            <button className="btn btn-secondary" style={{ marginTop: 8 }} disabled={busy || !note.trim()} onClick={() => run(() => api.addAssessmentNote(assessmentId ?? '', note.trim()), 'Note added').then(() => setNote(''))}>Add note</button>
          </div>
        </div>
      ) : null}
      {assessment.notes.length > 0 ? (
        <div className="card" style={{ marginTop: 16, padding: 0, overflow: 'hidden' }}>
          <h3 style={{ padding: 16, margin: 0 }}>Notes</h3>
          <table className="table">
            <tbody>
              {assessment.notes.map((n) => (
                <tr key={n.id}>
                  <td>{n.content}</td>
                  <td>{n.created_at ? new Date(n.created_at).toLocaleString() : '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  )
}
