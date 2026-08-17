import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { api, type IdentityUser } from '../api/client'
import { EmptyState, ErrorState, StatusBadge } from '../components/ui'

// Identity Administration — Users (super_admin console).
// Backend contract: there is NO user-collection endpoint — discovery is by
// exact email via GET /users/by-email/{email} (super_admin). Provisioning is
// POST /users (PENDING) + POST /users/{id}/activate. All authorization is
// enforced by the backend; this screen only surfaces 401/403/404 per the
// shared client conventions.
export default function IdentityUsers() {
  const [found, setFound] = useState<IdentityUser | null>(null)
  const [searchEmail, setSearchEmail] = useState('')
  const [searched, setSearched] = useState(false)
  const [searchError, setSearchError] = useState<string | null>(null)
  const [searching, setSearching] = useState(false)
  const [created, setCreated] = useState<IdentityUser | null>(null)
  const [formEmail, setFormEmail] = useState('')
  const [formUsername, setFormUsername] = useState('')
  const [formPassword, setFormPassword] = useState('')
  const [creating, setCreating] = useState(false)
  const [createError, setCreateError] = useState<string | null>(null)

  const search = async (e: FormEvent) => {
    e.preventDefault()
    if (!searchEmail.trim()) return
    setSearching(true)
    setSearchError(null)
    setSearched(true)
    setFound(null)
    const r = await api.get<IdentityUser>(`/api/v1/users/by-email/${encodeURIComponent(searchEmail.trim())}`)
    setSearching(false)
    if (r.status === 404) {
      // unknown email — friendly not-found state (kept distinct from 403)
      setSearched(true)
      setFound(null)
      return
    }
    if (!r.ok || !r.data) {
      // 403 → unauthorized (super admin required)
      setSearchError(
        r.status === 403
          ? 'Unauthorized — user lookup requires the super admin role'
          : r.error?.message ?? 'Lookup failed',
      )
      return
    }
    setFound(r.data)
  }

  const create = async (e: FormEvent) => {
    e.preventDefault()
    if (!formEmail.trim()) return
    setCreating(true)
    setCreateError(null)
    setCreated(null)
    const r = await api.post<IdentityUser>('/api/v1/users', {
      email: formEmail.trim(),
      username: formUsername.trim() || undefined,
      password: formPassword || undefined,
    })
    setCreating(false)
    if (!r.ok || !r.data) {
      setCreateError(
        r.status === 403
          ? 'Unauthorized — user provisioning requires the super admin role'
          : r.error?.message ?? 'Failed to create user',
      )
      return
    }
    setCreated(r.data)
    setFormEmail('')
    setFormUsername('')
    setFormPassword('')
  }

  return (
    <div>
      <div className="card-header"><h1>Identity · Users</h1></div>
      <div className="toolbar">
        <span className="text-muted">
          Provision and look up identity users. Listing is not exposed by the API — discovery is by exact email.
        </span>
      </div>

      <div className="card" style={{ marginTop: 12 }}>
        <h2 style={{ fontSize: '1rem' }}>Find by email</h2>
        <form onSubmit={(e) => void search(e)} className="toolbar" style={{ padding: 0 }}>
          <input
            type="email"
            placeholder="user@school.com"
            value={searchEmail}
            onChange={(e) => setSearchEmail(e.target.value)}
            aria-label="Email to look up"
          />
          <button className="btn btn-primary" disabled={searching}>{searching ? 'Searching…' : 'Search'}</button>
        </form>
        {searchError ? <ErrorState message={searchError} /> : null}
        {searching ? <div className="text-muted">Searching…</div> : null}
        {!searching && !searchError && searched && !found ? (
          <EmptyState title="No user found for that email" />
        ) : null}
        {found ? (
          <div className="detail-grid" style={{ marginTop: 8 }}>
            <div><strong>Email</strong><div>{found.email}</div></div>
            <div><strong>Status</strong><div><StatusBadge status={found.status} /></div></div>
            <div><strong>Open</strong><div><Link to={`/identity/users/${found.id}`}>View user →</Link></div></div>
          </div>
        ) : null}
      </div>

      <div className="card" style={{ marginTop: 12 }}>
        <h2 style={{ fontSize: '1rem' }}>Provision user</h2>
        <p className="text-muted">
          Creates a PENDING identity — the user cannot authenticate until activated (user detail screen).
        </p>
        <form onSubmit={(e) => void create(e)} style={{ display: 'grid', gap: 8, maxWidth: 420 }}>
          <input
            type="email" required placeholder="Email" aria-label="New user email"
            value={formEmail} onChange={(e) => setFormEmail(e.target.value)}
          />
          <input
            type="text" placeholder="Username (optional)" aria-label="New user username"
            value={formUsername} onChange={(e) => setFormUsername(e.target.value)}
          />
          <input
            type="password" placeholder="Initial password (optional)" aria-label="New user password"
            value={formPassword} onChange={(e) => setFormPassword(e.target.value)}
          />
          <button className="btn btn-primary" disabled={creating}>{creating ? 'Creating…' : 'Create user'}</button>
        </form>
        {createError ? <ErrorState message={createError} /> : null}
        {created ? (
          <div style={{ marginTop: 8 }}>
            Created <strong>{created.email}</strong> (<StatusBadge status={created.status} />){' '}
            <Link to={`/identity/users/${created.id}`}>View user →</Link>
          </div>
        ) : null}
      </div>
    </div>
  )
}
