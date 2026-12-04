import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import AcademicCatalog from './AcademicCatalog'

const SUBJECT = 'sub-en'
const PROGRAM = 'prg-fnf'
const CURRICULUM = 'cur-fnf'
const LEVEL = 'lvl-fnf-l1'
const PRODUCT_ENTITY = 'prod-entity-1'
const PACKAGE = 'pkg-fnf-l1'

const FULL = [
  'subjects.view',
  'programs.view',
  'curriculum.view',
  'levels.view',
  'levels.update',
  'scopes.view',
  'books.view',
  'books.manage',
]

function seedBackend(permissions: string[]) {
  const ok = (data: unknown) => ({ ok: true, status: 200, json: async () => data }) as Response
  vi.stubGlobal('fetch', vi.fn(async (url: RequestInfo) => {
    const u = String(url)
    if (u.endsWith('/auth/login')) return ok({ access_token: 'tok', refresh_token: 'rt' })
    if (u.endsWith('/users/me')) {
      return ok({ user_id: 'u1', roles: ['School Admin'], permissions, tenant_id: 't1' })
    }
    if (u.endsWith('/subjects')) {
      return ok([{ id: SUBJECT, code: 'ENG', name: 'English', is_active: true, display_order: 1 }])
    }
    if (u.endsWith('/book-source-books')) {
      return ok([{ id: 'src-1', title: 'Family and Friends 1 Class Book' }])
    }
    if (u.endsWith('/book-products')) {
      return ok([{
        id: 'prod-v1',
        entity_id: PRODUCT_ENTITY,
        level_id: LEVEL,
        name: 'Family and Friends 1 Class Book',
        code: 'FNF-L1-CB',
        status: 'ACTIVE',
      }])
    }
    if (u.endsWith('/book-packages')) {
      return ok([{
        id: PACKAGE,
        entity_id: PACKAGE,
        level_id: LEVEL,
        name: 'Level 1 package',
        code: 'PKG-FNF-L1',
        description: null,
        status: 'ACTIVE',
        items: [{ product_entity_id: PRODUCT_ENTITY, product_version_id: 'prod-v1' }],
      }])
    }
    if (u.endsWith('/programs')) {
      return ok([{ id: PROGRAM, code: 'FNF', name: 'Family and Friends', is_active: true, subject_id: SUBJECT }])
    }
    if (u.endsWith('/curricula')) {
      return ok([{ id: CURRICULUM, program_id: PROGRAM, code: 'FNF', name: 'Family and Friends', is_active: true }])
    }
    if (u.endsWith('/levels')) {
      return ok([{ id: LEVEL, code: 'L1', name: 'Level 1', curriculum_id: CURRICULUM, is_active: true }])
    }
    return ok([])
  }) as unknown as typeof fetch)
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

async function renderCatalog(permissions: string[]) {
  seedBackend(permissions)
  render(
    <MemoryRouter initialEntries={['/academics/catalog']}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/academics/catalog" element={<AcademicCatalog />} />
            <Route path="/subjects" element={<div>subjects-admin</div>} />
            <Route path="/programs" element={<div>programs-admin</div>} />
            <Route path="/programs/:programId/curricula" element={<div>curricula-admin</div>} />
            <Route path="/levels/:levelId/edit" element={<div>level-edit</div>} />
            <Route path="/levels/:levelId/scopes" element={<div>scopes-admin</div>} />
            <Route path="/levels/:levelId/books" element={<div>book-products-admin</div>} />
            <Route path="/levels/:levelId/book-packages" element={<div>book-packages-admin</div>} />
            <Route path="/books" element={<div>books-admin</div>} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  await waitFor(() => expect(screen.getByText('Academic Catalog')).toBeTruthy())
}

async function openLevel() {
  fireEvent.click(screen.getByText('English'))
  await waitFor(() => expect(screen.getByText('Family and Friends')).toBeTruthy())
  fireEvent.click(screen.getByText('Family and Friends'))
  await waitFor(() => expect(screen.getByText('Level 1')).toBeTruthy())
  fireEvent.click(screen.getByText('Level 1'))
  await waitFor(() => expect(screen.getByText('Family and Friends — Level 1 (L1)')).toBeTruthy())
}

function href(label: string): string | null {
  return screen.getByText(label).closest('a')?.getAttribute('href') ?? null
}

describe('AcademicCatalog management reachability', () => {
  beforeEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('keeps Subject, Program and Book administration reachable from the catalog landing', async () => {
    await renderCatalog(FULL)

    expect(href('Manage Subjects')).toBe('/subjects')
    expect(href('Manage Programs')).toBe('/programs')
    expect(href('Manage Books')).toBe('/books')
  })

  it('reaches Curriculum and Level administration from the program drilldown', async () => {
    await renderCatalog(FULL)

    fireEvent.click(screen.getByText('English'))
    await waitFor(() => expect(screen.getByText('Family and Friends')).toBeTruthy())
    fireEvent.click(screen.getByText('Family and Friends'))

    await waitFor(() => expect(href('Manage Curricula')).toBe(`/programs/${PROGRAM}/curricula`))
    expect(screen.getByText('Level 1')).toBeTruthy()
  })

  it('reaches Level, Scope, Book Product and Book Package administration from the level drilldown', async () => {
    await renderCatalog(FULL)
    await openLevel()

    expect(href('Manage Level')).toBe(`/levels/${LEVEL}/edit`)
    expect(href('Manage Scopes')).toBe(`/levels/${LEVEL}/scopes`)
    expect(href('Manage Book Products')).toBe(`/levels/${LEVEL}/books`)
    expect(href('Manage Book Packages')).toBe(`/levels/${LEVEL}/book-packages`)
  })

  it('offers no management link without the matching read or update permission', async () => {
    await renderCatalog(['subjects.view', 'programs.view', 'levels.view'])
    await openLevel()

    expect(screen.queryByText('Manage Curricula')).toBeNull()
    expect(screen.queryByText('Manage Level')).toBeNull()
    expect(screen.queryByText('Manage Scopes')).toBeNull()
    expect(screen.queryByText('Manage Book Products')).toBeNull()
    expect(screen.queryByText('Manage Book Packages')).toBeNull()
  })
})
