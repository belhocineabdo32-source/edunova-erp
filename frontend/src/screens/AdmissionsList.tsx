import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type AdmissionRequest } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// Admissions list — certified Admission BC surface (GET /admission-requests,
// admission.view). Cancel (NEW → CANCELLED terminal) is exposed with
// confirmation; the certified cancel endpoint takes NO body.

export default function AdmissionsList() {
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('admission.create') ?? false
  const canCancel = user?.permissions?.includes('admission.cancel') ?? false
  const [items, setItems] = useState<AdmissionRequest[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busyId, setBusyId] = useState<string | null>(null)

  const load = async () => {
    setError(null)
    const r = await api.listAdmissions()
    if (!r.ok) {
      setError(r.error?.message ?? 'Failed to load admissions')
      return
    }
    setItems(r.data ?? [])
  }

  useEffect(() => {
    void load()
  }, [])

  const cancel = async (a: AdmissionRequest) => {
    if (!window.confirm(`Cancel admission for ${a.first_name} ${a.last_name}? This closes the record permanently.`)) return
    setBusyId(a.id); setError(null); setNotice(null)
    const r = await api.cancelAdmission(a.id)
    setBusyId(null)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Cancellation failed')
      return
    }
    setNotice('Admission cancelled')
    await load()
  }

  return (
    <div>
      <div className="card-header"><h1>Admissions</h1></div>
      <div className="toolbar">
        <span className="text-muted">Admission requests (NEW → ENROLLED / CANCELLED)</span>
        {canCreate ? (
          <Link className="btn btn-primary" to="/admissions/new">+ New Admission</Link>
        ) : null}
      </div>
      {notice ? <div className="alert alert-success">{notice}</div> : null}
      {error ? <ErrorState message={error} /> : null}
      {!items && !error ? <LoadingState label="Loading admissions…" /> : null}
      {items && items.length === 0 ? (
        <EmptyState title="No admission requests" hint={canCreate ? 'Create an admission request to begin.' : undefined} />
      ) : null}
      {items && items.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Applicant</th><th>Email</th><th>Status</th><th>Created</th><th></th></tr>
            </thead>
            <tbody>
              {items.map((a) => (
                <tr key={a.id}>
                  <td>{a.first_name} {a.last_name}</td>
                  <td>{a.email ?? '—'}</td>
                  <td><StatusBadge status={a.status} /></td>
                  <td>{a.created_at ? new Date(a.created_at).toLocaleDateString() : '—'}</td>
                  <td style={{ whiteSpace: 'nowrap' }}>
                    <Link to={`/admissions/${a.id}`}>View</Link>
                    {canCancel && a.status === 'NEW' ? (
                      <button
                        className="btn btn-secondary"
                        style={{ padding: '2px 8px', marginLeft: 6 }}
                        disabled={busyId === a.id}
                        onClick={() => void cancel(a)}
                      >
                        {busyId === a.id ? 'Working…' : 'Cancel'}
                      </button>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  )
}
