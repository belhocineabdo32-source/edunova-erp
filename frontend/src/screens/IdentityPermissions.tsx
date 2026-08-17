import { useEffect, useState } from 'react'
import { api, type EffectivePermissions, type RoleInfo } from '../api/client'
import { ErrorState, LoadingState } from '../components/ui'

// Identity Administration — Permissions (read-only).
// There is NO global permission-catalog endpoint: GET /api/v1/permissions
// returns the CALLER's effective permission codes. This screen composes the
// existing data honestly — effective permissions for the current
// administrator plus the permission codes carried by each role definition
// (GET /api/v1/roles). Nothing can be created/edited/deleted here.
export default function IdentityPermissions() {
  const [effective, setEffective] = useState<EffectivePermissions | null>(null)
  const [effectiveError, setEffectiveError] = useState<string | null>(null)
  const [roles, setRoles] = useState<RoleInfo[] | null>(null)
  const [rolesError, setRolesError] = useState<string | null>(null)

  useEffect(() => {
    const load = async () => {
      const p = await api.get<EffectivePermissions>('/api/v1/permissions')
      if (!p.ok || !p.data) {
        setEffectiveError(p.error?.message ?? 'Failed to load effective permissions')
      } else {
        setEffective(p.data)
      }
      const r = await api.get<{ roles: RoleInfo[] }>('/api/v1/roles')
      if (!r.ok) {
        setRolesError(r.error?.message ?? 'Failed to load roles')
      } else {
        setRoles(r.data?.roles ?? [])
      }
    }
    void load()
  }, [])

  return (
    <div>
      <div className="card-header"><h1>Identity · Permissions</h1></div>
      <div className="toolbar">
        <span className="text-muted">
          Read-only. No permission-catalog endpoint exists — this view composes your effective
          permissions with the codes carried by each role definition.
        </span>
      </div>

      <div className="card" style={{ marginTop: 12 }}>
        <h2 style={{ fontSize: '1rem' }}>Your effective permissions</h2>
        <p className="text-muted">
          Active tenant: {effective?.tenant_id ?? '—'} · Source: GET /api/v1/permissions
        </p>
        {effectiveError ? <ErrorState message={effectiveError} /> : null}
        {!effectiveError && effective === null ? <LoadingState label="Loading permissions…" /> : null}
        {effective && effective.permissions.length === 0 ? (
          <div className="text-muted">No effective permissions in the active tenant.</div>
        ) : null}
        {effective && effective.permissions.length > 0 ? (
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
            {effective.permissions.map((code) => (
              <span key={code} className="text-muted" style={{ border: '1px solid var(--color-border, #ccc)', borderRadius: 6, padding: '2px 8px', fontSize: '0.8rem' }}>
                {code}
              </span>
            ))}
          </div>
        ) : null}
      </div>

      <div className="card" style={{ marginTop: 12, padding: 0, overflow: 'hidden' }}>
        <div style={{ padding: 12 }}><h2 style={{ fontSize: '1rem', margin: 0 }}>Permission codes per role</h2></div>
        {rolesError ? <div style={{ padding: 12 }}><ErrorState message={rolesError} /></div> : null}
        {!rolesError && roles === null ? <LoadingState label="Loading roles…" /> : null}
        {roles && roles.length > 0 ? (
          <table className="table">
            <thead><tr><th>Role</th><th>Codes</th></tr></thead>
            <tbody>
              {roles.map((r) => (
                <tr key={r.id}>
                  <td><strong>{r.name}</strong> <span className="text-muted">({(r.permissions ?? []).length})</span></td>
                  <td className="text-muted" style={{ maxWidth: 480, wordBreak: 'break-all' }}>
                    {(r.permissions ?? []).join(', ') || '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : null}
      </div>
    </div>
  )
}
