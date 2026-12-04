import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type Lesson, type TeacherRef } from '../api/client'
import { DetailItem, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { lessonDay, localTime } from '../api/lessonTime'

// LessonView — operational center for the lesson (Teaching v2 endpoints).
// Certified transitions (lesson_status.py): SCHEDULED→{IN_PROGRESS,
// CANCELLED, POSTPONED}; IN_PROGRESS→{COMPLETED, CANCELLED};
// POSTPONED→{SCHEDULED}. Teacher replacement + notes use the certified
// ReplaceTeacherRequest / AddLessonNoteRequest. Backend re-validates all.

export default function LessonView() {
  const { lessonId } = useParams<{ lessonId: string }>()
  const { user } = useAuth()
  const [lesson, setLesson] = useState<Lesson | null>(null)
  const [teachers, setTeachers] = useState<TeacherRef[]>([])
  const [teacherId, setTeacherId] = useState('')
  const [note, setNote] = useState('')
  const [rescheduleDate, setRescheduleDate] = useState('')
  const [rescheduleTime, setRescheduleTime] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [form, setForm] = useState({ topic: '', materials_covered: '' })
  const [notice, setNotice] = useState<string | null>(null)

  const canUpdate = user?.permissions?.includes('teaching.update') ?? false
  const canViewTeachers = user?.permissions?.includes('teachers.view') ?? false
  const canViewAttendance = user?.permissions?.includes('attendance.view') ?? false

  const load = async () => {
    if (!lessonId) return
    setError(null)
    const r = await api.get<Lesson>(`/api/v1/lessons/${lessonId}`)
    if (!r.ok || r.data == null) {
      setError(r.error?.message ?? 'Lesson not found')
      return
    }
    const data = r.data
    setLesson(data)
    if (data.topic) setForm((f) => ({ ...f, topic: data.topic ?? '' }))
    if (data.materials_covered) setForm((f) => ({ ...f, materials_covered: data.materials_covered ?? '' }))
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lessonId])

  useEffect(() => {
    if (!canUpdate || !canViewTeachers) return
    const loadTeachers = async () => {
      const t = await api.get<{ items: TeacherRef[] }>('/api/v1/teachers/')
      if (t.ok) setTeachers(t.data?.items ?? [])
    }
    void loadTeachers()
  }, [canUpdate, canViewTeachers])

  const start = async () => {
    if (!lessonId) return
    setBusy(true); setError(null); setNotice(null)
    const r = await api.post<Lesson>(`/api/v1/lessons/${lessonId}/start`)
    setBusy(false)
    if (!r.ok || r.data == null) { setError(r.error?.message ?? 'Failed to start lesson'); return }
    setLesson(r.data); setNotice('Lesson started')
  }

  const complete = async () => {
    if (!lessonId) return
    setBusy(true); setError(null); setNotice(null)
    const r = await api.post<Lesson>(`/api/v1/lessons/${lessonId}/complete`, {
      topic: form.topic,
      materials_covered: form.materials_covered,
    })
    setBusy(false)
    if (!r.ok || r.data == null) { setError(r.error?.message ?? 'Failed to complete lesson'); return }
    setLesson(r.data); setNotice('Lesson completed')
  }

  const cancel = async () => {
    if (!lessonId) return
    if (!window.confirm('Cancel this lesson? This is final.')) return
    const reason = window.prompt('Reason (optional)') ?? undefined
    setBusy(true); setError(null); setNotice(null)
    const r = await api.cancelLesson(lessonId, reason)
    setBusy(false)
    if (!r.ok || !r.data) { setError(r.error?.message ?? 'Failed to cancel lesson'); return }
    setLesson(r.data); setNotice('Lesson cancelled')
  }

  const postpone = async () => {
    if (!lessonId) return
    const reason = window.prompt('Reason (optional)') ?? undefined
    setBusy(true); setError(null); setNotice(null)
    const r = await api.postponeLesson(lessonId, reason)
    setBusy(false)
    if (!r.ok || !r.data) { setError(r.error?.message ?? 'Failed to postpone lesson'); return }
    setLesson(r.data); setNotice('Lesson postponed')
  }

  const reschedule = async () => {
    if (!lessonId) return
    if (!rescheduleDate || !rescheduleTime) {
      setError('Date and start time are required to reschedule.')
      return
    }
    setBusy(true); setError(null); setNotice(null)
    const r = await api.rescheduleLesson(lessonId, rescheduleDate, rescheduleTime)
    setBusy(false)
    if (!r.ok || !r.data) { setError(r.error?.message ?? 'Failed to reschedule lesson'); return }
    setLesson(r.data); setNotice('Lesson rescheduled (SCHEDULED)')
  }

  const replaceTeacher = async () => {
    if (!lessonId) return
    const teacher = teachers.find((t) => t.id === teacherId)
    if (!teacher) { setError('Select a teacher first.'); return }
    setBusy(true); setError(null); setNotice(null)
    const r = await api.replaceLessonTeacher(lessonId, teacher.id, `${teacher.first_name} ${teacher.last_name}`.trim())
    setBusy(false)
    if (!r.ok || !r.data) { setError(r.error?.message ?? 'Failed to change teacher'); return }
    setLesson(r.data); setNotice('Teacher updated')
  }

  const addNote = async () => {
    if (!lessonId) return
    if (!note.trim()) { setError('Note cannot be empty.'); return }
    setBusy(true); setError(null); setNotice(null)
    const r = await api.addLessonNote(lessonId, note.trim())
    setBusy(false)
    if (!r.ok || !r.data) { setError(r.error?.message ?? 'Failed to add note'); return }
    setLesson(r.data); setNote(''); setNotice('Note added')
  }

  if (error) return <ErrorState message={error} />
  if (!lesson) return <LoadingState label="Loading lesson…" />

  return (
    <div>
      <div className="toolbar" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Link to="/lessons">← Lessons</Link>
        {canViewAttendance ? (
          <Link
            className="btn btn-secondary"
            to={`/attendance/workspace?group_id=${lesson.group_id}&date=${lessonDay(lesson)}&time=${localTime(lesson.start_time)}`}
          >
            Take Attendance
          </Link>
        ) : null}
      </div>
      <h1 style={{ marginTop: 8 }}>Lesson {lesson.lesson_number}</h1>
      {notice ? <div className="alert alert-success">{notice}</div> : null}
      <div className="card">
        <div className="detail-grid">
          <DetailItem label="Group" value={lesson.group_id} />
          <DetailItem label="Status" value={<StatusBadge status={lesson.status} />} />
          <DetailItem label="Teacher" value={lesson.substitute_teacher_name ? `${lesson.teacher_name || lesson.teacher_id} (substitute: ${lesson.substitute_teacher_name})` : lesson.teacher_name || lesson.teacher_id} />
          <DetailItem label="Date" value={lesson.date ? new Date(lesson.date).toLocaleDateString() : '—'} />
          <DetailItem label="Topic" value={lesson.topic} />
          <DetailItem label="Materials" value={lesson.materials_covered} />
          <DetailItem label="Notes" value={lesson.teacher_notes} />
          <DetailItem label="Postponement" value={lesson.postponement_reason} />
          <DetailItem label="Cancellation" value={lesson.cancellation_reason} />
        </div>
      </div>
      {canUpdate && lesson.status !== 'COMPLETED' && lesson.status !== 'CANCELLED' ? (
        <div className="card" style={{ marginTop: 16 }}>
          <h3>{lesson.status === 'IN_PROGRESS' ? 'Complete lesson' : 'Lesson actions'}</h3>
          {lesson.status === 'SCHEDULED' || lesson.status === 'POSTPONED' ? (
            <button className="btn btn-primary" disabled={busy} onClick={start}>
              {busy ? 'Working…' : 'Start lesson'}
            </button>
          ) : null}
          {lesson.status === 'IN_PROGRESS' ? (
            <div style={{ marginTop: 8 }}>
              <div className="field">
                <label className="label" htmlFor="topic">Topic</label>
                <input id="topic" className="input" style={{ width: '100%' }} value={form.topic} onChange={(e) => setForm({ ...form, topic: e.target.value })} />
              </div>
              <div className="field">
                <label className="label" htmlFor="materials">Materials covered</label>
                <textarea id="materials" className="input" style={{ width: '100%' }} rows={3} value={form.materials_covered} onChange={(e) => setForm({ ...form, materials_covered: e.target.value })} />
              </div>
              <button className="btn btn-primary" disabled={busy || !form.topic || !form.materials_covered} onClick={complete}>
                {busy ? 'Working…' : 'Complete lesson'}
              </button>
            </div>
          ) : null}
          <div className="toolbar" style={{ marginTop: 12, padding: 0 }}>
            {lesson.status === 'SCHEDULED' || lesson.status === 'IN_PROGRESS' ? (
              <button className="btn btn-secondary" disabled={busy} onClick={cancel}>Cancel lesson</button>
            ) : null}
            {lesson.status === 'SCHEDULED' ? (
              <button className="btn btn-secondary" disabled={busy} onClick={postpone}>Postpone</button>
            ) : null}
            {lesson.status === 'POSTPONED' ? (
              <>
                <input className="input" type="date" aria-label="Reschedule date" value={rescheduleDate} onChange={(e) => setRescheduleDate(e.target.value)} />
                <input className="input" type="datetime-local" aria-label="Reschedule time" value={rescheduleTime} onChange={(e) => setRescheduleTime(e.target.value)} />
                <button className="btn btn-secondary" disabled={busy} onClick={reschedule}>Reschedule</button>
              </>
            ) : null}
          </div>
        </div>
      ) : null}
      {canUpdate ? (
        <div className="card" style={{ marginTop: 16 }}>
          <h3>Teacher & notes</h3>
          {canViewTeachers ? (
            <div className="toolbar" style={{ padding: 0 }}>
              <select className="select" aria-label="Teacher" value={teacherId} onChange={(e) => setTeacherId(e.target.value)}>
                <option value="">Select teacher</option>
                {teachers.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.first_name} {t.last_name}{t.employee_code ? ` · ${t.employee_code}` : ''}
                  </option>
                ))}
              </select>
              <button className="btn btn-secondary" disabled={busy || !teacherId} onClick={replaceTeacher}>Change teacher</button>
            </div>
          ) : null}
          <div className="field" style={{ marginTop: 8 }}>
            <label className="label" htmlFor="note">Add note</label>
            <textarea id="note" className="input" style={{ width: '100%' }} rows={2} maxLength={1000} value={note} onChange={(e) => setNote(e.target.value)} />
            <button className="btn btn-secondary" style={{ marginTop: 8 }} disabled={busy || !note.trim()} onClick={addNote}>Add note</button>
          </div>
        </div>
      ) : null}
    </div>
  )
}
