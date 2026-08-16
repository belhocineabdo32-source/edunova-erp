import { useEffect, useState } from 'react'
import { useAuth } from '../auth/AuthContext'
import { api, type Student, type Group, type Lesson } from '../api/client'

// Dashboard = navigation/overview shell ONLY (ADR-043). No Reports logic.
export default function Dashboard() {
  const { user, isAuthenticated } = useAuth()
  const [counts, setCounts] = useState<{ students: number; groups: number; lessons: number } | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!isAuthenticated) return
    const load = async () => {
      const canStudents = user?.permissions?.includes('students.view')
      const canGroups = user?.permissions?.includes('groups.view')
      const canLessons = user?.permissions?.includes('teaching.view')
      const [s, g, l] = await Promise.all([
        canStudents ? api.get<Student[]>('/api/v1/students') : Promise.resolve(null),
        canGroups ? api.get<Group[]>('/api/v1/groups') : Promise.resolve(null),
        canLessons ? api.get<Lesson[]>('/api/v1/lessons') : Promise.resolve(null),
      ])
      if (s && !s.ok) { setError(s.error?.message ?? 'Failed to load students'); return }
      if (g && !g.ok) { setError(g.error?.message ?? 'Failed to load groups'); return }
      if (l && !l.ok) { setError(l.error?.message ?? 'Failed to load lessons'); return }
      setCounts({
        students: s?.data?.length ?? 0,
        groups: g?.data?.length ?? 0,
        lessons: l?.data?.length ?? 0,
      })
    }
    void load()
  }, [isAuthenticated, user?.permissions])

  return (
    <div>
      <h1>Dashboard</h1>
      <p style={{ color: 'var(--color-text-muted)' }}>
        Welcome{user?.username ? `, ${user.username}` : ''}. This shell provides quick access to the pilot
        modules. Reports are not part of the pilot.
      </p>
      {error ? <div className="alert alert-error">{error}</div> : null}
      <div className="detail-grid" style={{ marginTop: 16 }}>
        {counts ? (
          <>
            {counts.students !== null && (
              <div className="card"><div className="card-title">Students</div><p style={{ fontSize: '2rem', fontWeight: 700 }}>{counts.students}</p></div>
            )}
            {counts.groups !== null && (
              <div className="card"><div className="card-title">Groups</div><p style={{ fontSize: '2rem', fontWeight: 700 }}>{counts.groups}</p></div>
            )}
            {counts.lessons !== null && (
              <div className="card"><div className="card-title">Lessons</div><p style={{ fontSize: '2rem', fontWeight: 700 }}>{counts.lessons}</p></div>
            )}
          </>
        ) : (
          <div className="card"><div className="card-title">Loading overview…</div></div>
        )}
      </div>
    </div>
  )
}
