import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type ReportConfig } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// ADR-045 T2 — generic list for Reports and Operational Forms.
// The two surfaces are DISTINCT business concepts (Q1/§3): reports
// present derived information; operational forms are printable workflow
// documents (e.g., an attendance sheet — never a database record).
export default function ConfigList({ category }: { category: 'reports' | 'operational-forms' }) {
  const { user } = useAuth()
  const perm = category === 'reports' ? 'report' : 'operational_form'
  const canCreate = user?.permissions?.includes(`${perm}.create`) ?? false
  const [items, setItems] = useState<ReportConfig[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const isReports = category === 'reports'
  const label = isReports ? 'Reports' : 'Operational Forms'
  const hint = isReports
    ? 'Reports present information derived from existing data'
    : 'Operational forms are printable workflow documents — never database records'

  useEffect(() => {
    const load = async () => {
      setError(null)
      const r = await api.get<ReportConfig[]>(`/api/v1/${category}`)
      if (!r.ok) {
        setError(r.error?.message ?? `Failed to load ${label.toLowerCase()}`)
        return
      }
      setItems(r.data ?? [])
    }
    void load()
  }, [category, label])

  const toggle = async (item: ReportConfig) => {
    if (!window.confirm(`${item.is_active ? 'Deactivate' : 'Activate'} ${item.name}?`)) return
    setBusy(true)
    const r = await api.put<ReportConfig>(`/api/v1/${category}/${item.id}`, { is_active: !item.is_active })
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Failed to update')
      return
    }
    setItems((prev) => (prev ?? []).map((x) => (x.id === r.data?.id ? r.data : x)))
  }

  return (
    <div>
      <div className="card-header"><h1>{label}</h1></div>
      <div className="toolbar">
        <span className="text-muted">{hint}</span>
        {canCreate ? (
          <Link className="btn btn-primary" to={`/${category}/new`}>+ New {isReports ? 'Report' : 'Form'}</Link>
        ) : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!items && !error ? <LoadingState label={`Loading ${label.toLowerCase()}…`} /> : null}
      {items && items.length === 0 ? (
        <EmptyState title={`No ${label.toLowerCase()}`} hint={canCreate ? 'Create one to begin.' : undefined} />
      ) : null}
      {items && items.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Code</th><th>Name</th><th>Data source</th><th>Template</th><th>Status</th><th></th></tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.id}>
                  <td>{item.code}</td>
                  <td>{item.name}</td>
                  <td>{item.data_source_code}</td>
                  <td>v{item.template_version}</td>
                  <td><StatusBadge status={item.is_active ? 'ACTIVE' : 'INACTIVE'} /></td>
                  <td>
                    <Link to={`/${category}/${item.id}/run`}>Run</Link>
                    <span className="sep"> · </span>
                    <Link to={`/${category}/${item.id}/edit`}>Edit</Link>
                    <span className="sep"> · </span>
                    <button className="linklike" disabled={busy} onClick={() => void toggle(item)}>
                      {item.is_active ? 'Deactivate' : 'Activate'}
                    </button>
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
