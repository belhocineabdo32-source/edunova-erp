import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Subject } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// Academic Configuration — Subjects (ADR-036 Subject BC).
// Subject = the academic subject/domain taught (e.g., English, Mathematics).
// Lifecycle: is_active boolean ONLY — deactivation replaces delete
// (ADR-036 R-1); there is NO delete action or endpoint. The backend
// refuses deactivation (409) when the subject is referenced by live
// enrollments/groups — the error is surfaced as-is.
export default function SubjectsList() {
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('subjects.create') ?? false
  const canUpdate = user?.permissions?.includes('subjects.update') ?? false
  const [subjects, setSubjects] = useState<Subject[] | null>(null)
  const [search, setSearch] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const r = await api.get<Subject[]>('/api/v1/subjects')
      if (!r.ok) {
        setError(r.error?.message ?? 'Failed to load subjects')
        return
      }
      setSubjects(r.data ?? [])
    }
    void load()
  }, [])

  const toggle = async (s: Subject) => {
    const next = !s.is_active
    if (!window.confirm(`${next ? 'Activate' : 'Deactivate'} subject ${s.code}?`)) return
    setBusy(true)
    const r = await api.put<Subject>(`/api/v1/subjects/${s.id}`, { is_active: next })
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Failed to update subject')
      return
    }
    setSubjects((prev) => (prev ?? []).map((x) => (x.id === r.data?.id ? r.data : x)))
  }

  const filteredSubjects = useMemo(() => {
    const needle = search.trim().toLowerCase()
    if (!needle) return subjects ?? []
    return (subjects ?? []).filter((s) =>
      `${s.code} ${s.name}`.toLowerCase().includes(needle),
    )
  }, [subjects, search])

  return (
    <div>
      <div className="card-header"><h1>Subjects</h1></div>
      <div className="toolbar">
        <span className="text-muted">Academic subjects taught at the school</span>
        <input
          id="subject-search"
          className="input"
          type="search"
          placeholder="Search code or name"
          aria-label="Search subjects"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          style={{ maxWidth: 260 }}
        />
        {canCreate ? (
          <Link className="btn btn-primary" to="/subjects/new">+ Add Subject</Link>
        ) : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!subjects && !error ? <LoadingState label="Loading subjects…" /> : null}
      {subjects && subjects.length === 0 ? (
        <EmptyState title="No subjects" hint={canCreate ? 'Add the first subject to begin.' : undefined} />
      ) : null}
      {subjects && subjects.length > 0 && filteredSubjects.length === 0 ? (
        <EmptyState title="No subjects match the search" hint="Clear the search to see every subject." />
      ) : null}
      {filteredSubjects.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Code</th><th>Name</th><th>Order</th><th>Status</th><th></th></tr>
            </thead>
            <tbody>
              {filteredSubjects.map((s) => (
                <tr key={s.id}>
                  <td>{s.icon ? `${s.icon} ` : ''}{s.code}</td>
                  <td>{s.name}</td>
                  <td>{s.display_order}</td>
                  <td><StatusBadge status={s.is_active ? 'ACTIVE' : 'INACTIVE'} /></td>
                  <td>
                    <Link to={`/programs?subject_id=${s.id}`}>Programs →</Link>
                    {canUpdate ? <span className="sep"> · </span> : null}
                    {canUpdate ? <Link to={`/subjects/${s.id}/edit`}>Edit</Link> : null}
                    {canUpdate ? <span className="sep"> · </span> : null}
                    {canUpdate ? (
                      <button className="linklike" disabled={busy} onClick={() => void toggle(s)}>
                        {s.is_active ? 'Deactivate' : 'Activate'}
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
