import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type ClassItem } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// Classes list + lifecycle (is_active edge — certified ClassUpdate
// lifecycle; deactivation replaces delete; NO delete UI).

export default function ClassesList() {
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('classes.create') ?? false
  const canUpdate = user?.permissions?.includes('classes.update') ?? false
  const [classes, setClasses] = useState<ClassItem[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busyId, setBusyId] = useState<string | null>(null)

  const load = async () => {
    setError(null)
    const r = await api.listClasses()
    if (!r.ok) {
      setError(r.error?.message ?? 'Failed to load classes')
      return
    }
    setClasses(r.data ?? [])
  }

  useEffect(() => {
    void load()
  }, [])

  const setActive = async (cls: ClassItem, isActive: boolean) => {
    if (!isActive && !window.confirm(`Deactivate class ${cls.code}? The record remains and can be reactivated.`)) return
    setBusyId(cls.id); setError(null); setNotice(null)
    const r = await api.updateClass(cls.id, { is_active: isActive })
    setBusyId(null)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Class lifecycle update failed')
      return
    }
    setNotice(isActive ? 'Class reactivated' : 'Class deactivated')
    await load()
  }

  return (
    <div>
      <div className="card-header"><h1>Classes</h1></div>
      <div className="toolbar">
        <span className="text-muted">Program classes per academic year</span>
        {canCreate ? (
          <Link className="btn btn-primary" to="/classes/new">+ Add Class</Link>
        ) : null}
      </div>
      {notice ? <div className="alert alert-success">{notice}</div> : null}
      {error ? <ErrorState message={error} /> : null}
      {!classes && !error ? <LoadingState label="Loading classes…" /> : null}
      {classes && classes.length === 0 ? (
        <EmptyState title="No classes" hint={canCreate ? 'Add a class to begin.' : undefined} />
      ) : null}
      {classes && classes.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Code</th><th>Name</th><th>Capacity</th><th>Order</th><th>Status</th><th></th></tr>
            </thead>
            <tbody>
              {classes.map((c) => (
                <tr key={c.id}>
                  <td>{c.code}</td>
                  <td>{c.name}</td>
                  <td>{c.capacity}</td>
                  <td>{c.display_order}</td>
                  <td><StatusBadge status={c.is_active ? 'ACTIVE' : 'INACTIVE'} /></td>
                  <td style={{ whiteSpace: 'nowrap' }}>
                    {canUpdate ? <Link to={`/classes/${c.id}/edit`}>Edit</Link> : null}
                    {canUpdate ? (
                      <button
                        className="btn btn-secondary"
                        style={{ padding: '2px 8px', marginLeft: 6 }}
                        disabled={busyId === c.id}
                        onClick={() => void setActive(c, !c.is_active)}
                      >
                        {busyId === c.id ? 'Working…' : c.is_active ? 'Deactivate' : 'Reactivate'}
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
