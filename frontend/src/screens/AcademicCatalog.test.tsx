import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import AcademicCatalog from './AcademicCatalog'

// P0 — the Academic Catalog is the sanctioned entry point to the academic
// configuration screens. D1 UX V2 deliberately keeps Subjects/Programs OUT of
// the primary nav ("Academic structures are not in primary nav; they live
// inside Academic Catalog"), and nothing else in the shell links to /subjects,
// /programs or /books — those three admin clusters were reachable only by
// typing the URL. These tests pin that the catalog really does provide the
// entry points, each gated on the same read permission its destination
// enforces, so nothing is offered that the destination would then refuse.

function seedBackend(permissions: string[]) {
  const calls: Array<{ url: string }> = []
  const ok = (data: unknown) =>
    ({ ok: true, status: 200, json: async () => data }) as Response
  const fetchMock = vi.fn(async (url: RequestInfo) => {
    const u = String(url)
    calls.push({ url: u })
    if (u.endsWith('/auth/login')) return ok({ access_token: 'tok', refresh_token: 'rt' })
    if (u.endsWith('/users/me')) {
      return ok({ user_id: 'u1', roles: ['School Admin'], permissions, tenant_id: 't1' })
    }
    // The catalog reads seven collections (subjects, programs, curricula,
    // levels, book-packages, book-products, book-source-books) and stays in its
    // loading state until every one has answered, so the catch-all must be an
    // array rather than an object.
    return ok([])
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return calls
}

function Harness({ children }: { children: React.ReactNode }) {
  const { login } = useAuth()
  return (
    <div>
      <button data-testid="do-login" onClick={() => void login('admin@example.com', 'password1')}>login</button>
      {children}
    </div>
  )
}

function renderCatalog(permissions: string[]) {
  seedBackend(permissions)
  return render(
    <MemoryRouter initialEntries={['/academics/catalog']}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/academics/catalog" element={<AcademicCatalog />} />
            <Route path="/subjects" element={<div>subjects-admin</div>} />
            <Route path="/programs" element={<div>programs-admin</div>} />
            <Route path="/books" element={<div>books-admin</div>} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
}

const FULL = ['subjects.view', 'programs.view', 'books.view']

async function landed() {
  fireEvent.click(screen.getByTestId('do-login'))
  await waitFor(() => expect(screen.getByText('Academic Catalog')).toBeTruthy())
}

beforeEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('AcademicCatalog — academic configuration entry points', () => {
  it('offers Subject, Program and Book administration to a fully permitted operator', async () => {
    renderCatalog(FULL)
    await landed()

    expect(screen.getByText('Manage Subjects').closest('a')?.getAttribute('href')).toBe('/subjects')
    expect(screen.getByText('Manage Programs').closest('a')?.getAttribute('href')).toBe('/programs')
    expect(screen.getByText('Manage Books').closest('a')?.getAttribute('href')).toBe('/books')
  })

  it('navigates through to the Subjects admin screen', async () => {
    renderCatalog(FULL)
    await landed()

    fireEvent.click(screen.getByText('Manage Subjects'))
    await waitFor(() => expect(screen.getByText('subjects-admin')).toBeTruthy())
  })

  it('navigates through to the Programs admin screen', async () => {
    renderCatalog(FULL)
    await landed()

    fireEvent.click(screen.getByText('Manage Programs'))
    await waitFor(() => expect(screen.getByText('programs-admin')).toBeTruthy())
  })

  it('offers only the destinations the operator may read', async () => {
    renderCatalog(['programs.view'])
    await landed()

    expect(screen.getByText('Manage Programs')).toBeTruthy()
    expect(screen.queryByText('Manage Subjects')).toBeNull()
    expect(screen.queryByText('Manage Books')).toBeNull()
  })

  it('accepts books.manage as sufficient for the Books entry point', async () => {
    renderCatalog(['books.manage'])
    await landed()

    expect(screen.getByText('Manage Books')).toBeTruthy()
    expect(screen.queryByText('Manage Subjects')).toBeNull()
    expect(screen.queryByText('Manage Programs')).toBeNull()
  })

  it('offers no admin entry point without any academic read permission', async () => {
    renderCatalog([])
    await landed()

    expect(screen.queryByText('Manage Subjects')).toBeNull()
    expect(screen.queryByText('Manage Programs')).toBeNull()
    expect(screen.queryByText('Manage Books')).toBeNull()
  })

  it('keeps the entry points alongside the honest empty state, so "configure a subject and a program first" is actionable', async () => {
    renderCatalog(FULL)
    await landed()

    // No program is configured, so the catalog says so plainly — and the
    // instruction it gives can now actually be followed from this screen.
    expect(screen.getByText('No programs to browse')).toBeTruthy()
    expect(screen.getByText('Manage Subjects')).toBeTruthy()
    expect(screen.getByText('Manage Programs')).toBeTruthy()
  })
})
