import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type IdentityUser } from '../api/client'
import { DetailItem, EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'

interface SessionRow {
  id: string
  user_id: string
  issued_at?: string | null
  expires_at?: string | null
  is_active: boolean
  last_seen_at?: string | null
  revoked_at?: string | null
  ip_address?: string | null
  user_agent?: string | null
  auth_method?: string | null
}

// Identity Administration — User detail (super_admin console).
// Sessions come from GET /sessions/user/{id} (owner OR super_admin — the
// backend enforces it; a 403 is surfaced as unauthorized). There is NO
// session-revoke endpoint, so no revoke action is offered. Role assignments
// per user are read from GET /users/{id}/roles — the current backend returns
// an empty list (stub); nothing is invented here.
export default function IdentityUserDetail() {
  const { userId } = useParams<{ userId: string }>()
  const [user, setUser] = useState<IdentityUser | null>(null)
  const [userError, setUserError] = useState<string | null>(null)
  const [sessions, setSessions] = useState<SessionRow[] | null>(null)
  const [sessionsError, setSessionsError] = useState<string | null>(null)
  const [rolesError, setRolesError] = useState<string | null>(null)
  const [roleNames, setRoleNames] = useState<string[] | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!userId) return
    const load = async () => {
      setUserError(null)
      const u = await api.get<IdentityUser>(`/api/v1/users/${userId}`)
      if (!u.ok || !u.data) {
        setUserError(
          u.status === 403
            ? 'Unauthorized — viewing users requires the super admin role'
            : u.error?.message ?? 'User not found',
        )
        return
      }
      setUser(u.data)

      const r = await api.get<{ user_id: string; roles: string[] }>(`/api/v1/users/${userId}/roles`)
      if (!r.ok) {
        setRolesError(r.error?.message ?? 'Failed to load role assignments')
      } else {
        setRoleNames(r.data?.roles ?? [])
      }

      const s = await api.get<{ sessions: SessionRow[] }>(`/api/v1/sessions/user/${userId}`)
      if (!s.ok) {
        setSessionsError(
          s.status === 403
            ? 'Unauthorized — sessions are visible only to their owner or a super admin'
            : s.error?.message ?? 'Failed to load sessions',
        )
      } else {
        setSessions(s.data?.sessions ?? [])
      }
    }
    void load()
  }, [userId])

  const activate = async () => {
    if (!userId || !user) return
    setBusy(true)
    const r = await api.post<IdentityUser>(`/api/v1/users/${userId}/activate`)
    setBusy(false)
    if (!r.ok || !r.data) {
      setUserError(
        r.status === 403
          ? 'Unauthorized — activation requires the super admin role'
          : r.error?.message ?? 'Failed to activate user',
      )
      return
    }
    setUser(r.data)
  }

  if (userError && !user) return <ErrorState message={userError} />
  if (!user) return <LoadingState label="Loading user…" />

  return (
    <div>
      <Link to="/identity/users">← Identity · Users</Link>
      <div className="toolbar" style={{ justifyContent: 'space-between', alignItems: 'center' }}>
        <h1 style={{ margin: 0 }}>{user.email}</h1>
        {user.status === 'PENDING' || user.status === 'SUSPENDED' ? (
          <button className="btn btn-primary" disabled={busy} onClick={() => void activate()}>
            {busy ? 'Activating…' : `Activate ${user.status.toLowerCase()} user`}
          </button>
        ) : null}
      </div>
      {userError ? <ErrorState message={userError} /> : null}

      <div className="card">
        <div className="detail-grid">
          <DetailItem label="Status" value={<StatusBadge status={user.status} />} />
          <DetailItem label="User ID" value={user.id} />
          <DetailItem label="Username" value={user.username ?? '—'} />
          <DetailItem label="Person" value={user.person_id ?? '—'} />
          <DetailItem label="Password version" value={String(user.password_version)} />
          <DetailItem label="Created" value={user.created_at ?? '—'} />
          <DetailItem label="Updated" value={user.updated_at ?? '—'} />
        </div>
      </div>

      <h2 style={{ marginTop: 24 }}>Role assignments</h2>
      <div className="card" style={{ padding: 12 }}>
        {rolesError ? <ErrorState message={rolesError} /> : null}
        {!rolesError && roleNames === null ? <LoadingState label="Loading roles…" /> : null}
        {roleNames && roleNames.length === 0 ? (
          <EmptyState
            title="No role assignments exposed"
            hint="The current /users/{id}/roles API returns an empty list — assign roles from Identity · Roles."
          />
        ) : null}
        {roleNames && roleNames.length > 0 ? (
          <ul>{roleNames.map((r) => <li key={r}>{r}</li>)}</ul>
        ) : null}
      </div>

      <h2 style={{ marginTop: 24 }}>Sessions</h2>
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        {sessionsError ? <div style={{ padding: 12 }}><ErrorState message={sessionsError} /></div> : null}
        {!sessionsError && sessions === null ? <div style={{ padding: 12 }}><LoadingState label="Loading sessions…" /></div> : null}
        {sessions && sessions.length === 0 ? <EmptyState title="No sessions for this user" /> : null}
        {sessions && sessions.length > 0 ? (
          <table className="table">
            <thead>
              <tr><th>Issued</th><th>Expires</th><th>Active</th><th>Last seen</th><th>IP</th><th>Auth</th></tr>
            </thead>
            <tbody>
              {sessions.map((s) => (
                <tr key={s.id}>
                  <td>{s.issued_at ?? '—'}</td>
                  <td>{s.expires_at ?? '—'}</td>
                  <td>{s.is_active && !s.revoked_at ? '✓' : '✗'}</td>
                  <td>{s.last_seen_at ?? '—'}</td>
                  <td>{s.ip_address ?? '—'}</td>
                  <td>{s.auth_method ?? '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : null}
        <div className="text-muted" style={{ padding: 8 }}>
          Session revocation is not offered — no backend revoke endpoint exists.
        </div>
      </div>
    </div>
  )
}
