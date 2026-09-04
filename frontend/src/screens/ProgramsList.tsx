import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Program } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// Academic Configuration — Programs (ADR-031 Program BC).
// Program = the teaching program / method / methodology used for a subject
// (e.g., Family and Friends, Beehive, Édito). Lifecycle: is_active boolean
// ONLY (no status enum). Deletion uses the existing backend guard — a
// program referenced by curricula/enrollments/groups returns 409 and the
// backend error is surfaced as-is (no cascade, no bypass).
// Each program drills into its Curricula (Phase 1: Program → 0..N Curriculum).
//
// ACT-23 (ADR-033 §20.6/§20.8): the Placement test column displays the one
// released Program flag. It is a declaration, not a gate — a program that
// requires a placement test still deactivates and still deletes here, because
// §20.7 puts the only authorized gate on Admission's own Confirm command.
export default function ProgramsList() {
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('programs.create') ?? false
  const canUpdate = user?.permissions?.includes('programs.update') ?? false
  const canDelete = user?.permissions?.includes('programs.delete') ?? false
  const canViewCurricula = user?.permissions?.includes('curriculum.view') ?? false
  const [programs, setPrograms] = useState<Program[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const r = await api.get<Program[]>('/api/v1/programs')
      if (!r.ok) {
        setError(r.error?.message ?? 'Failed to load programs')
        return
      }
      setPrograms(r.data ?? [])
    }
    void load()
  }, [])

  const toggle = async (p: Program) => {
    const next = !p.is_active
    if (!window.confirm(`${next ? 'Activate' : 'Deactivate'} program ${p.code}?`)) return
    setBusy(true)
    const r = await api.put<Program>(`/api/v1/programs/${p.id}`, { is_active: next })
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Failed to update program')
      return
    }
    setPrograms((prev) => (prev ?? []).map((x) => (x.id === r.data?.id ? r.data : x)))
  }

  const remove = async (p: Program) => {
    if (!window.confirm(`Delete program ${p.code}? This is refused when the program is referenced by curricula, enrollments or groups.`)) return
    setBusy(true)
    const r = await api.delete(`/api/v1/programs/${p.id}`)
    setBusy(false)
    if (!r.ok) {
      setError(r.error?.message ?? 'Failed to delete program')
      return
    }
    setPrograms((prev) => (prev ?? []).filter((x) => x.id !== p.id))
  }

  return (
    <div>
      <div className="card-header"><h1>Programs</h1></div>
      <div className="toolbar">
        <span className="text-muted">Teaching programs / methods — each program holds its own curricula</span>
        {canCreate ? (
          <Link className="btn btn-primary" to="/programs/new">+ Add Program</Link>
        ) : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!programs && !error ? <LoadingState label="Loading programs…" /> : null}
      {programs && programs.length === 0 ? (
        <EmptyState title="No programs" hint={canCreate ? 'Add the first program to begin.' : undefined} />
      ) : null}
      {programs && programs.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Code</th><th>Name</th><th>Order</th><th>Status</th><th>Placement test</th><th></th></tr>
            </thead>
            <tbody>
              {programs.map((p) => (
                <tr key={p.id}>
                  <td>{p.code}</td>
                  <td>{p.name}</td>
                  <td>{p.display_order}</td>
                  <td><StatusBadge status={p.is_active ? 'ACTIVE' : 'INACTIVE'} /></td>
                  <td>{p.requires_placement_test ? 'Required' : '—'}</td>
                  <td>
                    {canViewCurricula ? <Link to={`/programs/${p.id}/curricula`}>Curricula →</Link> : null}
                    {canUpdate ? <span className="sep"> · </span> : null}
                    {canUpdate ? <Link to={`/programs/${p.id}/edit`}>Edit</Link> : null}
                    {canUpdate ? <span className="sep"> · </span> : null}
                    {canUpdate ? (
                      <button className="linklike" disabled={busy} onClick={() => void toggle(p)}>
                        {p.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    ) : null}
                    {canDelete ? <span className="sep"> · </span> : null}
                    {canDelete ? (
                      <button className="linklike" disabled={busy} onClick={() => void remove(p)}>Delete</button>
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
