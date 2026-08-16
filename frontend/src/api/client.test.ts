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
