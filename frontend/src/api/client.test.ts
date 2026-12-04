import { describe, expect, it, vi, beforeEach } from 'vitest'
import { api, ApiClient, resolvePath, ATTENDANCE_STATUSES } from './client'

describe('resolvePath (H-1 route mapping)', () => {
  it('keeps identity routes under /api/v1', () => {
    expect(resolvePath('/api/v1/auth/login')).toBe('/api/v1/auth/login')
    expect(resolvePath('/api/v1/auth/logout')).toBe('/api/v1/auth/logout')
    expect(resolvePath('/api/v1/users/me')).toBe('/api/v1/users/me')
    expect(resolvePath('/api/v1/tenants/switch')).toBe('/api/v1/tenants/switch')
  })

  it('maps business routes to the root-mounted routers', () => {
    expect(resolvePath('/api/v1/students')).toBe('/students')
    expect(resolvePath('/api/v1/students/abc')).toBe('/students/abc')
    expect(resolvePath('/api/v1/groups')).toBe('/groups')
    expect(resolvePath('/api/v1/enrollments/xyz/attendance')).toBe('/enrollments/xyz/attendance')
    expect(resolvePath('/api/v1/lessons/xyz/start')).toBe('/lessons/xyz/start')
    expect(resolvePath('/api/v1/lessons/xyz/complete')).toBe('/lessons/xyz/complete')
    expect(resolvePath('/api/v1/sessions')).toBe('/sessions')
    expect(resolvePath('/api/v1/attendance')).toBe('/attendance')
  })

  it('leaves already-correct paths untouched', () => {
    expect(resolvePath('/students')).toBe('/students')
  })
})

// REPAIR-01 — IDENTITY ROUTE PREFIX RESTORATION.
// The defect: resolvePath allow-listed five individual identity PATHS, so every
// other identity route registered under prefix="/api/v1" (app/main.py:125-130)
// was stripped to the root and 404'd. These assertions pin the EXACT resolved
// path for every identity family the frontend calls, and for the root-mounted
// business families, so the defect cannot silently return.
describe('resolvePath — REPAIR-01 identity prefix regression', () => {
  it('A. keeps every /api/v1/roles route under the prefix', () => {
    expect(resolvePath('/api/v1/roles')).toBe('/api/v1/roles')
    expect(resolvePath('/api/v1/roles/r-1')).toBe('/api/v1/roles/r-1')
    expect(resolvePath('/api/v1/roles/r-1/permissions')).toBe('/api/v1/roles/r-1/permissions')
    expect(resolvePath('/api/v1/roles/r-1/permissions/students.view')).toBe(
      '/api/v1/roles/r-1/permissions/students.view',
    )
    expect(resolvePath('/api/v1/roles/assign')).toBe('/api/v1/roles/assign')
    expect(resolvePath('/api/v1/roles/revoke')).toBe('/api/v1/roles/revoke')
  })

  it('B. keeps /api/v1/permissions under the prefix', () => {
    expect(resolvePath('/api/v1/permissions')).toBe('/api/v1/permissions')
    expect(resolvePath('/api/v1/permissions/check')).toBe('/api/v1/permissions/check')
  })

  it('C. keeps the /api/v1/users collection and per-user routes under the prefix', () => {
    expect(resolvePath('/api/v1/users')).toBe('/api/v1/users')
    expect(resolvePath('/api/v1/users/u-9')).toBe('/api/v1/users/u-9')
    expect(resolvePath('/api/v1/users/u-9/roles')).toBe('/api/v1/users/u-9/roles')
    expect(resolvePath('/api/v1/users/u-9/activate')).toBe('/api/v1/users/u-9/activate')
    expect(resolvePath('/api/v1/users/u-9/sessions')).toBe('/api/v1/users/u-9/sessions')
  })

  it('D. keeps /api/v1/users/by-email/{email} under the prefix', () => {
    expect(resolvePath('/api/v1/users/by-email/admin%40example.com')).toBe(
      '/api/v1/users/by-email/admin%40example.com',
    )
  })

  it('E. keeps identity user-session reads under the prefix', () => {
    expect(resolvePath('/api/v1/sessions/user/u-9')).toBe('/api/v1/sessions/user/u-9')
    expect(resolvePath('/api/v1/sessions/user/u-9/active')).toBe('/api/v1/sessions/user/u-9/active')
    // identity/sessions.py GET /{session_id} — identity-only shape
    expect(resolvePath('/api/v1/sessions/s-1')).toBe('/api/v1/sessions/s-1')
  })

  it('F. keeps the /api/v1/tenants list under the prefix', () => {
    expect(resolvePath('/api/v1/tenants')).toBe('/api/v1/tenants')
  })

  it('G. does not regress /api/v1/users/me', () => {
    expect(resolvePath('/api/v1/users/me')).toBe('/api/v1/users/me')
  })

  it('H. does not regress /api/v1/tenants/switch', () => {
    expect(resolvePath('/api/v1/tenants/switch')).toBe('/api/v1/tenants/switch')
  })

  it('I. does not regress the /api/v1/auth routes', () => {
    expect(resolvePath('/api/v1/auth/login')).toBe('/api/v1/auth/login')
    expect(resolvePath('/api/v1/auth/refresh')).toBe('/api/v1/auth/refresh')
    expect(resolvePath('/api/v1/auth/logout')).toBe('/api/v1/auth/logout')
  })

  it('J. keeps every root-mounted business family at the root', () => {
    const rootMounted: [string, string][] = [
      ['/api/v1/students', '/students'],
      ['/api/v1/groups', '/groups'],
      ['/api/v1/groups/g-1/teachers', '/groups/g-1/teachers'],
      ['/api/v1/enrollments', '/enrollments'],
      ['/api/v1/curricula', '/curricula'],
      ['/api/v1/levels', '/levels'],
      ['/api/v1/scopes', '/scopes'],
      ['/api/v1/programs', '/programs'],
      ['/api/v1/classes', '/classes'],
      ['/api/v1/academic-years', '/academic-years'],
      ['/api/v1/lessons', '/lessons'],
      ['/api/v1/attendance', '/attendance'],
      ['/api/v1/sessions', '/sessions'],
      ['/api/v1/teachers', '/teachers'],
      ['/api/v1/admission-requests', '/admission-requests'],
      ['/api/v1/assessments', '/assessments'],
      ['/api/v1/placement-tests', '/placement-tests'],
      ['/api/v1/placement-results', '/placement-results'],
      ['/api/v1/finance/contracts', '/finance/contracts'],
      ['/api/v1/finance/invoices', '/finance/invoices'],
      ['/api/v1/finance/invoices/i-1/payments', '/finance/invoices/i-1/payments'],
      ['/api/v1/subjects', '/subjects'],
      ['/api/v1/templates', '/templates'],
      ['/api/v1/reports', '/reports'],
      ['/api/v1/documents', '/documents'],
      ['/api/v1/receipts', '/receipts'],
      ['/api/v1/certificates', '/certificates'],
    ]
    for (const [logical, resolved] of rootMounted) {
      expect(resolvePath(logical)).toBe(resolved)
    }
  })

  it('resolves the sessions namespace collision without renaming either backend route', () => {
    // learning sessions (attendance.py, root-mounted)
    expect(resolvePath('/api/v1/sessions')).toBe('/sessions')
    expect(resolvePath('/api/v1/sessions/s-1/attendance')).toBe('/sessions/s-1/attendance')
    // identity user sessions (identity/sessions.py, /api/v1-mounted)
    expect(resolvePath('/api/v1/sessions/user/u-9')).toBe('/api/v1/sessions/user/u-9')
  })

  it('classifies on the route and preserves the query string on both planes', () => {
    // get() appends the query string before resolvePath runs
    expect(resolvePath('/api/v1/sessions?limit=100')).toBe('/sessions?limit=100')
    expect(resolvePath('/api/v1/students?limit=20&offset=0')).toBe('/students?limit=20&offset=0')
    expect(resolvePath('/api/v1/roles?limit=50')).toBe('/api/v1/roles?limit=50')
    expect(resolvePath('/api/v1/users/me?x=1')).toBe('/api/v1/users/me?x=1')
  })

  it('does not treat a business family that merely starts with identity letters as identity', () => {
    expect(resolvePath('/api/v1/teachers')).toBe('/teachers')
    expect(resolvePath('/api/v1/templates')).toBe('/templates')
    expect(resolvePath('/api/v1/students/u-1/roles')).toBe('/students/u-1/roles')
  })
})

describe('ApiClient', () => {
  let client: ApiClient

  beforeEach(() => {
    client = new ApiClient()
    vi.stubGlobal('fetch', vi.fn())
  })

  it('attaches the Bearer token when set', async () => {
    vi.mocked(fetch).mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ ok: true }),
    } as Response)
    client.setTokens('abc', 'refresh')
    await client.get<{ ok: boolean }>('/api/v1/students')
    const [url, init] = vi.mocked(fetch).mock.calls[0]
    expect(String(url)).toBe('/students')
    expect((init?.headers as Record<string, string>).Authorization).toBe('Bearer abc')
  })

  it('does not attach Authorization when anonymous', async () => {
    vi.mocked(fetch).mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({}),
    } as Response)
    await client.get('/api/v1/students')
    const [, init] = vi.mocked(fetch).mock.calls[0]
    expect((init?.headers as Record<string, string>).Authorization).toBeUndefined()
  })

  it('maps the backend ErrorResponse convention', async () => {
    vi.mocked(fetch).mockResolvedValue({
      ok: false,
      status: 403,
      json: async () => ({ detail: { code: 'FORBIDDEN', message: 'Access denied' } }),
    } as Response)
    const result = await client.get('/api/v1/students')
    expect(result.ok).toBe(false)
    expect(result.error?.code).toBe('FORBIDDEN')
    expect(result.error?.message).toBe('Access denied')
  })

  // REPAIR-03 — the DYNAMIC leak path. `require_permission` in
  // app/api/v1/identity/dependencies.py raises "Permission required: <codes>",
  // and roughly 190 call sites render `error.message` straight into the UI. The
  // rewrite happens here, once, so the status and the error code that every
  // caller branches on are the ones the server sent.
  describe('403 wire messages become operator language', () => {
    const forbid = (message: string, status = 403) => {
      vi.mocked(fetch).mockResolvedValue({
        ok: false,
        status,
        json: async () => ({ detail: { code: 'FORBIDDEN', message } }),
      } as Response)
    }

    it('rewrites a single-code refusal and keeps the wire text for developers', async () => {
      forbid('Permission required: teaching.view')
      const result = await client.get('/api/v1/lessons')
      expect(result.error?.message).toBe(
        "You don't have permission to view the schedule. Contact a School Admin if you need access.",
      )
      expect(result.error?.message).not.toContain('teaching.view')
      // The authorization decision is untouched: same status, same code.
      expect(result.status).toBe(403)
      expect(result.error?.code).toBe('FORBIDDEN')
      // Retained, never rendered — the console still shows what the server said.
      expect(result.error?.wireMessage).toBe('Permission required: teaching.view')
    })

    it('collapses `require_any_permission` onto one clause', async () => {
      forbid('Any of permissions required: curricula.view, levels.view')
      const result = await client.get('/api/v1/curricula')
      expect(result.error?.message).toBe(
        "You don't have permission to view curricula and levels."
        + ' Contact a School Admin if you need access.',
      )
      expect(result.error?.message).not.toMatch(/curricula\.view|levels\.view/)
    })

    it('falls back to a generic refusal for a code it does not know', async () => {
      forbid('Permission required: foo.bar')
      const result = await client.get('/api/v1/students')
      expect(result.error?.message).toBe(
        "You don't have permission to perform this action."
        + ' Contact a School Admin if you need access.',
      )
      expect(result.error?.message).not.toContain('foo.bar')
    })

    it('leaves a 403 that was already written for a human alone', async () => {
      forbid('You do not have access to this group')
      const result = await client.get('/api/v1/groups/g-1')
      expect(result.error?.message).toBe('You do not have access to this group')
      expect(result.error?.wireMessage).toBeUndefined()
    })

    it('rewrites nothing outside 403', async () => {
      forbid('Permission required: teaching.view', 404)
      const result = await client.get('/api/v1/lessons')
      expect(result.error?.message).toBe('Permission required: teaching.view')
      expect(result.status).toBe(404)
    })
  })

  it('adds query params for pagination/filters, skipping empty values', async () => {
    vi.mocked(fetch).mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ([]),
    } as Response)
    await client.get('/api/v1/students', { limit: 20, offset: 0, search: undefined })
    const [url] = vi.mocked(fetch).mock.calls[0]
    expect(String(url)).toContain('/students?')
    expect(String(url)).toContain('limit=20')
    expect(String(url)).toContain('offset=0')
    expect(String(url)).not.toContain('search')
  })

  it('sends JSON bodies on POST with the API lowercase attendance status (H-2)', async () => {
    vi.mocked(fetch).mockResolvedValue({
      ok: true,
      status: 201,
      json: async () => ({}),
    } as Response)
    await client.post('/api/v1/attendance', { status: 'present' })
    const [url, init] = vi.mocked(fetch).mock.calls[0]
    expect(String(url)).toBe('/attendance')
    expect((init?.headers as Record<string, string>)['Content-Type']).toBe('application/json')
    expect(init?.body).toBe(JSON.stringify({ status: 'present' }))
  })

  // REPAIR-01 — the request layer must actually REACH the identity routes, not
  // just classify them. These assert the URL handed to fetch().
  it('requests identity routes at their registered /api/v1 URL', async () => {
    vi.mocked(fetch).mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ roles: [] }),
    } as Response)
    await client.get('/api/v1/roles')
    expect(String(vi.mocked(fetch).mock.calls[0][0])).toBe('/api/v1/roles')

    await client.get('/api/v1/permissions')
    expect(String(vi.mocked(fetch).mock.calls[1][0])).toBe('/api/v1/permissions')

    await client.get('/api/v1/tenants')
    expect(String(vi.mocked(fetch).mock.calls[2][0])).toBe('/api/v1/tenants')

    await client.get('/api/v1/sessions/user/u-9')
    expect(String(vi.mocked(fetch).mock.calls[3][0])).toBe('/api/v1/sessions/user/u-9')

    await client.post('/api/v1/users', { email: 'a@b.co' })
    expect(String(vi.mocked(fetch).mock.calls[4][0])).toBe('/api/v1/users')

    await client.get('/api/v1/users/by-email/a%40b.co')
    expect(String(vi.mocked(fetch).mock.calls[5][0])).toBe('/api/v1/users/by-email/a%40b.co')

    await client.delete('/api/v1/roles/r-1')
    expect(String(vi.mocked(fetch).mock.calls[6][0])).toBe('/api/v1/roles/r-1')
  })

  it('still requests learning sessions at the root while identity sessions keep the prefix', async () => {
    vi.mocked(fetch).mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ([]),
    } as Response)
    await client.get('/api/v1/sessions', { limit: 100 })
    expect(String(vi.mocked(fetch).mock.calls[0][0])).toBe('/sessions?limit=100')

    await client.post('/api/v1/sessions/s-1/attendance', { records: [] })
    expect(String(vi.mocked(fetch).mock.calls[1][0])).toBe('/sessions/s-1/attendance')
  })
})

describe('P1-3 token refresh', () => {
  let client: ApiClient

  const ok = (body: unknown = {}): Response =>
    ({ ok: true, status: 200, json: async () => body }) as Response
  const unauthorized = (): Response =>
    ({
      ok: false,
      status: 401,
      json: async () => ({ detail: { code: 'UNAUTHORIZED', message: 'Token expired' } }),
    }) as Response

  beforeEach(() => {
    client = new ApiClient()
    vi.stubGlobal('fetch', vi.fn())
  })

  it('exchanges an expired access token once and replays the request', async () => {
    vi.mocked(fetch)
      .mockResolvedValueOnce(unauthorized())
      .mockResolvedValueOnce(ok({ access_token: 'a2', refresh_token: 'r2' }))
      .mockResolvedValueOnce(ok({ ok: true }))

    client.setTokens('a1', 'r1')
    const result = await client.get<{ ok: boolean }>('/api/v1/students')

    expect(result.ok).toBe(true)
    expect(client.getAccessToken()).toBe('a2')
    expect(client.getRefreshToken()).toBe('r2')

    const calls = vi.mocked(fetch).mock.calls
    expect(String(calls[0][0])).toBe('/students')
    expect(String(calls[1][0])).toBe('/api/v1/auth/refresh')
    expect(JSON.parse(String(calls[1][1]?.body))).toEqual({ refresh_token: 'r1' })
    expect((calls[2][1]?.headers as Record<string, string>).Authorization).toBe('Bearer a2')
  })

  it('shares one refresh across concurrent 401s (rotation makes duplicates fatal)', async () => {
    let releaseRefresh: (response: Response) => void = () => {}
    const refreshGate = new Promise<Response>((resolve) => {
      releaseRefresh = resolve
    })
    let initialCalls = 0
    let bothSent: () => void = () => {}
    const bothInitial = new Promise<void>((resolve) => {
      bothSent = resolve
    })

    vi.mocked(fetch).mockImplementation(async (input, init) => {
      const url = String(input)
      if (url === '/api/v1/auth/refresh') return refreshGate
      initialCalls += 1
      if (initialCalls === 2) bothSent()
      const auth = (init?.headers as Record<string, string> | undefined)?.Authorization
      return auth === 'Bearer old' ? unauthorized() : ok({ ok: true })
    })

    client.setTokens('old', 'r1')
    const first = client.get('/api/v1/students')
    const second = client.get('/api/v1/groups')
    await bothInitial
    releaseRefresh(ok({ access_token: 'new', refresh_token: 'r2' }))

    const [a, b] = await Promise.all([first, second])
    expect(a.ok).toBe(true)
    expect(b.ok).toBe(true)
    const refreshCalls = vi
      .mocked(fetch)
      .mock.calls.filter(([url]) => String(url) === '/api/v1/auth/refresh')
    expect(refreshCalls).toHaveLength(1)
  })

  it('clears the session and notifies the auth layer when the refresh is refused', async () => {
    const onFailure = vi.fn()
    client.setAuthFailureHandler(onFailure)
    vi.mocked(fetch).mockResolvedValueOnce(unauthorized()).mockResolvedValueOnce(unauthorized())

    client.setTokens('a1', 'r1')
    const result = await client.get('/api/v1/students')

    expect(result.ok).toBe(false)
    expect(result.status).toBe(401)
    expect(client.hasToken()).toBe(false)
    expect(client.getRefreshToken()).toBeNull()
    expect(onFailure).toHaveBeenCalledTimes(1)
  })

  it('does not refresh a failed login (there is no session to recover)', async () => {
    vi.mocked(fetch).mockResolvedValueOnce(unauthorized())
    const result = await client.post('/api/v1/auth/login', { email: 'a@b.co', password: 'bad' })
    expect(result.ok).toBe(false)
    expect(vi.mocked(fetch)).toHaveBeenCalledTimes(1)
  })
})

describe('ATTENDANCE_STATUSES (H-2 canonical contract)', () => {
  it('exposes exactly the four API values, lowercase, with display labels', () => {
    expect(ATTENDANCE_STATUSES.map((s) => s.value)).toEqual(['present', 'late', 'absent', 'excused'])
    for (const s of ATTENDANCE_STATUSES) {
      expect(s.label.length).toBeGreaterThan(0)
    }
  })
})

describe('api singleton', () => {
  it('is an ApiClient instance', () => {
    expect(api).toBeInstanceOf(ApiClient)
  })
})
