import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import SubjectsList from './SubjectsList'
import SubjectForm from './SubjectForm'
import ProgramsList from './ProgramsList'
import ProgramForm from './ProgramForm'

// Academic Configuration UX completion — Subject & Program management.
// Backend contracts consumed (no backend changes):
//   Subject BC (ADR-036): subjects.view/create/update; NO delete —
//     deactivation replaces delete (R-1).
//   Program BC (ADR-031): programs.view/create/update/delete; delete guard
//     409 when referenced by curricula/enrollments/groups.

const SUBJECT = 'sub-1'
const PROGRAM = 'prg-1'

interface FetchCall {
  url: string
  init?: RequestInit
}

const SUBJ_PERMS = ['subjects.view', 'subjects.create', 'subjects.update']
const PROG_PERMS = ['programs.view', 'programs.create', 'programs.update', 'programs.delete', 'curriculum.view']

function seedBackend(permissions: string[], opts?: { deleteStatus?: number; deleteMessage?: string; requiresPlacementTest?: boolean }) {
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
    // --- Subjects ---
    if (u.endsWith(`/subjects/${SUBJECT}`) && init?.method === 'PUT') {
      const body = JSON.parse(String(init.body ?? '{}')) as Record<string, unknown>
      return {
        ok: true, status: 200,
        json: async () => ({ id: SUBJECT, school_id: 't1', code: 'ENG', name: 'English', description: null, display_order: 1, color: null, icon: null, is_active: body.is_active ?? true, created_at: '2026-01-01', updated_at: '2026-01-02' }),
      } as Response
    }
    if (u.endsWith(`/subjects/${SUBJECT}`)) {
      return { ok: true, status: 200, json: async () => ({ id: SUBJECT, school_id: 't1', code: 'ENG', name: 'English', description: null, display_order: 1, color: null, icon: null, is_active: true, created_at: '2026-01-01', updated_at: '2026-01-01' }) } as Response
    }
    if (u.endsWith('/subjects') && init?.method === 'POST') {
      return { ok: true, status: 201, json: async () => ({ id: 'sub-new', school_id: 't1', code: 'MATH', name: 'Mathematics', description: null, display_order: 1, color: null, icon: null, is_active: true, created_at: '2026-01-01', updated_at: '2026-01-01' }) } as Response
    }
    if (u.endsWith('/subjects')) {
      return { ok: true, status: 200, json: async () => ([{ id: SUBJECT, school_id: 't1', code: 'ENG', name: 'English', description: null, display_order: 1, color: null, icon: null, is_active: true, created_at: '2026-01-01', updated_at: '2026-01-01' }]) } as Response
    }
    // --- Programs ---
    if (u.endsWith(`/programs/${PROGRAM}`) && init?.method === 'PUT') {
      const body = JSON.parse(String(init.body ?? '{}')) as Record<string, unknown>
      return {
        ok: true, status: 200,
        json: async () => ({ id: PROGRAM, school_id: 't1', code: 'FNF', name: 'Family and Friends', description: null, display_order: 1, is_active: body.is_active ?? true, requires_placement_test: body.requires_placement_test ?? (opts?.requiresPlacementTest ?? false), created_at: '2026-01-01', updated_at: '2026-01-02' }),
      } as Response
    }
    if (u.endsWith(`/programs/${PROGRAM}`) && init?.method === 'DELETE') {
      return {
        ok: false, status: opts?.deleteStatus ?? 409,
        json: async () => ({ detail: { code: 'CONFLICT', message: opts?.deleteMessage ?? 'Program prg-1 is referenced by 1 row(s) in `curricula` — deletion refused', details: null } }),
      } as Response
    }
    if (u.endsWith(`/programs/${PROGRAM}`)) {
      return { ok: true, status: 200, json: async () => ({ id: PROGRAM, school_id: 't1', code: 'FNF', name: 'Family and Friends', description: null, display_order: 1, is_active: true, requires_placement_test: opts?.requiresPlacementTest ?? false, created_at: '2026-01-01', updated_at: '2026-01-01' }) } as Response
    }
    if (u.endsWith('/programs') && init?.method === 'POST') {
      return { ok: true, status: 201, json: async () => ({ id: 'prg-new', school_id: 't1', code: 'BEH', name: 'Beehive', description: null, display_order: 1, is_active: true, requires_placement_test: false, created_at: '2026-01-01', updated_at: '2026-01-01' }) } as Response
    }
    if (u.endsWith('/programs')) {
      return { ok: true, status: 200, json: async () => ([{ id: PROGRAM, school_id: 't1', code: 'FNF', name: 'Family and Friends', description: null, display_order: 1, is_active: true, requires_placement_test: opts?.requiresPlacementTest ?? false, created_at: '2026-01-01', updated_at: '2026-01-01' }]) } as Response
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

function renderScreen(path: string, permissions: string[], opts?: { deleteStatus?: number; deleteMessage?: string; requiresPlacementTest?: boolean }) {
  seedBackend(permissions, opts)
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/subjects" element={<SubjectsList />} />
            <Route path="/subjects/new" element={<SubjectForm />} />
            <Route path="/subjects/:subjectId/edit" element={<SubjectForm />} />
            <Route path="/programs" element={<ProgramsList />} />
            <Route path="/programs/new" element={<ProgramForm />} />
            <Route path="/programs/:programId/edit" element={<ProgramForm />} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('SubjectsList / SubjectForm', () => {
  it('lists subjects with permission and exposes NO delete action', async () => {
    renderScreen('/subjects', SUBJ_PERMS)
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('ENG')).toBeTruthy())
    expect(screen.getByText('English')).toBeTruthy()
    expect(screen.getByText('Edit')).toBeTruthy()
    expect(screen.getByText('Deactivate')).toBeTruthy()
    // ADR-036 R-1: deactivation replaces delete — no delete action anywhere.
    expect(screen.queryByText('Delete')).toBeNull()
  })

  it('creates a subject with the certified SubjectCreate payload (no tenant_id, no is_active)', async () => {
    const calls = seedBackend(SUBJ_PERMS)
    render(
      <MemoryRouter initialEntries={['/subjects/new']}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/subjects/new" element={<SubjectForm />} />
              <Route path="/subjects" element={<div>back</div>} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByLabelText('Code')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Code'), { target: { value: 'MATH' } })
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Mathematics' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create subject' }))
    await waitFor(() => expect(screen.getByText('back')).toBeTruthy())
    const post = calls.find((c) => c.url.endsWith('/subjects') && c.init?.method === 'POST')
    expect(post).toBeTruthy()
    const body = JSON.parse(String(post?.init?.body ?? '{}'))
    expect(body).toEqual({ code: 'MATH', name: 'Mathematics', description: null, display_order: 1, color: null, icon: null })
    expect(body.is_active).toBeUndefined()
    expect(body.tenant_id).toBeUndefined()
  })

  it('edits a subject and can deactivate via the is_active lifecycle edge', async () => {
    renderScreen(`/subjects/${SUBJECT}/edit`, SUBJ_PERMS)
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect((screen.getByLabelText('Code') as HTMLInputElement).value).toBe('ENG'))
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'English Language' } })
    fireEvent.change(screen.getByLabelText('Status'), { target: { value: 'false' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save subject' }))
    await waitFor(() => expect(screen.getByText('Subjects')).toBeTruthy())
  })
})

describe('ProgramsList / ProgramForm', () => {
  it('lists programs and shows actions according to permissions', async () => {
    renderScreen('/programs', PROG_PERMS)
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('FNF')).toBeTruthy())
    expect(screen.getByText('Family and Friends')).toBeTruthy()
    expect(screen.getByText('+ Add Program')).toBeTruthy()
    expect(screen.getByText('Edit')).toBeTruthy()
    expect(screen.getByText('Deactivate')).toBeTruthy()
    expect(screen.getByText('Delete')).toBeTruthy()
    expect(screen.getByText('Curricula →')).toBeTruthy()
  })

  it('hides create/edit/delete actions without the permissions', async () => {
    renderScreen('/programs', ['programs.view'])
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('FNF')).toBeTruthy())
    expect(screen.queryByText('+ Add Program')).toBeNull()
    expect(screen.queryByText('Edit')).toBeNull()
    expect(screen.queryByText('Delete')).toBeNull()
  })

  it('creates a program with the certified ProgramCreate payload (no tenant_id)', async () => {
    const calls = seedBackend(PROG_PERMS)
    render(
      <MemoryRouter initialEntries={['/programs/new']}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/programs/new" element={<ProgramForm />} />
              <Route path="/programs" element={<div>back</div>} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByLabelText('Code')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Code'), { target: { value: 'BEH' } })
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Beehive' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create program' }))
    await waitFor(() => expect(screen.getByText('back')).toBeTruthy())
    const post = calls.find((c) => c.url.endsWith('/programs') && c.init?.method === 'POST')
    expect(post).toBeTruthy()
    const body = JSON.parse(String(post?.init?.body ?? '{}'))
    // ACT-23 (ADR-033 §20.6) added exactly one field to this payload:
    // ``requires_placement_test``, defaulting to false. No policy object, no
    // score, no band and no fee ride along with it.
    expect(body).toEqual({ code: 'BEH', name: 'Beehive', description: null, display_order: 1, is_active: true, requires_placement_test: false })
    expect(body.tenant_id).toBeUndefined()
  })

  it('edits a program and toggles is_active (no status enum)', async () => {
    const calls = seedBackend(PROG_PERMS)
    render(
      <MemoryRouter initialEntries={[`/programs/${PROGRAM}/edit`]}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/programs/:programId/edit" element={<ProgramForm />} />
              <Route path="/programs" element={<div>back</div>} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect((screen.getByLabelText('Code') as HTMLInputElement).value).toBe('FNF'))
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Family and Friends 2nd Ed' } })
    fireEvent.change(screen.getByLabelText('Status'), { target: { value: 'false' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save program' }))
    await waitFor(() => expect(screen.getByText('back')).toBeTruthy())
    const put = calls.find((c) => c.url.endsWith(`/programs/${PROGRAM}`) && c.init?.method === 'PUT')
    expect(put).toBeTruthy()
    const body = JSON.parse(String(put?.init?.body ?? '{}'))
    expect(body.is_active).toBe(false)
    expect(body.name).toBe('Family and Friends 2nd Ed')
  })

  // ------------------------------------------------------------------
  // ACT-23 — ``requires_placement_test`` on Program (ADR-033 §20, A2).
  // The control declares *whether* a placement test is required, never
  // *how* it is scored. The flag gates nothing here: the gate is ACT-25.
  // ------------------------------------------------------------------

  it('defaults the placement-test control to "Not required" on a new program', async () => {
    seedBackend(PROG_PERMS)
    render(
      <MemoryRouter initialEntries={['/programs/new']}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/programs/new" element={<ProgramForm />} />
              <Route path="/programs" element={<div>back</div>} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByLabelText('Code')).toBeTruthy())
    const select = screen.getByLabelText('Placement test') as HTMLSelectElement
    expect(select.value).toBe('false')
    // ACT-23 field 14: the form declares the requirement and nothing else —
    // no score, no band, no threshold, no fee input rides along.
    expect(screen.queryByLabelText(/score/i)).toBeNull()
    expect(screen.queryByLabelText(/band/i)).toBeNull()
    expect(screen.queryByLabelText(/threshold/i)).toBeNull()
    expect(screen.queryByLabelText(/fee/i)).toBeNull()
  })

  it('creates a program that requires a placement test', async () => {
    const calls = seedBackend(PROG_PERMS)
    render(
      <MemoryRouter initialEntries={['/programs/new']}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/programs/new" element={<ProgramForm />} />
              <Route path="/programs" element={<div>back</div>} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByLabelText('Code')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Code'), { target: { value: 'BEH' } })
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Beehive' } })
    fireEvent.change(screen.getByLabelText('Placement test'), { target: { value: 'true' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create program' }))
    await waitFor(() => expect(screen.getByText('back')).toBeTruthy())
    const post = calls.find((c) => c.url.endsWith('/programs') && c.init?.method === 'POST')
    const body = JSON.parse(String(post?.init?.body ?? '{}')) as Record<string, unknown>
    expect(body.requires_placement_test).toBe(true)
    // Exactly one placement key crosses the wire (A2 §20.8).
    expect(Object.keys(body).filter((k) => k.includes('placement'))).toEqual(['requires_placement_test'])
  })

  it('loads the placement-test flag when editing and can clear it', async () => {
    const calls = seedBackend(PROG_PERMS, { requiresPlacementTest: true })
    render(
      <MemoryRouter initialEntries={[`/programs/${PROGRAM}/edit`]}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/programs/:programId/edit" element={<ProgramForm />} />
              <Route path="/programs" element={<div>back</div>} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect((screen.getByLabelText('Code') as HTMLInputElement).value).toBe('FNF'))
    // The saved requirement round-trips into the control.
    expect((screen.getByLabelText('Placement test') as HTMLSelectElement).value).toBe('true')
    fireEvent.change(screen.getByLabelText('Placement test'), { target: { value: 'false' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save program' }))
    await waitFor(() => expect(screen.getByText('back')).toBeTruthy())
    const put = calls.find((c) => c.url.endsWith(`/programs/${PROGRAM}`) && c.init?.method === 'PUT')
    const body = JSON.parse(String(put?.init?.body ?? '{}')) as Record<string, unknown>
    // Clearing is unguarded — no placement result exists yet to strand.
    expect(body.requires_placement_test).toBe(false)
  })

  it('shows the placement-test column on the programs list', async () => {
    renderScreen('/programs', PROG_PERMS, { requiresPlacementTest: true })
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('FNF')).toBeTruthy())
    expect(screen.getByText('Placement test')).toBeTruthy()
    expect(screen.getByText('Required')).toBeTruthy()
  })

  it('renders a dash on the programs list when no placement test is required', async () => {
    renderScreen('/programs', PROG_PERMS, { requiresPlacementTest: false })
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('FNF')).toBeTruthy())
    expect(screen.getByText('Placement test')).toBeTruthy()
    expect(screen.queryByText('Required')).toBeNull()
    expect(screen.getByText('—')).toBeTruthy()
  })

  it('surfaces the backend 409 delete guard message without bypassing it', async () => {
    seedBackend(PROG_PERMS, { deleteStatus: 409, deleteMessage: 'Program prg-1 is referenced by 1 row(s) in `curricula` — deletion refused' })
    render(
      <MemoryRouter initialEntries={['/programs']}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/programs" element={<ProgramsList />} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('FNF')).toBeTruthy())
    window.confirm = vi.fn(() => true)
    fireEvent.click(screen.getByText('Delete'))
    await waitFor(() => expect(screen.getByText(/referenced by 1 row\(s\) in `curricula`/)).toBeTruthy())
    // the program remains listed (guard respected, no cascade)
    expect(screen.getByText('Family and Friends')).toBeTruthy()
  })
})
