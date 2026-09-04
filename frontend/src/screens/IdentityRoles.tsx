import { Fragment, useEffect, useState, type FormEvent } from 'react'
import { api, type RoleAssignmentInfo, type RoleInfo } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'

// Identity Administration — Roles (super_admin console).
// List is available to authenticated users; create/delete/assign/revoke and
// per-role permission grant/revoke are super_admin-gated BY THE BACKEND
// (existing gate — 403s surfaced). Role assignments cannot be listed per user
// by the current API: revoke needs an assignment id, so the screen keeps
// assignments made in this session and also accepts a known assignment id
// explicitly.
//
// Permission administration (OWNER DECISION 2026-08-28): a capability such as
// `admission.decide` is an ordinary permission code, so it is granted and
// revoked here per role rather than hard-coded to a role name anywhere. System
// roles are composed by the canonical RBAC seed and the backend refuses to
// mutate them (403), so this screen offers the controls only for custom roles.
export default function IdentityRoles() {
  const [roles, setRoles] = useState<RoleInfo[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [assignments, setAssignments] = useState<RoleAssignmentInfo[]>([])
  const [managingRoleId, setManagingRoleId] = useState<string | null>(null)
  const [grantCode, setGrantCode] = useState('')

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

  const permissionError = (status: number | undefined, fallback: string) => {
    if (status === 403) return 'Unauthorized — permission administration requires the super admin role, and system roles are managed by the RBAC seed'
    if (status === 409) return 'That role already holds this permission'
    if (status === 404) return 'That role does not hold this permission'
    if (status === 400) return "Not a valid permission code — expected '<module>.<action>', e.g. admission.decide"
    return fallback
  }

  const grantPermission = async (role: RoleInfo, code: string) => {
    setBusy(true)
    setError(null)
    setNotice(null)
    const r = await api.post<RoleInfo>(`/api/v1/roles/${role.id}/permissions`, { permission_code: code })
    setBusy(false)
    if (!r.ok) {
      setError(permissionError(r.status, r.error?.message ?? 'Failed to grant permission'))
      return
    }
    setNotice(`"${code}" granted to ${role.name}`)
    setGrantCode('')
    void load()
  }

  const revokePermission = async (role: RoleInfo, code: string) => {
    if (!window.confirm(`Revoke "${code}" from role "${role.name}"? Users holding this role lose the capability immediately.`)) return
    setBusy(true)
    setError(null)
    setNotice(null)
    const r = await api.delete(`/api/v1/roles/${role.id}/permissions/${encodeURIComponent(code)}`)
    setBusy(false)
    if (!r.ok) {
      setError(permissionError(r.status, r.error?.message ?? 'Failed to revoke permission'))
      return
    }
    setNotice(`"${code}" revoked from ${role.name}`)
    void load()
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
                <Fragment key={r.id}>
                  <tr>
                    <td title={r.id}><strong>{r.name}</strong>{r.description ? <div className="text-muted">{r.description}</div> : null}</td>
                    <td>{r.tenant_id ?? 'global'}</td>
                    <td>{r.is_system ? '🔒 system' : <StatusBadge status="CUSTOM" />}</td>
                    <td title={(r.permissions ?? []).join(', ')}>
                      {(r.permissions ?? []).length} codes
                      {(r.permissions ?? []).includes('admission.decide') ? (
                        <div className="text-muted">can make admission decisions</div>
                      ) : null}
                    </td>
                    <td>
                      <div className="toolbar" style={{ padding: 0, gap: 6, justifyContent: 'flex-end' }}>
                        <button
                          className="btn btn-secondary"
                          aria-expanded={managingRoleId === r.id}
                          onClick={() => { setManagingRoleId(managingRoleId === r.id ? null : r.id); setGrantCode('') }}
                        >
                          {managingRoleId === r.id ? 'Close' : 'Permissions'}
                        </button>
                        {!r.is_system ? (
                          <button className="btn btn-secondary" disabled={busy} onClick={() => void deleteRole(r)}>Delete</button>
                        ) : null}
                      </div>
                    </td>
                  </tr>
                  {managingRoleId === r.id ? (
                    <tr>
                      <td colSpan={5} style={{ background: 'var(--surface-2, #fafafa)' }}>
                        <RolePermissionPanel
                          role={r}
                          busy={busy}
                          grantCode={grantCode}
                          onGrantCodeChange={setGrantCode}
                          onGrant={(code) => void grantPermission(r, code)}
                          onRevoke={(code) => void revokePermission(r, code)}
                        />
                      </td>
                    </tr>
                  ) : null}
                </Fragment>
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

// Suggested capabilities. Not a catalogue (the API exposes none) and not a
// restriction: the input accepts any '<module>.<action>' code the backend
// validates. These are the codes an operator most often re-composes by hand.
const SUGGESTED_CODES: { code: string; label: string }[] = [
  { code: 'admission.decide', label: 'Make admission decisions (confirm / defer / decline / level override)' },
  { code: 'admission.view', label: 'View admission applications' },
  { code: 'admission.create', label: 'Register new applications' },
  { code: 'admission.enroll', label: 'Request enrollment for a confirmed application' },
  { code: 'students.view', label: 'View students and guardians' },
]

function RolePermissionPanel({
  role,
  busy,
  grantCode,
  onGrantCodeChange,
  onGrant,
  onRevoke,
}: {
  role: RoleInfo
  busy: boolean
  grantCode: string
  onGrantCodeChange: (value: string) => void
  onGrant: (code: string) => void
  onRevoke: (code: string) => void
}) {
  const held = [...(role.permissions ?? [])].sort((a, b) => a.localeCompare(b))
  const suggestions = SUGGESTED_CODES.filter((s) => !held.includes(s.code))

  return (
    <div style={{ display: 'grid', gap: 10, padding: '4px 0' }}>
      <div>
        <strong>Permissions of “{role.name}”</strong>
        {role.is_system ? (
          <p className="text-muted" style={{ margin: '4px 0 0' }}>
            This is a system role: its permissions are composed by the RBAC seed and cannot be changed here.
          </p>
        ) : null}
      </div>

      {held.length === 0 ? (
        <p className="text-muted" style={{ margin: 0 }}>This role holds no permissions yet.</p>
      ) : (
        <ul style={{ display: 'grid', gap: 4, listStyle: 'none', margin: 0, padding: 0 }}>
          {held.map((code) => (
            <li key={code} className="toolbar" style={{ padding: 0, gap: 8, justifyContent: 'flex-start' }}>
              <code>{code}</code>
              <span className="text-muted">
                {SUGGESTED_CODES.find((s) => s.code === code)?.label ?? ''}
              </span>
              {!role.is_system ? (
                <button
                  className="btn btn-secondary"
                  disabled={busy}
                  aria-label={`Revoke ${code} from ${role.name}`}
                  onClick={() => onRevoke(code)}
                >
                  Revoke
                </button>
              ) : null}
            </li>
          ))}
        </ul>
      )}

      {!role.is_system ? (
        <form
          onSubmit={(e) => { e.preventDefault(); const code = grantCode.trim(); if (code) onGrant(code) }}
          className="toolbar"
          style={{ padding: 0, gap: 8 }}
        >
          <input
            type="text"
            list={`suggested-codes-${role.id}`}
            placeholder="Permission code, e.g. admission.decide"
            aria-label={`Permission code to grant to ${role.name}`}
            value={grantCode}
            onChange={(e) => onGrantCodeChange(e.target.value)}
          />
          <datalist id={`suggested-codes-${role.id}`}>
            {suggestions.map((s) => (
              <option key={s.code} value={s.code}>{s.label}</option>
            ))}
          </datalist>
          <button className="btn btn-primary" disabled={busy || !grantCode.trim()}>
            {busy ? 'Working…' : 'Grant'}
          </button>
        </form>
      ) : null}
    </div>
  )
}
