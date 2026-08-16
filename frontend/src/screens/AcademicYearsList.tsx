import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type AcademicYear } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

export default function AcademicYearsList() {
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('academic_years.create') ?? false
  const canUpdate = user?.permissions?.includes('academic_years.update') ?? false
  const [years, setYears] = useState<AcademicYear[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const r = await api.listAcademicYears()
      if (!r.ok) {
        setError(r.error?.message ?? 'Failed to load academic years')
        return
      }
      setYears(r.data ?? [])
    }
    void load()
  }, [])

  return (
    <div>
      <div className="card-header"><h1>Academic Years</h1></div>
      <div className="toolbar">
        <span className="text-muted">School calendar years</span>
        {canCreate ? (
          <Link className="btn btn-primary" to="/academic-years/new">+ Add Year</Link>
        ) : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!years && !error ? <LoadingState label="Loading academic years…" /> : null}
      {years && years.length === 0 ? (
        <EmptyState title="No academic years" hint={canCreate ? 'Add an academic year to begin.' : undefined} />
      ) : null}
      {years && years.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Name</th><th>Starts</th><th>Ends</th><th>Status</th><th>Current</th><th></th></tr>
            </thead>
            <tbody>
              {years.map((y) => (
                <tr key={y.id}>
                  <td>{y.name}</td>
                  <td>{y.start_date}</td>
                  <td>{y.end_date}</td>
                  <td><StatusBadge status={y.status} /></td>
                  <td>{y.is_current ? '✓' : '—'}</td>
                  <td>{canUpdate ? <Link to={`/academic-years/${y.id}/edit`}>Edit</Link> : null}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  )
}
