import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Assessment } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// Assessments list — certified surface (GET /assessments, assessment.view).

export default function AssessmentsList() {
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('assessment.create') ?? false
  const [items, setItems] = useState<Assessment[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const r = await api.listAssessments()
      if (!r.ok) {
        setError(r.error?.message ?? 'Failed to load assessments')
        return
      }
      setItems(r.data ?? [])
    }
    void load()
  }, [])

  return (
    <div>
      <div className="card-header"><h1>Assessments</h1></div>
      <div className="toolbar">
        <span className="text-muted">Assessment lifecycle: SCHEDULED → IN_PROGRESS → COMPLETED → PUBLISHED</span>
        {canCreate ? (
          <Link className="btn btn-primary" to="/assessments/new">+ New Assessment</Link>
        ) : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!items && !error ? <LoadingState label="Loading assessments…" /> : null}
      {items && items.length === 0 ? (
        <EmptyState title="No assessments" hint={canCreate ? 'Create an assessment to begin.' : undefined} />
      ) : null}
      {items && items.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Program</th><th>Level</th><th>Status</th><th>Scheduled</th><th>Results</th><th></th></tr>
            </thead>
            <tbody>
              {items.map((a) => (
                <tr key={a.id}>
                  <td>{a.program_id.slice(0, 8)}</td>
                  <td>{a.level_id.slice(0, 8)}</td>
                  <td><StatusBadge status={a.status} /></td>
                  <td>{a.scheduled_date ?? '—'}</td>
                  <td>{a.results.length}</td>
                  <td><Link to={`/assessments/${a.id}`}>View</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  )
}
