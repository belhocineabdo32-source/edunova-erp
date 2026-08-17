import { useEffect, useState, type FormEvent } from 'react'
import { api, type RoleAssignmentInfo, type RoleInfo } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'

// Identity Administration — Roles (super_admin console).
// List is available to authenticated users; create/delete/assign/revoke are
// super_admin-gated BY THE BACKEND (existing gate — 403s surfaced). Role
// assignments cannot be listed per user by the current API: revoke needs an
// assignment id, so the screen keeps assignments made in this session and
// also accepts a known assignment id explicitly.
export default function IdentityRoles() {
  const [roles, setRoles] = useState<RoleInfo[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [assignments, setAssignments] = useState<RoleAssignmentInfo[]>([])

  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [assignUserId, setAssignUserId] = useState('')
  const [assignRoleId, setAssignRoleId] = useState('')
  const [assignTenantId, setAssignTenantId] = useState('')
  const [revokeId, setRevokeId] = useState('')

  const load = async () => {
    setError(null)
    const r = await api.get<{ roles: RoleInfo[] }>('/api/v1/roles')
    if (!r.ok) {
      setError(r.error?.message ?? 'Failed to load roles')
      return
    }
    setRoles(r.data?.roles ?? [])
  }

  useEffect(() => {
    void load()
  }, [])

  const createRole = async (e: FormEvent) => {
    e.preventDefault()
    if (!name.trim()) return
    setBusy(true)
    setError(null)
    setNotice(null)
    const r = await api.post<RoleInfo>('/api/v1/roles', {
      name: name.trim(),
      description: description.trim() || undefined,
    })
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.status === 403 ? 'Unauthorized — role management requires the super admin role' : r.error?.message ?? 'Failed to create role')
      return
    }
    setNotice(`Role "${r.data.name}" created`)
    setName('')
    setDescription('')
    void load()
  }

  const deleteRole = async (role: RoleInfo) => {
    if (!window.confirm(`Delete role "${role.name}"?`)) return
    setBusy(true)
    setError(null)
    setNotice(null)
    const r = await api.delete(`/api/v1/roles/${role.id}`)
    setBusy(false)
    if (!r.ok) {
      setError(r.status === 403 ? 'Unauthorized — role management requires the super admin role' : r.error?.message ?? 'Failed to delete role')
      return
    }
    setNotice(`Role "${role.name}" deleted`)
    void load()
  }

  const assignRole = async (e: FormEvent) => {
    e.preventDefault()
    if (!assignUserId.trim() || !assignRoleId.trim()) return
    setBusy(true)
    setError(null)
    setNotice(null)
    const r = await api.post<RoleAssignmentInfo>('/api/v1/roles/assign', {
      user_id: assignUserId.trim(),
      role_id: assignRoleId.trim(),
      tenant_id: assignTenantId.trim() || undefined,
    })
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.status === 403 ? 'Unauthorized — role management requires the super admin role' : r.error?.message ?? 'Failed to assign role')
      return
    }
    const assignment = r.data
    setAssignments((prev) => [assignment, ...prev])
    setNotice(`Role assigned (assignment ${assignment.id.slice(0, 8)}…)`)
    setAssignUserId('')
    setAssignTenantId('')
  }

  const revokeAssignment = async (assignmentId: string) => {
    setBusy(true)
    setError(null)
    setNotice(null)
    const r = await api.post('/api/v1/roles/revoke', { assignment_id: assignmentId })
    setBusy(false)
    if (!r.ok) {
      setError(r.status === 403 ? 'Unauthorized — role management requires the super admin role' : r.error?.message ?? 'Failed to revoke assignment')
      return
    }
    setAssignments((prev) => prev.map((a) => (a.id === assignmentId ? { ...a, is_active: false } : a)))
    setNotice(`Assignment ${assignmentId.slice(0, 8)}… revoked`)
  }

  return (
    <div>
      <div className="card-header"><h1>Identity · Roles</h1></div>
      <div className="toolbar"><span className="text-muted">Role definitions and assignments. Writes require the super admin role (enforced server-side).</span></div>
      {error ? <ErrorState message={error} /> : null}
      {notice ? <div className="text-muted" role="status">{notice}</div> : null}

      <div className="card" style={{ padding: 0, overflow: 'hidden', marginTop: 12 }}>
        {roles === null && !error ? <LoadingState label="Loading roles…" /> : null}
        {roles && roles.length === 0 ? <EmptyState title="No roles" /> : null}
        {roles && roles.length > 0 ? (
          <table className="table">
            <thead>
              <tr><th>Role</th><th>Scope</th><th>System</th><th>Permissions</th><th></th></tr>
            </thead>
            <tbody>
              {roles.map((r) => (
                <tr key={r.id}>
                  <td title={r.id}><strong>{r.name}</strong>{r.description ? <div className="text-muted">{r.description}</div> : null}</td>
                  <td>{r.tenant_id ?? 'global'}</td>
                  <td>{r.is_system ? '🔒 system' : <StatusBadge status="CUSTOM" />}</td>
                  <td title={(r.permissions ?? []).join(', ')}>{(r.permissions ?? []).length} codes</td>
                  <td>
                    {!r.is_system ? (
                      <button className="btn btn-secondary" disabled={busy} onClick={() => void deleteRole(r)}>Delete</button>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : null}
      </div>

      <div className="card" style={{ marginTop: 12 }}>
        <h2 style={{ fontSize: '1rem' }}>Create role</h2>
        <form onSubmit={(e) => void createRole(e)} style={{ display: 'grid', gap: 8, maxWidth: 420 }}>
          <input type="text" required placeholder="Role name" aria-label="Role name" value={name} onChange={(e) => setName(e.target.value)} />
          <input type="text" placeholder="Description (optional)" aria-label="Role description" value={description} onChange={(e) => setDescription(e.target.value)} />
          <button className="btn btn-primary" disabled={busy}>{busy ? 'Working…' : 'Create role'}</button>
        </form>
      </div>

      <div className="card" style={{ marginTop: 12 }}>
        <h2 style={{ fontSize: '1rem' }}>Assign role</h2>
        <p className="text-muted">The API does not list assignments per user — keep the assignment id to revoke later.</p>
        <form onSubmit={(e) => void assignRole(e)} style={{ display: 'grid', gap: 8, maxWidth: 420 }}>
          <input type="text" required placeholder="User ID" aria-label="User ID" value={assignUserId} onChange={(e) => setAssignUserId(e.target.value)} />
          <input type="text" required placeholder="Role ID" aria-label="Role ID" value={assignRoleId} onChange={(e) => setAssignRoleId(e.target.value)} />
          <input type="text" placeholder="Tenant ID (optional)" aria-label="Tenant ID" value={assignTenantId} onChange={(e) => setAssignTenantId(e.target.value)} />
          <button className="btn btn-primary" disabled={busy}>Assign</button>
        </form>

        {assignments.length > 0 ? (
          <table className="table" style={{ marginTop: 12 }}>
            <thead><tr><th>Assignment</th><th>User</th><th>Role</th><th>Tenant</th><th>Active</th><th></th></tr></thead>
            <tbody>
              {assignments.map((a) => (
                <tr key={a.id}>
                  <td title={a.id}>{a.id.slice(0, 8)}…</td>
                  <td>{a.user_id}</td>
                  <td>{a.role_id}</td>
                  <td>{a.tenant_id ?? 'global'}</td>
                  <td>{a.is_active ? '✓' : '✗'}</td>
                  <td>
                    {a.is_active ? (
                      <button className="btn btn-secondary" disabled={busy} onClick={() => void revokeAssignment(a.id)}>Revoke</button>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : null}

        <form
          onSubmit={(e) => { e.preventDefault(); if (revokeId.trim()) void revokeAssignment(revokeId.trim()); setRevokeId('') }}
          className="toolbar" style={{ padding: 0, marginTop: 12 }}
        >
          <input type="text" placeholder="Revoke by assignment ID" aria-label="Assignment ID to revoke" value={revokeId} onChange={(e) => setRevokeId(e.target.value)} />
          <button className="btn btn-secondary" disabled={busy}>Revoke by ID</button>
        </form>
      </div>
    </div>
  )
}
