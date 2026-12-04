import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent, within } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import ProgramsList from './ProgramsList'

const EN = 'sub-en'
const FR = 'sub-fr'

const subjectRow = (id: string, code: string, name: string) => ({
  id,
  school_id: 't1',
  code,
  name,
  description: null,
  display_order: 1,
  color: null,
  icon: null,
  is_active: true,
  created_at: '2026-01-01',
  updated_at: '2026-01-01',
})

const programRow = (id: string, code: string, name: string, subjectId: string | null) => ({
  id,
  school_id: 't1',
  code,
  name,
  description: null,
  display_order: 1,
  is_active: true,
  requires_placement_test: false,
  subject_id: subjectId,
  created_at: '2026-01-01',
  updated_at: '2026-01-01',
})

const PROGRAMS = [
  programRow('prg-fnf', 'FNF', 'Family and Friends', EN),
  programRow('prg-edito', 'EDITO', 'Édito', FR),
  programRow('prg-pl1', 'PRG-PL1', 'English Placement Track', null),
]

function seedBackend(permissions: string[]) {
  const calls: string[] = []
  const ok = (data: unknown) => ({ ok: true, status: 200, json: async () => data }) as Response
  const fetchMock = vi.fn(async (url: RequestInfo) => {
    const u = String(url)
    calls.push(u)
    if (u.endsWith('/auth/login')) return ok({ access_token: 'tok', refresh_token: 'rt' })
    if (u.endsWith('/users/me')) {
      return ok({ user_id: 'u1', roles: ['School Admin'], permissions, tenant_id: 't1' })
    }
    if (u.endsWith('/subjects')) return ok([subjectRow(EN, 'ENG', 'English'), subjectRow(FR, 'FR', 'French')])
    if (u.endsWith('/programs')) return ok(PROGRAMS)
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

async function renderList(permissions: string[]) {
  const calls = seedBackend(permissions)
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
  return calls
}

describe('ProgramsList subject context', () => {
  beforeEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('shows the authoritative subject reference and an explicit unassigned state', async () => {
    await renderList(['programs.view', 'subjects.view'])
    const table = screen.getByRole('table')

    expect(within(table).getByText('ENG · English')).toBeTruthy()
    expect(within(table).getByText('FR · French')).toBeTruthy()
    expect(within(table).getByText('No subject recorded')).toBeTruthy()
  })

  it('narrows programs by subject without inferring a subject from the program name', async () => {
    await renderList(['programs.view', 'subjects.view'])

    fireEvent.change(screen.getByLabelText('Filter programs by subject'), { target: { value: FR } })
    await waitFor(() => expect(screen.queryByText('FNF')).toBeNull())
    expect(screen.getByText('EDITO')).toBeTruthy()
    expect(screen.queryByText('PRG-PL1')).toBeNull()

    fireEvent.change(screen.getByLabelText('Filter programs by subject'), { target: { value: EN } })
    await waitFor(() => expect(screen.queryByText('EDITO')).toBeNull())
    expect(screen.getByText('FNF')).toBeTruthy()
    // PRG-PL1 has an English-sounding name but no recorded subject; it must not
    // appear under English by inference.
    expect(screen.queryByText('PRG-PL1')).toBeNull()

    fireEvent.change(screen.getByLabelText('Filter programs by subject'), { target: { value: '__no_subject__' } })
    await waitFor(() => expect(screen.queryByText('FNF')).toBeNull())
    expect(screen.getByText('PRG-PL1')).toBeTruthy()
  })

  it('searches program code and name', async () => {
    await renderList(['programs.view', 'subjects.view'])

    fireEvent.change(screen.getByLabelText('Search programs'), { target: { value: 'placement' } })
    await waitFor(() => expect(screen.queryByText('FNF')).toBeNull())
    expect(screen.getByText('PRG-PL1')).toBeTruthy()
  })

  it('does not read subjects without subjects.view and keeps unassigned programs explicit', async () => {
    const calls = await renderList(['programs.view'])

    expect(calls.some((u) => u.endsWith('/subjects'))).toBe(false)
    expect(within(screen.getByRole('table')).getByText('No subject recorded')).toBeTruthy()
    expect(screen.getByLabelText('Filter programs by subject')).toBeDisabled()
  })
})
