import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import AppShell from '../components/AppShell'
import IdentityUsers from './IdentityUsers'
import IdentityUserDetail from './IdentityUserDetail'
import IdentityRoles from './IdentityRoles'
import IdentityPermissions from './IdentityPermissions'

// Identity Administration UI tests: super_admin nav visibility, user
// search/create/activate, role management, permission catalog (read-only),
// session visibility rules (owner/super_admin — 403 surfaced), tenant
// switching (token replaced, claims reloaded, state refreshed), 403/404 and
// loading/empty/error handling. Backend authorization is assumed — these
// tests verify the UI honors the existing API contracts.

interface Call {
  url: string
  init?: RequestInit
  token?: string
}

interface MockOptions {
  roles?: string[]
  permissions?: string[]
  // /users/me responses keyed by access token (token BEFORE/AFTER a switch).
  meByToken?: Record<string, { tenant_id: string | null; permissions: string[]; roles: string[] }>
  tenants?: { tenant_id: string; role_names: string[] }[]
  usersByEmail?: Record<string, unknown>
  userById?: Record<string, unknown>
  sessionsByUser?: Record<string, unknown>
  // payload returned by GET /roles (RoleListResponse shape)
  roleList?: unknown
  effectivePermissions?: unknown
  denies?: { match: (url: string) => boolean; status: number; body: unknown }[]
}

const ADMIN_ROLES = ['super_admin']

function seedBackend(opts: MockOptions = {}) {
  const calls: Call[] = []
  const meByToken = opts.meByToken ?? {}
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    const token = (init?.headers as Record<string, string> | undefined)?.Authorization
    calls.push({ url: u, init, token })
    const json = (body: unknown, status = 200, ok = true) =>
      ({ ok, status, json: async () => body }) as Response

    // explicit denials take precedence over every happy-path branch below
    for (const d of opts.denies ?? []) {
      if (d.match(u)) return json(d.body, d.status, false)
    }

    if (u.endsWith('/auth/login')) return json({ access_token: 'tok-a', refresh_token: 'rt' })
    if (u.endsWith('/users/me')) {
      const me = token && meByToken[token.replace('Bearer ', '')]
      if (me) return json({ user_id: 'u1', username: 'admin', ...me })
      return json({
        user_id: 'u1', username: 'admin',
        roles: opts.roles ?? ADMIN_ROLES,
        permissions: opts.permissions ?? [],
        tenant_id: 'tenant-a',
      })
    }
    if (u.endsWith('/tenants/switch')) return json({ access_token: 'tok-b', token_type: 'bearer', expires_in: 900, tenant_id: 'tenant-b', roles: ADMIN_ROLES, permissions: ['students.view'] })
    if (u.endsWith('/tenants')) return json({ tenants: opts.tenants ?? [] })

    if (u.includes('/users/by-email/')) {
      const email = decodeURIComponent(u.split('/by-email/')[1])
      const hit = opts.usersByEmail?.[email]
      if (hit) return json(hit)
      return json({ detail: { code: 'NOT_FOUND', message: `User with email ${email} not found` } }, 404, false)
    }
    if (u.endsWith('/users')) return json({ id: 'u-new', email: 'new@example.com', status: 'PENDING', password_version: 0 }, 201)
    if (/\/users\/[^/]+\/activate$/.test(u)) return json({ id: 'u-9', email: 'pending@example.com', status: 'ACTIVE', password_version: 0 })
    if (/\/users\/[^/]+\/roles$/.test(u)) return json({ user_id: 'u-9', roles: [] })
    if (/\/users\/[^/]+\/sessions$/.test(u)) return json({ user_id: 'u-9', sessions: [] })
    if (/\/sessions\/user\/[^/]+$/.test(u)) {
      const target = u.split('/sessions/user/')[1].replace(/\/active$/, '')
      const body = opts.sessionsByUser?.[target]
      if (body) return json(body)
      return json({ sessions: [] })
    }
    if (/\/users\/[^/]+$/.test(u)) {
      const id = u.split('/users/')[1]
      const hit = opts.userById?.[id]
      if (hit) return json(hit)
      return json({ detail: { code: 'NOT_FOUND', message: 'User not found' } }, 404, false)
    }

    if (u.endsWith('/roles')) {
      if (init?.method === 'POST') return json({ id: 'r-new', name: 'reception', is_system: false, permissions: [] }, 201)
      return json(opts.roleList ?? { roles: [] })
    }
    if (u.endsWith('/roles/assign')) return json({ id: 'asg-1', user_id: 'u-9', role_id: 'r-1', tenant_id: 'tenant-a', is_active: true })
    if (u.endsWith('/roles/revoke')) return json({ id: 'asg-1', is_active: false, revoked_at: '2026-08-17T00:00:00Z' })
    if (/\/roles\/[^/]+$/.test(u) && init?.method === 'DELETE') return json(undefined, 200)

    // Per-role permission administration (POST /roles/{id}/permissions,
    // DELETE /roles/{id}/permissions/{code}). Must be matched BEFORE the
    // effective-permissions branch below, which also ends in '/permissions'.
    if (/\/roles\/[^/]+\/permissions$/.test(u) && init?.method === 'POST') {
      const code = JSON.parse(String(init?.body ?? '{}')).permission_code as string
      return json({ id: 'r-1', name: 'Receptionist', is_system: false, tenant_id: null, permissions: [code] })
    }
    if (/\/roles\/[^/]+\/permissions\/[^/]+$/.test(u) && init?.method === 'DELETE') {
      return json({ id: 'r-1', name: 'Receptionist', is_system: false, tenant_id: null, permissions: [] })
    }

    if (u.endsWith('/permissions')) return json(opts.effectivePermissions ?? { user_id: 'u1', tenant_id: 'tenant-a', permissions: ['students.view', 'groups.view'] })

    return json({})
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return calls
}

function Harness({ children }: { children: React.ReactNode }) {
  const { login } = useAuth()
  return (
    <div>
      <button data-testid="do-login" onClick={() => void login('admin@x.com', 'pw')}>login</button>
      {children}
    </div>
  )
}

async function renderAt(path: string, element: React.ReactNode, opts?: MockOptions) {
  const calls = seedBackend(opts)
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/identity/users" element={element} />
            <Route path="/identity/users/:userId" element={element} />
            <Route path="/identity/roles" element={element} />
            <Route path="/identity/permissions" element={element} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  // let the login/me round-trip settle before interacting with the screen
  await waitFor(() => expect(screen.getByTestId('do-login')).toBeTruthy())
  return calls
}

describe('Identity admin navigation visibility', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('shows identity nav items for super_admin', async () => {
    seedBackend({ roles: ['super_admin'] })
    render(
      <MemoryRouter>
        <AuthProvider><Harness><AppShell /></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('Identity · Users')).toBeTruthy())
    expect(screen.getByText('Identity · Roles')).toBeTruthy()
    expect(screen.getByText('Identity · Permissions')).toBeTruthy()
  })

  it('hides identity nav items for non-super_admin users', async () => {
    seedBackend({ roles: ['School Admin'], permissions: ['students.view'] })
    render(
      <MemoryRouter>
        <AuthProvider><Harness><AppShell /></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('Students')).toBeTruthy())
    expect(screen.queryByText('Identity · Users')).toBeNull()
    expect(screen.queryByText('Identity · Roles')).toBeNull()
    expect(screen.queryByText('Identity · Permissions')).toBeNull()
  })
})

describe('IdentityUsers screen', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('finds a user by email and links to the detail', async () => {
    renderAt('/identity/users', <IdentityUsers />, {
      usersByEmail: { 'known@example.com': { id: 'u-9', email: 'known@example.com', status: 'ACTIVE', password_version: 1 } },
    })
    fireEvent.change(screen.getByLabelText('Email to look up'), { target: { value: 'known@example.com' } })
    fireEvent.click(screen.getByRole('button', { name: 'Search' }))
    await waitFor(() => expect(screen.getByText('known@example.com')).toBeTruthy())
    expect(screen.getByText('View user →')).toBeTruthy()
  })

  it('shows a clear not-found state for unknown emails (404)', async () => {
    renderAt('/identity/users', <IdentityUsers />)
    fireEvent.change(screen.getByLabelText('Email to look up'), { target: { value: 'ghost@example.com' } })
    fireEvent.click(screen.getByRole('button', { name: 'Search' }))
    await waitFor(() => expect(screen.getByText('No user found for that email')).toBeTruthy())
  })

  it('presents 403 from email lookup as unauthorized', async () => {
    renderAt('/identity/users', <IdentityUsers />, {
      denies: [{ match: (u) => u.includes('/users/by-email/'), status: 403, body: { detail: { code: 'FORBIDDEN', message: 'System role required: super_admin' } } }],
    })
    fireEvent.change(screen.getByLabelText('Email to look up'), { target: { value: 'x@example.com' } })
    fireEvent.click(screen.getByRole('button', { name: 'Search' }))
    await waitFor(() => expect(screen.getByText(/Unauthorized — user lookup requires the super admin role/)).toBeTruthy())
  })

  it('creates a PENDING user and links to its detail', async () => {
    renderAt('/identity/users', <IdentityUsers />)
    fireEvent.change(screen.getByLabelText('New user email'), { target: { value: 'new@example.com' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create user' }))
    await waitFor(() => expect(screen.getAllByText('Pending').length).toBeGreaterThan(0))
    expect(screen.getAllByText('View user →').length).toBeGreaterThan(0)
  })

  it('presents 403 from provisioning as unauthorized', async () => {
    renderAt('/identity/users', <IdentityUsers />, {
      denies: [{ match: (u) => u.endsWith('/users') && !u.includes('/me'), status: 403, body: { detail: { code: 'FORBIDDEN', message: 'System role required: super_admin' } } }],
    })
    fireEvent.change(screen.getByLabelText('New user email'), { target: { value: 'new@example.com' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create user' }))
    await waitFor(() => expect(screen.getByText(/Unauthorized — user provisioning requires the super admin role/)).toBeTruthy())
  })
})

describe('IdentityUserDetail screen', () => {
  beforeEach(() => vi.restoreAllMocks())

  const USER = { id: 'u-9', email: 'pending@example.com', status: 'PENDING', password_version: 0, created_at: '2026-08-16T00:00:00Z' }

  it('renders identity info, activates a pending user, shows sessions', async () => {
    renderAt('/identity/users/u-9', <IdentityUserDetail />, {
      userById: { 'u-9': USER },
      sessionsByUser: { 'u-9': { sessions: [{ id: 's-1', user_id: 'u-9', issued_at: '2026-08-16T01:00:00Z', expires_at: '2026-08-16T02:00:00Z', is_active: true, ip_address: '10.0.0.9', auth_method: 'password' }] } },
    })
    await waitFor(() => expect(screen.getByText('pending@example.com')).toBeTruthy())
    expect(screen.getByText('Pending')).toBeTruthy()
    // sessions visible (super_admin view) — no revoke button exists
    await waitFor(() => expect(screen.getByText('10.0.0.9')).toBeTruthy())
    expect(screen.queryByRole('button', { name: /revoke/i })).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: /Activate pending user/ }))
    await waitFor(() => expect(screen.getByText('Active')).toBeTruthy())
  })

  it('surfaces 403 on sessions as unauthorized (owner-or-admin rule)', async () => {
    renderAt('/identity/users/u-9', <IdentityUserDetail />, {
      userById: { 'u-9': USER },
      denies: [{ match: (u) => u.includes('/sessions/user/'), status: 403, body: { detail: { code: 'FORBIDDEN', message: 'Sessions can only be read by their owner or a super admin' } } }],
    })
    await waitFor(() => expect(screen.getByText(/Unauthorized — sessions are visible only to their owner or a super admin/)).toBeTruthy())
  })

  it('shows the empty state when the API exposes no role assignments', async () => {
    renderAt('/identity/users/u-9', <IdentityUserDetail />, { userById: { 'u-9': USER } })
    await waitFor(() => expect(screen.getByText('No role assignments exposed')).toBeTruthy())
  })

  it('shows an error state for an unknown user (404)', async () => {
    renderAt('/identity/users/u-ghost', <IdentityUserDetail />)
    await waitFor(() => expect(screen.getByText(/not found/i)).toBeTruthy())
  })
})

describe('IdentityRoles screen', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('lists roles with permission counts and system flags', async () => {
    renderAt('/identity/roles', <IdentityRoles />, {
      roleList: { roles: [
        { id: 'r-sys', name: 'super_admin', is_system: true, permissions: ['a.b'], tenant_id: null },
        { id: 'r-1', name: 'School Admin', is_system: false, permissions: ['x.y', 'z.w'], tenant_id: null },
      ] },
    })
    await waitFor(() => expect(screen.getByText('super_admin')).toBeTruthy())
    expect(screen.getByText('🔒 system')).toBeTruthy()
    expect(screen.getByText('2 codes')).toBeTruthy()
  })

  it('creates a role and reflects it in the list', async () => {
    const calls = await renderAt('/identity/roles', <IdentityRoles />)
    fireEvent.change(screen.getByLabelText('Role name'), { target: { value: 'reception' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create role' }))
    await waitFor(() => expect(screen.getByText(/Role "reception" created/)).toBeTruthy())
    expect(calls.some((c) => c.url.endsWith('/roles') && c.init?.method !== 'GET')).toBe(true)
  })

  it('assigns a role, keeps the assignment and revokes it', async () => {
    renderAt('/identity/roles', <IdentityRoles />)
    fireEvent.change(screen.getByLabelText('User ID'), { target: { value: 'u-9' } })
    fireEvent.change(screen.getByLabelText('Role ID'), { target: { value: 'r-1' } })
    fireEvent.click(screen.getByRole('button', { name: 'Assign' }))
    await waitFor(() => expect(screen.getByText(/Role assigned/)).toBeTruthy())
    expect(screen.getByText('asg-1…')).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'Revoke' }))
    await waitFor(() => expect(screen.getByText(/revoked/)).toBeTruthy())
  })

  it('presents 403 on role writes as unauthorized', async () => {
    renderAt('/identity/roles', <IdentityRoles />, {
      denies: [{ match: (u) => u.endsWith('/roles') && !u.includes('assign'), status: 403, body: { detail: { code: 'FORBIDDEN', message: 'System role required: super_admin' } } }],
    })
    fireEvent.change(screen.getByLabelText('Role name'), { target: { value: 'x' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create role' }))
    await waitFor(() => expect(screen.getByText(/Unauthorized — role management requires the super admin role/)).toBeTruthy())
  })
})

// OWNER DECISION 2026-08-28 — `admission.decide` must stay grantable/revocable
// for Receptionist or any other role "through the existing role/permission
// administration mechanism". These cover the UI half of that; the backend gate
// is covered by tests/api/identity/test_identity_endpoints.py.
describe('IdentityRoles — per-role permission administration', () => {
  beforeEach(() => vi.restoreAllMocks())

  const RECEPTION_ROLE = {
    roleList: { roles: [
      { id: 'r-1', name: 'Receptionist', is_system: false, permissions: [], tenant_id: null },
      { id: 'r-sys', name: 'School Admin', is_system: true, permissions: ['admission.decide'], tenant_id: null },
    ] },
  }

  it('grants admission.decide to a Receptionist role', async () => {
    const calls = await renderAt('/identity/roles', <IdentityRoles />, RECEPTION_ROLE)
    await waitFor(() => expect(screen.getByText('Receptionist')).toBeTruthy())

    fireEvent.click(screen.getAllByRole('button', { name: 'Permissions' })[0])
    fireEvent.change(screen.getByLabelText('Permission code to grant to Receptionist'), {
      target: { value: 'admission.decide' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Grant' }))

    await waitFor(() => expect(screen.getByText(/"admission.decide" granted to Receptionist/)).toBeTruthy())
    expect(calls.some((c) => c.url.endsWith('/roles/r-1/permissions') && c.init?.method === 'POST')).toBe(true)
  })

  it('revokes a permission after confirmation', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    const calls = await renderAt('/identity/roles', <IdentityRoles />, {
      roleList: { roles: [
        { id: 'r-1', name: 'Receptionist', is_system: false, permissions: ['admission.decide'], tenant_id: null },
      ] },
    })
    await waitFor(() => expect(screen.getByText('Receptionist')).toBeTruthy())

    fireEvent.click(screen.getByRole('button', { name: 'Permissions' }))
    fireEvent.click(screen.getByRole('button', { name: 'Revoke admission.decide from Receptionist' }))

    await waitFor(() => expect(screen.getByText(/"admission.decide" revoked from Receptionist/)).toBeTruthy())
    expect(calls.some((c) => c.url.endsWith('/roles/r-1/permissions/admission.decide') && c.init?.method === 'DELETE')).toBe(true)
  })

  it('offers no grant or revoke control for a system role', async () => {
    await renderAt('/identity/roles', <IdentityRoles />, RECEPTION_ROLE)
    await waitFor(() => expect(screen.getByText('School Admin')).toBeTruthy())

    fireEvent.click(screen.getAllByRole('button', { name: 'Permissions' })[1])

    await waitFor(() => expect(screen.getByText(/composed by the RBAC seed/)).toBeTruthy())
    expect(screen.queryByLabelText('Permission code to grant to School Admin')).toBeNull()
    expect(screen.queryByRole('button', { name: 'Revoke admission.decide from School Admin' })).toBeNull()
  })

  it('labels which roles can make admission decisions', async () => {
    await renderAt('/identity/roles', <IdentityRoles />, RECEPTION_ROLE)
    await waitFor(() => expect(screen.getByText('can make admission decisions')).toBeTruthy())
  })

  it('surfaces 403 on a grant as unauthorized rather than silently failing', async () => {
    await renderAt('/identity/roles', <IdentityRoles />, {
      ...RECEPTION_ROLE,
      denies: [{
        match: (u) => /\/roles\/[^/]+\/permissions$/.test(u),
        status: 403,
        body: { detail: { code: 'FORBIDDEN', message: 'System role required: super_admin' } },
      }],
    })
    await waitFor(() => expect(screen.getByText('Receptionist')).toBeTruthy())

    fireEvent.click(screen.getAllByRole('button', { name: 'Permissions' })[0])
    fireEvent.change(screen.getByLabelText('Permission code to grant to Receptionist'), {
      target: { value: 'admission.decide' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Grant' }))

    await waitFor(() => expect(screen.getByText(/Unauthorized — permission administration requires the super admin role/)).toBeTruthy())
  })

  it('explains a malformed permission code (400)', async () => {
    await renderAt('/identity/roles', <IdentityRoles />, {
      ...RECEPTION_ROLE,
      denies: [{
        match: (u) => /\/roles\/[^/]+\/permissions$/.test(u),
        status: 400,
        body: { detail: { code: 'VALIDATION_ERROR', message: 'bad code' } },
      }],
    })
    await waitFor(() => expect(screen.getByText('Receptionist')).toBeTruthy())

    fireEvent.click(screen.getAllByRole('button', { name: 'Permissions' })[0])
    fireEvent.change(screen.getByLabelText('Permission code to grant to Receptionist'), {
      target: { value: 'NotAPermission' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Grant' }))

    await waitFor(() => expect(screen.getByText(/expected '<module>\.<action>'/)).toBeTruthy())
  })
})

describe('IdentityPermissions screen (read-only)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders effective permissions and the per-role code matrix', async () => {
    renderAt('/identity/permissions', <IdentityPermissions />, {
      effectivePermissions: { user_id: 'u1', tenant_id: 'tenant-a', permissions: ['students.view', 'groups.view'] },
      roleList: { roles: [{ id: 'r-1', name: 'School Admin', is_system: false, permissions: ['students.view'] }] },
    })
    await waitFor(() => expect(screen.getByText('students.view')).toBeTruthy())
    expect(screen.getByText('School Admin')).toBeTruthy()
    // read-only: no create/edit/delete controls on this screen
    expect(screen.queryByRole('button', { name: /create|delete|edit/i })).toBeNull()
  })
})

describe('Tenant switcher', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('switches tenant through the backend, replaces the token, reloads claims and remounts the screen', async () => {
    let mounts = 0
    function Probe() {
      mounts += 1
      return <div data-testid="probe">probe</div>
    }
    const calls = seedBackend({
      roles: ['super_admin'],
      tenants: [
        { tenant_id: 'tenant-a', role_names: ['School Admin'] },
        { tenant_id: 'tenant-b', role_names: ['School Admin'] },
      ],
      meByToken: {
        'tok-a': { tenant_id: 'tenant-a', roles: ['super_admin'], permissions: [] },
        'tok-b': { tenant_id: 'tenant-b', roles: ['super_admin'], permissions: ['students.view'] },
      },
    })
    render(
      <MemoryRouter initialEntries={['/probe']}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route element={<AppShell />}>
                <Route path="/probe" element={<Probe />} />
              </Route>
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText(/Tenant: tenant-a/)).toBeTruthy())
    const mountsBefore = mounts

    // open the (lazy) switcher — GET /api/v1/tenants fires on first open
    fireEvent.click(screen.getByText(/Tenant: tenant-a/))
    await waitFor(() => expect(screen.getByText('tenant-b')).toBeTruthy())

    fireEvent.click(screen.getByText('tenant-b'))
    await waitFor(() => expect(screen.getByText(/Tenant: tenant-b/)).toBeTruthy())

    // backend switch was called with the target tenant
    const sw = calls.find((c) => c.url.endsWith('/tenants/switch'))
    expect(sw).toBeTruthy()
    expect(JSON.parse(String(sw?.init?.body))).toEqual({ tenant_id: 'tenant-b' })
    // claims were reloaded with the NEW access token (token replaced, not filtered)
    const meCalls = calls.filter((c) => c.url.endsWith('/users/me'))
    expect(meCalls.some((c) => c.token === 'Bearer tok-b')).toBe(true)
    // tenant-sensitive app state refresh: the keyed outlet remounted the screen
    expect(mounts).toBeGreaterThan(mountsBefore)
  })

  it('shows an explicit unauthorized/failed state when the switch is rejected', async () => {
    seedBackend({
      roles: ['super_admin'],
      tenants: [{ tenant_id: 'tenant-x', role_names: [] }],
      denies: [{ match: (u) => u.endsWith('/tenants/switch'), status: 403, body: { detail: { code: 'FORBIDDEN', message: 'Not a member of the target tenant' } } }],
    })
    render(
      <MemoryRouter>
        <AuthProvider><Harness><AppShell /></Harness></AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText(/Tenant: tenant-a/)).toBeTruthy())
    fireEvent.click(screen.getByText(/Tenant: tenant-a/))
    await waitFor(() => expect(screen.getByText('tenant-x')).toBeTruthy())
    fireEvent.click(screen.getByText('tenant-x'))
    await waitFor(() => expect(screen.getByText(/Not a member of the target tenant/)).toBeTruthy())
  })
})
