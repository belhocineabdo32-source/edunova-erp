// REPAIR-03 — operator-facing permission language, verified at both layers.
//
// The repair is a presentation change with two halves, and this module tests
// both against the real screens rather than only against the helper:
//
//   STATIC  — a screen that gates itself and prints the reason.
//   DYNAMIC — a 403 the server produced, whose body named the code
//             ("Permission required: books.view") and which ~190 call sites
//             render as `error.message`.
//
// What must be true afterwards is one sentence: an operator reads what they
// cannot do, and never reads the identifier the gate was written in. The gate
// itself, the status code and the request that was not sent are unchanged, and
// each of those is asserted here too — a message repair that quietly relaxed an
// authorization check would pass a wording test and fail the product.

import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from './AuthContext'
import {
  CONTACT_HINT,
  GENERIC_DENIAL,
  PERMISSION_PHRASES,
  containsKnownPermissionCode,
  humanizeAuthorizationError,
  permissionActionText,
  permissionDenied,
  permissionRequiredNote,
} from './permissionMessages'
import SourceBooksList from '../screens/SourceBooksList'
import EnrollmentsList from '../screens/EnrollmentsList'

/** `module.action` — the shape of every canonical code, and of nothing else. */
const CODE_SHAPE = /[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+/
const CODES = Object.keys(PERMISSION_PHRASES)

const SOURCE_BOOKS = [
  { id: 'src-1', school_id: 't1', title: 'MAS Level 1', publisher_ref: 'MAS', is_active: true, created_at: '', updated_at: '' },
]

interface SeedOptions {
  permissions: string[]
  /** Wire body for the books read, to drive the DYNAMIC path. */
  forbidBooks?: string
}

const calls: string[] = []

function seedFetch({ permissions, forbidBooks }: SeedOptions) {
  calls.length = 0
  const fetchMock = vi.fn(async (url: RequestInfo) => {
    const u = String(url)
    calls.push(u)
    if (u.endsWith('/auth/login')) {
      return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    }
    if (u.endsWith('/users/me')) {
      return {
        ok: true,
        status: 200,
        json: async () => ({ user_id: 'u1', roles: ['School Admin'], permissions, tenant_id: 't1' }),
      } as Response
    }
    if (forbidBooks && u.includes('/book-source-books')) {
      return {
        ok: false,
        status: 403,
        json: async () => ({ detail: { code: 'FORBIDDEN', message: forbidBooks } }),
      } as Response
    }
    if (u.includes('/book-source-books')) {
      return { ok: true, status: 200, json: async () => SOURCE_BOOKS } as Response
    }
    return { ok: true, status: 200, json: async () => [] } as Response
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
}

function Harness({ children }: { children: React.ReactNode }) {
  const { login } = useAuth()
  return (
    <div>
      <button data-testid="do-login" onClick={() => void login('admin', 'pw')}>login</button>
      {children}
    </div>
  )
}

function renderScreen(node: React.ReactNode, opts: SeedOptions) {
  seedFetch(opts)
  render(
    <MemoryRouter>
      <AuthProvider>
        <Harness>{node}</Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  screen.getByTestId('do-login').click()
}

const pageText = () => document.body.textContent ?? ''

/**
 * Every canonical code currently visible on the page.
 *
 * Named rather than matched by shape so a failure says which code leaked, and
 * so ordinary prose containing a dot ("e.g.", a filename) cannot raise a false
 * alarm on a screen that is in fact clean.
 */
const leakedCodes = () => CODES.filter((code) => pageText().includes(code))

// §6.1 — every code the platform enforces has an operator sentence.
describe('REPAIR-03 §6.1 — a known code reads as words', () => {
  it('covers every canonical code with a sentence, not a transformation', () => {
    expect(CODES.length).toBeGreaterThan(90)
    for (const code of CODES) {
      const message = permissionDenied(code)
      expect(message.startsWith("You don't have permission to")).toBe(true)
      expect(message.endsWith('.')).toBe(true)
      // A phrase, not the code with its dot swapped for a space.
      expect(message).not.toBe(GENERIC_DENIAL)
    }
  })

  it('says the same thing about the two codes that mean the same thing', () => {
    // `curricula.view` and `curriculum.view` are both shipped. They are two
    // distinct gates and stay that way; to an operator they are one sentence.
    expect(permissionDenied('curricula.view')).toBe(permissionDenied('curriculum.view'))
    expect(permissionDenied('curricula.view')).toBe("You don't have permission to view curricula.")
  })

  it('reads the examples the repair was specified against', () => {
    expect(permissionDenied('curricula.view')).toBe("You don't have permission to view curricula.")
    expect(permissionDenied('levels.view')).toBe("You don't have permission to view levels.")
    expect(permissionDenied('students.view')).toBe("You don't have permission to view students.")
    expect(permissionDenied('groups.view')).toBe("You don't have permission to view groups.")
  })

  it('adds the contact hint only where the operator has somewhere to go', () => {
    expect(permissionDenied('levels.view', { contact: true }))
      .toBe(`You don't have permission to view levels. ${CONTACT_HINT}`)
    expect(permissionDenied('levels.view')).not.toContain(CONTACT_HINT)
  })

  it('collapses several codes into one clause instead of a list of gates', () => {
    expect(permissionActionText(['subjects.view', 'programs.view', 'levels.view']))
      .toBe('view subjects, programs and levels')
    expect(permissionDenied(['curricula.view', 'levels.view']))
      .toBe("You don't have permission to view curricula and levels.")
    expect(permissionDenied(['groups.view', 'groups.update']))
      .toBe("You don't have permission to view groups and edit groups.")
  })

  it('phrases the inline note for a value that cannot be read', () => {
    expect(permissionRequiredNote('enrollments.view', 'number'))
      .toBe('number hidden without permission to view enrollments')
    expect(permissionRequiredNote('programs.view'))
      .toBe('name hidden without permission to view programs')
  })
})

// §6.2 — the load-bearing negative. Asserted over the whole code table at the
// helper, and over rendered pages at the presentation layer.
describe('REPAIR-03 §6.2 — no operator message carries an identifier', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('emits no `module.action` token for any code, in any form', () => {
    for (const code of CODES) {
      for (const message of [
        permissionDenied(code),
        permissionDenied(code, { contact: true }),
        permissionRequiredNote(code),
        permissionRequiredNote(code, 'number'),
      ]) {
        expect(message).not.toContain(code)
        expect(message).not.toMatch(CODE_SHAPE)
      }
    }
  })

  it('emits none for a multi-code message either', () => {
    const message = permissionDenied(CODES, { contact: true })
    expect(message).not.toMatch(CODE_SHAPE)
  })

  it('leaves no identifier on a statically blocked screen', async () => {
    // STATIC path, real screen: the gate refuses before any read is attempted.
    renderScreen(<SourceBooksList />, { permissions: ['students.view'] })
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
    expect(screen.getByText(`You don't have permission to view books. ${CONTACT_HINT}`)).toBeTruthy()
    expect(leakedCodes()).toEqual([])
  })

  it('leaves no identifier on a second, unrelated blocked screen', async () => {
    renderScreen(<EnrollmentsList />, { permissions: ['students.view'] })
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
    expect(screen.getByText(`You don't have permission to view enrollments. ${CONTACT_HINT}`)).toBeTruthy()
    expect(leakedCodes()).toEqual([])
  })

  it('leaves no identifier when the server itself named the code', async () => {
    // DYNAMIC path, real screen: the gate allows the read, the server refuses it,
    // and the screen renders `error.message` exactly as ~190 call sites do.
    renderScreen(<SourceBooksList />, {
      permissions: ['books.view'],
      forbidBooks: 'Permission required: books.view',
    })
    await waitFor(() => expect(
      screen.getByText(`You don't have permission to view books. ${CONTACT_HINT}`),
    ).toBeTruthy())
    expect(leakedCodes()).toEqual([])
  })
})

// §6.3 — an unknown code is dropped, not transformed. Saying "you don't have
// foo.bar permission" teaches the operator nothing they can act on.
describe('REPAIR-03 §6.3 — an unknown code degrades safely', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('falls back to the generic refusal', () => {
    expect(permissionDenied('foo.bar')).toBe(GENERIC_DENIAL)
    expect(permissionDenied('foo.bar')).not.toContain('foo.bar')
    expect(permissionDenied('foo.bar', { contact: true })).toBe(`${GENERIC_DENIAL} ${CONTACT_HINT}`)
  })

  it('falls back for an inline note as well', () => {
    expect(permissionRequiredNote('foo.bar', 'number')).toBe('number hidden without permission')
    expect(permissionRequiredNote('foo.bar')).not.toContain('foo.bar')
  })

  it('keeps the codes it does recognise and drops only the rest', () => {
    expect(permissionDenied(['levels.view', 'foo.bar']))
      .toBe("You don't have permission to view levels.")
  })

  it('recognises nothing outside the canonical table', () => {
    expect(containsKnownPermissionCode('Permission required: foo.bar')).toBe(false)
    expect(containsKnownPermissionCode('Permission required: levels.view')).toBe(true)
  })

  it('reaches the operator as the generic refusal, on a real screen', async () => {
    renderScreen(<SourceBooksList />, {
      permissions: ['books.view'],
      forbidBooks: 'Permission required: books.somethingelse',
    })
    await waitFor(() => expect(screen.getByText(`${GENERIC_DENIAL} ${CONTACT_HINT}`)).toBeTruthy())
    expect(pageText()).not.toContain('books.somethingelse')
  })
})

// §6.4 — the repair narrows what the operator reads, never what the application
// decides. Nothing here may pass that a relaxed gate would also pass.
describe('REPAIR-03 §6.4 — authorization behaviour is unchanged', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('still withholds the request the gate refused', async () => {
    renderScreen(<SourceBooksList />, { permissions: ['students.view'] })
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
    // The screen said why, and asked the server for nothing it may not read.
    expect(calls.some((u) => u.includes('/book-source-books'))).toBe(false)
  })

  it('rewrites only the sentence of a 403, not its status or its code', () => {
    // Guarded at the helper because this is the property the API client relies
    // on: `humanizeAuthorizationError` is handed the status and returns text.
    expect(humanizeAuthorizationError(403, 'Permission required: levels.view'))
      .toBe(`You don't have permission to view levels. ${CONTACT_HINT}`)
    // A 403 already written for a human passes through byte for byte.
    for (const message of [
      'You do not have access to this group',
      'No active tenant for the current user',
      'Admin access required',
    ]) {
      expect(humanizeAuthorizationError(403, message)).toBe(message)
    }
  })

  it('touches no status other than 403', () => {
    const wire = 'Permission required: levels.view'
    for (const status of [200, 400, 401, 404, 409, 422, 500]) {
      expect(humanizeAuthorizationError(status, wire)).toBe(wire)
    }
  })

  it('does not decide anything itself', () => {
    // A denial sentence is producible for a code the caller holds: the helper is
    // told what to say, never asked whether to say it. The gate stays upstream.
    expect(permissionDenied('books.view')).toBe("You don't have permission to view books.")
  })
})

// §6.5 — the authorized screen is the one the operator had before.
describe('REPAIR-03 §6.5 — a permitted principal sees no change', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('renders the data, and no refusal of any kind', async () => {
    renderScreen(<SourceBooksList />, { permissions: ['books.view'] })
    await waitFor(() => expect(screen.getByText('Books')).toBeTruthy())
    screen.getByText('Source Books').click()
    await waitFor(() => expect(screen.getByText('MAS Level 1')).toBeTruthy())
    expect(screen.getByText('MAS')).toBeTruthy()
    expect(screen.queryByText('No access')).toBeNull()
    expect(pageText()).not.toContain("You don't have permission")
    expect(pageText()).not.toContain(CONTACT_HINT)
    expect(calls.some((u) => u.includes('/book-source-books'))).toBe(true)
  })

  it('leaves a non-authorization error exactly as the server wrote it', () => {
    // Not every failure is a permission problem, and the repair must not make
    // one look like one.
    expect(humanizeAuthorizationError(409, 'This group is full')).toBe('This group is full')
    expect(humanizeAuthorizationError(422, 'level_id: field required')).toBe('level_id: field required')
  })
})
