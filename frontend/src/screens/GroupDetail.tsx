import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type Group, type Lesson, type Enrollment } from '../api/client'
import { DetailItem, EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// Certified group lifecycle matrix mirror (ADR-030 §5 — UI gating only;
// backend re-validates every transition). ARCHIVED is terminal.
const GROUP_TRANSITIONS: Record<string, string[]> = {
  PLANNING: ['OPEN'],
  OPEN: ['ACTIVE', 'COMPLETED'],
  ACTIVE: ['PAUSED', 'COMPLETED'],
  PAUSED: ['ACTIVE', 'COMPLETED'],
  COMPLETED: ['ARCHIVED'],
  ARCHIVED: [],
}

export default function GroupDetail() {
  const { groupId } = useParams<{ groupId: string }>()
  const { user } = useAuth()
  const canUpdate = user?.permissions?.includes('groups.update') ?? false
  const [group, setGroup] = useState<Group | null>(null)
  const [lessons, setLessons] = useState<Lesson[] | null>(null)
  const [enrollments, setEnrollments] = useState<Enrollment[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!groupId) return
    const load = async () => {
      setError(null)
      const g = await api.get<Group>(`/api/v1/groups/${groupId}`)
      if (!g.ok || !g.data) {
        setError(g.error?.message ?? 'Group not found')
        return
      }
      setGroup(g.data)
      // GET /lessons and GET /enrollments return list[...] JSON arrays
      // (backend response_model). Array.isArray guards against any 200
      // payload that is not the expected list (never crashes the screen —
      // an unexpected shape degrades to "no rows").
      const l = await api.get<Lesson[]>('/api/v1/lessons', { group_id: groupId })
      if (l.ok) setLessons(Array.isArray(l.data) ? l.data : [])
      // Enrollments endpoint supports student_id/status filters but not group_id —
      // fetch all and filter client-side (bounded pilot data).
      const e = await api.get<Enrollment[]>('/api/v1/enrollments')
      if (e.ok) {
        const all = Array.isArray(e.data) ? e.data : []
        setEnrollments(all.filter((enr) => enr.group_id === groupId || enr.current_group_id === groupId))
      }
    }
    void load()
  }, [groupId])

  const transition = async (target: string) => {
    if (!groupId) return
    if ((target === 'COMPLETED' || target === 'ARCHIVED') && !window.confirm(`Move this group to ${target}? ${target === 'ARCHIVED' ? 'Archiving is final.' : ''}`)) {
      return
    }
    setError(null)
    const r = await api.transitionGroup(groupId, target as 'PLANNING' | 'OPEN' | 'ACTIVE' | 'PAUSED' | 'COMPLETED' | 'ARCHIVED')
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Group transition failed')
      return
    }
    setGroup(r.data)
  }

  if (error) return <ErrorState message={error} />
  if (!group) return <LoadingState label="Loading group…" />

  return (
    <div>
      <Link to="/groups">← Groups</Link>
      <div className="toolbar" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 8 }}>
        <h1 style={{ margin: 0 }}>{group.name}</h1>
        {canUpdate ? (
          <Link className="btn btn-secondary" to={`/groups/${group.id}/edit`}>Edit</Link>
        ) : null}
      </div>
      <div className="card">
        <div className="detail-grid">
          <DetailItem label="Code" value={group.code} />
          <DetailItem label="Status" value={<StatusBadge status={group.status} />} />
          <DetailItem label="Capacity" value={`${group.min_capacity}–${group.max_capacity}`} />
          <DetailItem label="Branch" value={group.branch} />
        </div>
        {canUpdate && (GROUP_TRANSITIONS[group.status ?? ''] ?? []).length > 0 ? (
          <div className="toolbar" style={{ marginTop: 12, padding: 0 }}>
            {(GROUP_TRANSITIONS[group.status ?? ''] ?? []).map((target) => (
              <button key={target} className="btn btn-secondary" onClick={() => void transition(target)}>
                → {target}
              </button>
            ))}
          </div>
        ) : null}
      </div>
      <h2 style={{ marginTop: 24 }}>Lessons</h2>
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        {lessons && lessons.length === 0 ? <EmptyState title="No lessons for this group" /> : (
          <table className="table">
            <thead>
              <tr><th>#</th><th>Topic</th><th>Status</th><th></th></tr>
            </thead>
            <tbody>
              {(lessons ?? []).map((l) => (
                <tr key={l.id}>
                  <td>{l.lesson_number}</td>
                  <td>{l.topic ?? '—'}</td>
                  <td><StatusBadge status={l.status} /></td>
                  <td><Link to={`/lessons/${l.id}`}>Open</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      <h2 style={{ marginTop: 24 }}>Students</h2>
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        {enrollments && enrollments.length === 0 ? <EmptyState title="No enrollments in this group" /> : (
          <table className="table">
            <thead>
              <tr><th>Enrollment</th><th>Student</th><th>Status</th></tr>
            </thead>
            <tbody>
              {(enrollments ?? []).map((enr) => (
                <tr key={enr.id}>
                  <td>{enr.id}</td>
                  <td>{enr.student_id}</td>
                  <td><StatusBadge status={enr.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
