import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Lesson } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

export default function LessonsList() {
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('teaching.create') ?? false
  const [lessons, setLessons] = useState<Lesson[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [statusFilter, setStatusFilter] = useState('')

  const load = async (status: string) => {
    setError(null)
    setLessons(null)
    const r = await api.get<Lesson[]>('/api/v1/lessons', { status: status || undefined })
    if (!r.ok) { setError(r.error?.message ?? 'Failed to load lessons'); return }
    setLessons(r.data ?? [])
  }

  useEffect(() => {
    void load(statusFilter)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter])

  return (
    <div>
      <div className="card-header"><h1>Lessons</h1></div>
      <div className="toolbar">
        <select className="select" aria-label="Filter by status" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="">All statuses</option>
          <option value="SCHEDULED">SCHEDULED</option>
          <option value="IN_PROGRESS">IN_PROGRESS</option>
          <option value="COMPLETED">COMPLETED</option>
          <option value="CANCELLED">CANCELLED</option>
          <option value="POSTPONED">POSTPONED</option>
        </select>
        {canCreate ? (
          <Link className="btn btn-primary" to="/lessons/new">+ Schedule Lesson</Link>
        ) : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!lessons && !error ? <LoadingState label="Loading lessons…" /> : null}
      {lessons && lessons.length === 0 ? <EmptyState title="No lessons" /> : null}
      {lessons && lessons.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>#</th><th>Group</th><th>Topic</th><th>Status</th><th>Teacher</th><th></th></tr>
            </thead>
            <tbody>
              {lessons.map((l) => (
                <tr key={l.id}>
                  <td>{l.lesson_number}</td>
                  <td>{l.group_id}</td>
                  <td>{l.topic ?? '—'}</td>
                  <td><StatusBadge status={l.status} /></td>
                  <td>{l.teacher_name || l.teacher_id || '—'}</td>
                  <td><Link to={`/lessons/${l.id}`}>Open</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  )
}
