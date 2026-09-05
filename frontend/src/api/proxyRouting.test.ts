// @vitest-environment node
//
// R-1 — VITE DEV-PROXY REACHABILITY REGRESSION TESTS
//
// The frontend calls everything as `/api/v1/...`. resolvePath() (client.ts)
// then STRIPS that prefix for business families — because app/main.py mounts
// every business router at the ROOT — and KEEPS it for the six identity
// routers registered with prefix="/api/v1". Whatever resolvePath returns is
// the URL the browser puts on the wire, so in dev it must be matched by an
// entry in the Vite proxy allowlist or it never reaches the backend at all.
//
// This file asserts that whole chain end to end, against the REAL config
// object exported by vite.config.ts, and always by EXACT matched-key
// equality — never by suffix, and never by "some entry matched".
//
// Two mechanics worth explaining:
//
//  * `import.meta.glob` instead of `import viteConfig from '../../vite.config'`
//    — tsconfig.json is include: ["src"] with no @types/node, so pulling
//    vite.config.ts into the TS program makes `npm run typecheck` fail on
//    `process.env` (TS2591 x30). A glob is resolved by Vite at transform
//    time and never enters the TS program, so this reads the real config
//    without touching tsconfig.json or adding a dependency.
//
//  * `@vitest-environment node` — vite.config.ts imports
//    @vitejs/plugin-react, hence esbuild, whose startup invariant
//    (`new TextEncoder().encode('') instanceof Uint8Array`) is false inside
//    jsdom's separate realm. Node is the only environment that can load it.
import { describe, expect, it } from 'vitest'
import { resolvePath } from './client'

type ProxyEntry = {
  target?: unknown
  changeOrigin?: unknown
  rewrite?: unknown
  bypass?: (req: { headers: Record<string, string | undefined> }) => string | undefined
}

const globbed = import.meta.glob('../../vite.config.ts', { eager: true }) as Record<
  string,
  { default?: { server?: { proxy?: Record<string, ProxyEntry> } } }
>
const proxy: Record<string, ProxyEntry> = globbed['../../vite.config.ts']?.default?.server?.proxy ?? {}

/** The order Vite iterates: object insertion order, first match wins. */
const PROXY_KEYS = Object.keys(proxy)

/**
 * Verbatim port of Vite's own matcher —
 * vite/src/node/server/middlewares/proxy.ts :: doesProxyContextMatchUrl.
 * The `url` it receives is `req.url`, so it carries the query string too.
 */
function doesProxyContextMatchUrl(context: string, url: string): boolean {
  return (context[0] === '^' && new RegExp(context).test(url)) || url.startsWith(context)
}

/** The entry Vite would select for a request URL, or null if none forwards it. */
function matchedProxyKey(url: string): string | null {
  for (const key of PROXY_KEYS) {
    if (doesProxyContextMatchUrl(key, url)) return key
  }
  return null
}

/**
 * The full path a screen's request travels: the logical path handed to
 * api.get() → resolvePath() → the URL on the wire → the proxy entry that
 * forwards it, named exactly.
 */
function wire(logicalPath: string): { url: string; key: string | null } {
  const url = resolvePath(logicalPath)
  return { url, key: matchedProxyKey(url) }
}

/** The 21 prefixes that existed before R-1 (commit e701e95), in file order. */
const PRE_R1_KEYS = [
  '/api',
  '/students',
  '/groups',
  '/enrollments',
  '/lessons',
  '/sessions',
  '/attendance',
  '/subjects',
  '/programs',
  '/curricula',
  '/levels',
  '/scopes',
  '/book-source-books',
  '/book-products',
  '/book-packages',
  '/teachers',
  '/academic-years',
  '/classes',
  '/admission-requests',
  '/assessments',
  '/finance',
] as const

/** The 9 prefixes R-1 adds, each one a root-mounted backend segment. */
const R1_ADDED_KEYS = [
  '/guardians',
  '/placement-tests',
  '/placement-results',
  '/templates',
  '/reports',
  '/operational-forms',
  '/documents',
  '/receipts',
  '/certificates',
] as const

describe('R-1 — the proxy allowlist itself', () => {
  it('is the 21 pre-R-1 prefixes followed by the 9 R-1 prefixes, in that order', () => {
    expect(PROXY_KEYS).toEqual([...PRE_R1_KEYS, ...R1_ADDED_KEYS])
  })

  it('kept every pre-R-1 prefix — R-1 is purely additive', () => {
    for (const key of PRE_R1_KEYS) expect(PROXY_KEYS).toContain(key)
    expect(PROXY_KEYS).toHaveLength(PRE_R1_KEYS.length + R1_ADDED_KEYS.length)
  })

  it('added no prefix twice', () => {
    expect(new Set(PROXY_KEYS).size).toBe(PROXY_KEYS.length)
  })

  it('has no prefix that shadows another, so insertion order cannot misroute', () => {
    const shadowing: string[] = []
    for (const a of PROXY_KEYS) {
      for (const b of PROXY_KEYS) {
        if (a !== b && b.startsWith(a)) shadowing.push(`${a} shadows ${b}`)
      }
    }
    expect(shadowing).toEqual([])
  })
})

describe('R-1 — every entry forwards verbatim to the one backend origin', () => {
  const apiTarget = proxy['/api']?.target

  it('points every prefix at the same target the pre-existing /api entry uses', () => {
    expect(typeof apiTarget).toBe('string')
    expect(apiTarget).toBeTruthy()
    for (const key of PROXY_KEYS) expect(proxy[key].target).toBe(apiTarget)
  })

  it('sets changeOrigin on every prefix', () => {
    for (const key of PROXY_KEYS) expect(proxy[key].changeOrigin).toBe(true)
  })

  // No rewrite anywhere is what makes "reaches the intended backend path"
  // true: the URL resolvePath produced is the URL the backend receives.
  it('declares no rewrite on any prefix, so the path is forwarded unchanged', () => {
    for (const key of PROXY_KEYS) expect(proxy[key].rewrite).toBeUndefined()
  })

  it('keeps the text/html bypass on every prefix', () => {
    for (const key of PROXY_KEYS) expect(typeof proxy[key].bypass).toBe('function')
  })
})

describe('R-1 — the 9 newly proxied families reach their backend mount', () => {
  // logical path handed to api.* → URL on the wire → exact proxy entry.
  const cases: ReadonlyArray<readonly [string, string, string]> = [
    // Guardian HTTP surface — declared in students.py, not a guardians.py.
    ['/api/v1/guardians', '/guardians', '/guardians'],
    ['/api/v1/guardians/g-1', '/guardians/g-1', '/guardians'],
    ['/api/v1/guardians/g-1/students', '/guardians/g-1/students', '/guardians'],
    // Admission placement sub-resources — top-level in admission.py.
    ['/api/v1/placement-tests/pt-1/result', '/placement-tests/pt-1/result', '/placement-tests'],
    [
      '/api/v1/placement-results/pr-1/level-overrides',
      '/placement-results/pr-1/level-overrides',
      '/placement-results',
    ],
    // ADR-045 document engine T1-T5.
    ['/api/v1/templates', '/templates', '/templates'],
    ['/api/v1/templates/t-1/versions', '/templates/t-1/versions', '/templates'],
    ['/api/v1/reports', '/reports', '/reports'],
    ['/api/v1/reports/r-1/preview', '/reports/r-1/preview', '/reports'],
    ['/api/v1/operational-forms', '/operational-forms', '/operational-forms'],
    ['/api/v1/operational-forms/of-1/generate', '/operational-forms/of-1/generate', '/operational-forms'],
    ['/api/v1/documents', '/documents', '/documents'],
    ['/api/v1/documents/d-1', '/documents/d-1', '/documents'],
    ['/api/v1/receipts', '/receipts', '/receipts'],
    ['/api/v1/receipts/rc-1', '/receipts/rc-1', '/receipts'],
    ['/api/v1/certificates', '/certificates', '/certificates'],
    ['/api/v1/certificates/eligibility', '/certificates/eligibility', '/certificates'],
  ]

  it.each(cases)('%s → %s via %s', (logical, url, key) => {
    expect(wire(logical)).toEqual({ url, key })
  })

  it('covers all 9 families', () => {
    const covered = new Set(cases.map(([, , key]) => key))
    expect([...covered].sort()).toEqual([...R1_ADDED_KEYS].sort())
  })
})

describe('R-1 — identity families still keep /api/v1 and ride the /api entry', () => {
  const cases: ReadonlyArray<readonly [string, string]> = [
    ['/api/v1/auth/login', '/api'],
    ['/api/v1/auth/refresh', '/api'],
    ['/api/v1/auth/logout', '/api'],
    ['/api/v1/users', '/api'],
    ['/api/v1/users/me', '/api'],
    ['/api/v1/users/u-9/roles', '/api'],
    ['/api/v1/roles', '/api'],
    ['/api/v1/roles/r-1/permissions/students.view', '/api'],
    ['/api/v1/permissions', '/api'],
    ['/api/v1/permissions/check', '/api'],
    ['/api/v1/tenants', '/api'],
    ['/api/v1/tenants/switch', '/api'],
  ]

  it.each(cases)('%s is proxied unchanged via %s', (logical, key) => {
    expect(wire(logical)).toEqual({ url: logical, key })
  })
})

describe('R-1 — root-mounted learning sessions keep their existing behaviour', () => {
  it('GET|POST /sessions stays a root request on the /sessions entry', () => {
    expect(wire('/api/v1/sessions')).toEqual({ url: '/sessions', key: '/sessions' })
  })

  it('POST /sessions/{id}/attendance stays a root request on the /sessions entry', () => {
    expect(wire('/api/v1/sessions/s-1/attendance')).toEqual({
      url: '/sessions/s-1/attendance',
      key: '/sessions',
    })
  })
})

describe('R-1 — the /sessions ambiguity resolves to two different backend paths', () => {
  // identity/sessions.py is mounted at /api/v1/sessions; attendance.py mounts
  // LEARNING sessions at the root. Both must survive, and they must not
  // collapse onto one another.
  it('sends identity session reads to /api/v1/sessions/... and learning to /sessions', () => {
    const identity = wire('/api/v1/sessions/user/u-9')
    const learning = wire('/api/v1/sessions')
    expect(identity).toEqual({ url: '/api/v1/sessions/user/u-9', key: '/api' })
    expect(learning).toEqual({ url: '/sessions', key: '/sessions' })
    expect(identity.url).not.toBe(learning.url)
  })

  it('does not let the /sessions entry claim an identity session URL at all', () => {
    // Not merely an ordering accident: the context genuinely does not match.
    expect(doesProxyContextMatchUrl('/sessions', '/api/v1/sessions/user/u-9')).toBe(false)
    expect(doesProxyContextMatchUrl('/sessions', '/api/v1/sessions/u-9/active')).toBe(false)
  })

  it('keeps the other identity session reads under /api/v1', () => {
    expect(wire('/api/v1/sessions/user/u-9/active')).toEqual({
      url: '/api/v1/sessions/user/u-9/active',
      key: '/api',
    })
    expect(wire('/api/v1/sessions/s-1')).toEqual({ url: '/api/v1/sessions/s-1', key: '/api' })
  })
})

describe('R-1 — attendance and the rest of the Teaching BC do not regress', () => {
  const cases: ReadonlyArray<readonly [string, string, string]> = [
    ['/api/v1/attendance', '/attendance', '/attendance'],
    ['/api/v1/attendance/summary', '/attendance/summary', '/attendance'],
    ['/api/v1/enrollments', '/enrollments', '/enrollments'],
    ['/api/v1/enrollments/e-1/attendance', '/enrollments/e-1/attendance', '/enrollments'],
    ['/api/v1/lessons/l-1/start', '/lessons/l-1/start', '/lessons'],
    ['/api/v1/lessons/l-1/complete', '/lessons/l-1/complete', '/lessons'],
    ['/api/v1/groups/g-1', '/groups/g-1', '/groups'],
    ['/api/v1/students/s-1', '/students/s-1', '/students'],
    ['/api/v1/teachers', '/teachers', '/teachers'],
    ['/api/v1/classes', '/classes', '/classes'],
    ['/api/v1/admission-requests/ar-1', '/admission-requests/ar-1', '/admission-requests'],
    ['/api/v1/assessments/a-1', '/assessments/a-1', '/assessments'],
    ['/api/v1/finance/invoices', '/finance/invoices', '/finance'],
    ['/api/v1/curricula/c-1', '/curricula/c-1', '/curricula'],
    ['/api/v1/subjects', '/subjects', '/subjects'],
    ['/api/v1/programs/p-1', '/programs/p-1', '/programs'],
    ['/api/v1/levels', '/levels', '/levels'],
    ['/api/v1/scopes', '/scopes', '/scopes'],
    ['/api/v1/academic-years', '/academic-years', '/academic-years'],
  ]

  it.each(cases)('%s → %s via %s', (logical, url, key) => {
    expect(wire(logical)).toEqual({ url, key })
  })
})

describe('R-1 — ADR-044 Books prefixes keep routing to their own entries', () => {
  const cases: ReadonlyArray<readonly [string, string, string]> = [
    ['/api/v1/book-source-books', '/book-source-books', '/book-source-books'],
    ['/api/v1/book-source-books/sb-1', '/book-source-books/sb-1', '/book-source-books'],
    ['/api/v1/book-products', '/book-products', '/book-products'],
    ['/api/v1/book-products/bp-1', '/book-products/bp-1', '/book-products'],
    ['/api/v1/book-packages', '/book-packages', '/book-packages'],
    ['/api/v1/book-packages/pk-1/versions', '/book-packages/pk-1/versions', '/book-packages'],
  ]

  it.each(cases)('%s → %s via %s', (logical, url, key) => {
    expect(wire(logical)).toEqual({ url, key })
  })

  it('keeps the three Books entries mutually exclusive', () => {
    const books = ['/book-source-books', '/book-products', '/book-packages'] as const
    for (const a of books) {
      for (const b of books) {
        if (a !== b) expect(doesProxyContextMatchUrl(a, b)).toBe(false)
      }
    }
  })
})

describe('R-1 — a query string changes neither the wire path nor the entry', () => {
  // get() appends the query string BEFORE resolvePath runs, so classification
  // has to happen on the route alone; Vite then matches against the full
  // req.url, query string included.
  const cases: ReadonlyArray<readonly [string, string, string]> = [
    ['/api/v1/students?search=ali&limit=20', '/students?search=ali&limit=20', '/students'],
    ['/api/v1/reports?is_active=true', '/reports?is_active=true', '/reports'],
    [
      '/api/v1/operational-forms?is_active=false',
      '/operational-forms?is_active=false',
      '/operational-forms',
    ],
    ['/api/v1/documents?student_id=s-1', '/documents?student_id=s-1', '/documents'],
    ['/api/v1/templates?category=report', '/templates?category=report', '/templates'],
    ['/api/v1/receipts?invoice_id=i-1', '/receipts?invoice_id=i-1', '/receipts'],
    ['/api/v1/certificates?student_id=s-1', '/certificates?student_id=s-1', '/certificates'],
    ['/api/v1/guardians?search=fatima', '/guardians?search=fatima', '/guardians'],
    ['/api/v1/groups?academic_year_id=y-1', '/groups?academic_year_id=y-1', '/groups'],
    ['/api/v1/sessions?group_id=g-1', '/sessions?group_id=g-1', '/sessions'],
  ]

  it.each(cases)('%s → %s via %s', (logical, url, key) => {
    expect(wire(logical)).toEqual({ url, key })
  })

  it('leaves an identity query string under /api/v1', () => {
    expect(wire('/api/v1/users?limit=1')).toEqual({ url: '/api/v1/users?limit=1', key: '/api' })
    expect(wire('/api/v1/roles?include=permissions')).toEqual({
      url: '/api/v1/roles?include=permissions',
      key: '/api',
    })
  })

  it('classifies an identity session read by its route, not by its query string', () => {
    expect(wire('/api/v1/sessions/user/u-9?active=true')).toEqual({
      url: '/api/v1/sessions/user/u-9?active=true',
      key: '/api',
    })
  })
})

describe('R-1 — the bypass keeps SPA deep links working after the new entries', () => {
  const html = { headers: { accept: 'text/html,application/xhtml+xml,application/xml;q=0.9' } }
  const json = { headers: { accept: 'application/json' } }
  const none = { headers: {} }

  it('serves index.html for a page navigation on every prefix', () => {
    for (const key of PROXY_KEYS) expect(proxy[key].bypass?.(html)).toBe('/index.html')
  })

  it('proxies an API request on every prefix', () => {
    for (const key of PROXY_KEYS) {
      expect(proxy[key].bypass?.(json)).toBeUndefined()
      expect(proxy[key].bypass?.(none)).toBeUndefined()
    }
  })

  // Seven of the nine new prefixes are ALSO client-side routes in App.tsx, so
  // without the bypass a reload of /reports would have been proxied to the API
  // instead of rendering the page. This is the regression R-1 must not cause.
  it('still renders the client-side route that shares a name with a new prefix', () => {
    const spaRoutes = [
      '/guardians',
      '/templates',
      '/reports',
      '/operational-forms',
      '/documents',
      '/receipts',
      '/certificates',
    ] as const
    for (const route of spaRoutes) {
      expect(PROXY_KEYS).toContain(route)
      expect(proxy[route].bypass?.(html)).toBe('/index.html')
    }
  })
})

describe('R-1 — nothing was broadened beyond the verified backend segments', () => {
  it('leaves the dev server and its own assets unproxied', () => {
    const notApi = [
      '/',
      '/index.html',
      '/src/main.tsx',
      '/src/api/client.ts',
      '/assets/index-a1b2c3.js',
      '/@vite/client',
      '/@react-refresh',
      '/node_modules/.vite/deps/react.js',
      '/favicon.ico',
      '/vite.svg',
    ]
    for (const url of notApi) expect(matchedProxyKey(url)).toBeNull()
  })

  // Both were PA-01 candidates. Neither is mounted anywhere in the backend —
  // /curricula (plural) is the real router, and the PA-01 `curricula.view`
  // finding is a permission-scope naming defect in AdmissionEnroll.tsx, not a
  // route — so adding either prefix would have proxied a URL that does not
  // exist. R-1 deliberately did not add them.
  it('does not proxy /curriculum or /terms, which have no backend mount', () => {
    for (const url of ['/curriculum', '/curriculum/c-1', '/terms', '/terms/t-1']) {
      expect(matchedProxyKey(url)).toBeNull()
    }
    expect(PROXY_KEYS).not.toContain('/curriculum')
    expect(PROXY_KEYS).not.toContain('/terms')
  })

  it('still proxies the real /curricula router', () => {
    expect(matchedProxyKey('/curricula')).toBe('/curricula')
  })
})








