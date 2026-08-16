import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import ProgramsList from './ProgramsList'
import CurriculaList from './CurriculaList'
import CurriculumForm from './CurriculumForm'
import LevelsList from './LevelsList'
import LevelForm from './LevelForm'
import ScopesList from './ScopesList'
import ScopeForm from './ScopeForm'

// ADR-044 Phase 1 — Academic configuration chain screens
// (Program → Curriculum → Level → Scope).

const PROGRAM = 'prg-1'
const CURRICULUM = 'cur-1'
const LEVEL = 'lvl-1'
const SCOPE = 'scp-1'

interface FetchCall {
  url: string
  init?: RequestInit
}

const ADMIN_PERMS = [
  'programs.view', 'curriculum.view', 'curriculum.create',
  'curriculum.update', 'curriculum.delete', 'levels.view',
  'levels.create', 'levels.update', 'levels.delete',
  'scopes.view', 'scopes.create', 'scopes.update', 'scopes.delete',
]

function seedBackend(permissions: string[]) {
  const calls: FetchCall[] = []
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    calls.push({ url: u, init })
    if (u.endsWith('/auth/login')) {
      return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    }
    if (u.endsWith('/users/me')) {
      return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['School Admin'], permissions, tenant_id: 't1' }) } as Response
    }
    if (u.endsWith('/programs')) {
      return { ok: true, status: 200, json: async () => ([{ id: PROGRAM, code: 'PRG-B1', name: 'Beginner Track', is_active: true }]) } as Response
    }
    if (u.includes('/curricula?program_id=')) {
      return { ok: true, status: 200, json: async () => ([{ id: CURRICULUM, school_id: 't1', program_id: PROGRAM, code: 'CUR-B1', name: 'Beginner Curriculum', display_order: 1, is_active: true, created_at: '2026-01-01', updated_at: '2026-01-01' }]) } as Response
    }
    if (u.endsWith(`/curricula/${CURRICULUM}`)) {
      return { ok: true, status: 200, json: async () => ({ id: CURRICULUM, school_id: 't1', program_id: PROGRAM, code: 'CUR-B1', name: 'Beginner Curriculum', display_order: 1, is_active: true, created_at: '2026-01-01', updated_at: '2026-01-01' }) } as Response
    }
    if (u.endsWith('/curricula') && init?.method === 'POST') {
      return { ok: true, status: 201, json: async () => ({ id: 'cur-new', school_id: 't1', program_id: PROGRAM, code: 'CUR-NEW', name: 'New Curriculum', display_order: 1, is_active: true, created_at: '2026-01-01', updated_at: '2026-01-01' }) } as Response
    }
    if (u.includes('/levels?curriculum_id=')) {
      return { ok: true, status: 200, json: async () => ([{ id: LEVEL, school_id: 't1', curriculum_id: CURRICULUM, code: 'L1', name: 'Level 1', display_order: 1, is_active: true, created_at: '2026-01-01', updated_at: '2026-01-01' }]) } as Response
    }
    if (u.endsWith(`/levels/${LEVEL}`)) {
      return { ok: true, status: 200, json: async () => ({ id: LEVEL, school_id: 't1', curriculum_id: CURRICULUM, code: 'L1', name: 'Level 1', display_order: 1, is_active: true, created_at: '2026-01-01', updated_at: '2026-01-01' }) } as Response
    }
    if (u.endsWith('/levels') && init?.method === 'POST') {
      return { ok: true, status: 201, json: async () => ({ id: 'lvl-new', school_id: 't1', curriculum_id: CURRICULUM, code: 'L2', name: 'Level 2', display_order: 1, is_active: true, created_at: '2026-01-01', updated_at: '2026-01-01' }) } as Response
    }
    if (u.includes('/scopes?level_id=')) {
      return { ok: true, status: 200, json: async () => ([{ id: SCOPE, school_id: 't1', level_id: LEVEL, code: 'U-01', name: 'Unit 1', display_order: 1, is_active: true, created_at: '2026-01-01', updated_at: '2026-01-01' }]) } as Response
    }
    if (u.endsWith(`/scopes/${SCOPE}`)) {
      return { ok: true, status: 200, json: async () => ({ id: SCOPE, school_id: 't1', level_id: LEVEL, code: 'U-01', name: 'Unit 1', display_order: 1, is_active: true, created_at: '2026-01-01', updated_at: '2026-01-01' }) } as Response
    }
    if (u.endsWith('/scopes') && init?.method === 'POST') {
      return { ok: true, status: 201, json: async () => ({ id: 'scp-new', school_id: 't1', level_id: LEVEL, code: 'U-02', name: 'Unit 2', display_order: 1, is_active: true, created_at: '2026-01-01', updated_at: '2026-01-01' }) } as Response
    }
    return { ok: true, status: 200, json: async () => ({}) } as Response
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

function renderAt(path: string, permissions: string[]) {
  seedBackend(permissions)
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/programs" element={<ProgramsList />} />
            <Route path="/programs/:programId/curricula" element={<CurriculaList />} />
            <Route path="/programs/:programId/curricula/new" element={<CurriculumForm />} />
            <Route path="/curricula/:curriculumId/edit" element={<CurriculumForm />} />
            <Route path="/curricula/:curriculumId/levels" element={<LevelsList />} />
            <Route path="/curricula/:curriculumId/levels/new" element={<LevelForm />} />
            <Route path="/levels/:levelId/edit" element={<LevelForm />} />
            <Route path="/levels/:levelId/scopes" element={<ScopesList />} />
            <Route path="/levels/:levelId/scopes/new" element={<ScopeForm />} />
            <Route path="/scopes/:scopeId/edit" element={<ScopeForm />} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  vi.unstubAllGlobals()
})

describe('ProgramsList', () => {
  it('lists programs and links to their curricula', async () => {
    renderAt('/programs', ADMIN_PERMS)
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('PRG-B1')).toBeTruthy())
    expect(screen.getByText('Beginner Track')).toBeTruthy()
    expect(screen.getByText('Curricula →').getAttribute('href')).toBe(`/programs/${PROGRAM}/curricula`)
  })

  it('hides the curricula link without curriculum.view', async () => {
    renderAt('/programs', ['programs.view'])
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('PRG-B1')).toBeTruthy())
    expect(screen.queryByText('Curricula →')).toBeNull()
  })
})

describe('CurriculaList', () => {
  it('lists the program curricula and drills into levels', async () => {
    renderAt(`/programs/${PROGRAM}/curricula`, ADMIN_PERMS)
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('CUR-B1')).toBeTruthy())
    expect(screen.getByText('Beginner Curriculum')).toBeTruthy()
    expect(screen.getByText('Levels →').getAttribute('href')).toBe(`/curricula/${CURRICULUM}/levels`)
  })

  it('adds a curriculum via the certified CurriculumCreate payload (no tenant_id)', async () => {
    const calls = seedBackend(ADMIN_PERMS)
    render(
      <MemoryRouter initialEntries={[`/programs/${PROGRAM}/curricula/new`]}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/programs/:programId/curricula/new" element={<CurriculumForm />} />
              <Route path="/programs/:programId/curricula" element={<div>back</div>} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByLabelText('Code')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Code'), { target: { value: 'CUR-NEW' } })
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'New Curriculum' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create curriculum' }))
    await waitFor(() => expect(screen.getByText('back')).toBeTruthy())
    const post = calls.find((c) => c.url.endsWith('/curricula') && c.init?.method === 'POST')
    expect(post).toBeTruthy()
    const body = JSON.parse(String(post?.init?.body ?? '{}'))
    expect(body).toEqual({ code: 'CUR-NEW', name: 'New Curriculum', description: null, display_order: 1, is_active: true, program_id: PROGRAM })
  })
})

describe('LevelsList / LevelForm', () => {
  it('lists curriculum levels and drills into scopes', async () => {
    renderAt(`/curricula/${CURRICULUM}/levels`, ADMIN_PERMS)
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('L1')).toBeTruthy())
    expect(screen.getByText('Level 1')).toBeTruthy()
    expect(screen.getByText('Scopes →').getAttribute('href')).toBe(`/levels/${LEVEL}/scopes`)
  })

  it('adds a level anchored to the curriculum (no tenant_id)', async () => {
    const calls = seedBackend(ADMIN_PERMS)
    render(
      <MemoryRouter initialEntries={[`/curricula/${CURRICULUM}/levels/new`]}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/curricula/:curriculumId/levels/new" element={<LevelForm />} />
              <Route path="/curricula/:curriculumId/levels" element={<div>back</div>} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByLabelText('Code')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Code'), { target: { value: 'L2' } })
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Level 2' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create level' }))
    await waitFor(() => expect(screen.getByText('back')).toBeTruthy())
    const post = calls.find((c) => c.url.endsWith('/levels') && c.init?.method === 'POST')
    expect(post).toBeTruthy()
    const body = JSON.parse(String(post?.init?.body ?? '{}'))
    expect(body).toEqual({ code: 'L2', name: 'Level 2', description: null, display_order: 1, is_active: true, curriculum_id: CURRICULUM })
  })
})

describe('ScopesList / ScopeForm', () => {
  it('lists the level scopes (school-specific labels)', async () => {
    renderAt(`/levels/${LEVEL}/scopes`, ADMIN_PERMS)
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('U-01')).toBeTruthy())
    expect(screen.getByText('Unit 1')).toBeTruthy()
  })

  it('adds a scope anchored to the level (no tenant_id)', async () => {
    const calls = seedBackend(ADMIN_PERMS)
    render(
      <MemoryRouter initialEntries={[`/levels/${LEVEL}/scopes/new`]}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/levels/:levelId/scopes/new" element={<ScopeForm />} />
              <Route path="/levels/:levelId/scopes" element={<div>back</div>} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByLabelText('Code')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Code'), { target: { value: 'U-02' } })
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Unit 2' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create scope' }))
    await waitFor(() => expect(screen.getByText('back')).toBeTruthy())
    const post = calls.find((c) => c.url.endsWith('/scopes') && c.init?.method === 'POST')
    expect(post).toBeTruthy()
    const body = JSON.parse(String(post?.init?.body ?? '{}'))
    expect(body).toEqual({ code: 'U-02', name: 'Unit 2', description: null, display_order: 1, is_active: true, level_id: LEVEL })
  })
})
