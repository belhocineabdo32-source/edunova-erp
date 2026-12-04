import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import SubjectsList from './SubjectsList'

const PERMS = ['subjects.view', 'subjects.create', 'subjects.update']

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

function seedBackend() {
  const ok = (data: unknown) => ({ ok: true, status: 200, json: async () => data }) as Response
  vi.stubGlobal('fetch', vi.fn(async (url: RequestInfo) => {
    const u = String(url)
    if (u.endsWith('/auth/login')) return ok({ access_token: 'tok', refresh_token: 'rt' })
    if (u.endsWith('/users/me')) {
      return ok({ user_id: 'u1', roles: ['School Admin'], permissions: PERMS, tenant_id: 't1' })
    }
    if (u.endsWith('/subjects')) {
      return ok([
        subjectRow('sub-en', 'ENG', 'English'),
        subjectRow('sub-math', 'MATH', 'Mathematics'),
      ])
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

async function renderList() {
  seedBackend()
  render(
    <MemoryRouter initialEntries={['/subjects']}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/subjects" element={<SubjectsList />} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
  await waitFor(() => expect(screen.getByText('ENG')).toBeTruthy())
}

describe('SubjectsList search', () => {
  beforeEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('filters the loaded subject list by code or name without a new API contract', async () => {
    await renderList()
    expect(screen.getByText('Mathematics')).toBeTruthy()

    fireEvent.change(screen.getByLabelText('Search subjects'), { target: { value: 'math' } })
    await waitFor(() => expect(screen.queryByText('ENG')).toBeNull())
    expect(screen.getByText('MATH')).toBeTruthy()
    expect(screen.getByText('Mathematics')).toBeTruthy()

    fireEvent.change(screen.getByLabelText('Search subjects'), { target: { value: 'eng' } })
    await waitFor(() => expect(screen.queryByText('Mathematics')).toBeNull())
    expect(screen.getByText('English')).toBeTruthy()

    fireEvent.change(screen.getByLabelText('Search subjects'), { target: { value: '' } })
    await waitFor(() => expect(screen.getByText('Mathematics')).toBeTruthy())
    expect(screen.getByText('English')).toBeTruthy()
  })

  it('shows an honest empty state when no subject matches', async () => {
    await renderList()
    fireEvent.change(screen.getByLabelText('Search subjects'), { target: { value: 'history' } })
    await waitFor(() => expect(screen.getByText('No subjects match the search')).toBeTruthy())
  })
})
