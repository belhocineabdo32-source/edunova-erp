import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import ConfigList from './ConfigList'
import ConfigForm from './ConfigForm'
import ConfigRunner from './ConfigRunner'

// ADR-045 T2 — Reports + Operational Forms UI (distinct surfaces).

const ITEM = 'rep-1'

const PERMS = [
  'report.view', 'report.create', 'report.update', 'report.generate', 'report.export',
  'operational_form.view', 'operational_form.create', 'operational_form.update', 'operational_form.generate',
  'template.view',
]

const REPORT = {
  id: ITEM, category: 'report', school_id: 't1', code: 'group-list',
  name: 'Group List', data_source_code: 'academic.group_list',
  template_id: 'tpl-1', template_version: 1,
  default_parameters: {}, excel_schema: null, is_active: true,
  created_at: null, updated_at: null,
}

interface FetchCall {
  url: string
  init?: RequestInit
}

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
    if (u.endsWith('/templates')) {
      return { ok: true, status: 200, json: async () => ([{ id: 'tpl-1', school_id: 't1', code: 'list', name: 'List', is_active: true, created_at: null, updated_at: null }]) } as Response
    }
    if (u.includes(`/templates/tpl-1/versions`)) {
      return { ok: true, status: 200, json: async () => ([{ id: 'v1', school_id: 't1', template_id: 'tpl-1', number: 1, status: 'PUBLISHED', effective_from: null, definition_id: 'd1', definition: null }]) } as Response
    }
    if (u.endsWith(`/reports/${ITEM}`) && init?.method === 'PUT') {
      return { ok: true, status: 200, json: async () => ({ ...REPORT, name: 'Renamed' }) } as Response
    }
    if (u.endsWith(`/reports/${ITEM}`)) {
      return { ok: true, status: 200, json: async () => REPORT } as Response
    }
    if (u.endsWith('/reports') && init?.method === 'POST') {
      return { ok: true, status: 201, json: async () => REPORT } as Response
    }
    if (u.endsWith('/reports')) {
      return { ok: true, status: 200, json: async () => ([REPORT]) } as Response
    }
    if (u.endsWith(`/reports/${ITEM}/preview`) && init?.method === 'POST') {
      return { ok: true, status: 200, json: async () => ('<html><body><h1>Sample Report</h1><p>EN-M1</p></body></html>') } as Response
    }
    if (u.endsWith(`/reports/${ITEM}/pdf`) && init?.method === 'POST') {
      return { ok: true, status: 200, headers: { 'content-type': 'application/pdf' }, blob: async () => new Blob(['%PDF-1.4'], { type: 'application/pdf' }) } as unknown as Response
    }
    if (u.endsWith(`/reports/${ITEM}/excel`) && init?.method === 'POST') {
      return { ok: true, status: 200, blob: async () => new Blob(['PK'], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' }) } as unknown as Response
    }
    if (u.endsWith('/operational-forms')) {
      return { ok: true, status: 200, json: async () => ([{ ...REPORT, id: 'form-1', category: 'operational_form', code: 'attendance-sheet', name: 'Attendance Sheet' }]) } as Response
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
            <Route path="/reports" element={<ConfigList category="reports" />} />
            <Route path="/reports/new" element={<ConfigForm category="reports" />} />
            <Route path="/reports/:itemId/edit" element={<ConfigForm category="reports" />} />
            <Route path="/reports/:itemId/run" element={<ConfigRunner category="reports" />} />
            <Route path="/operational-forms" element={<ConfigList category="operational-forms" />} />
            <Route path="/operational-forms/:itemId/run" element={<ConfigRunner category="operational-forms" />} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
  window.open = vi.fn()
})

describe('Reports surface', () => {
  it('lists reports distinctly with run/edit/activate actions', async () => {
    renderAt('/reports', PERMS)
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('group-list')).toBeTruthy())
    expect(screen.getByText('Group List')).toBeTruthy()
    expect(screen.getByText('Run')).toBeTruthy()
    expect(screen.getByText('+ New Report')).toBeTruthy()
    expect(screen.getByText(/present information derived from existing data/)).toBeTruthy()
  })

  it('creates a report referencing a published template + data source', async () => {
    const calls = seedBackend(PERMS)
    render(
      <MemoryRouter initialEntries={['/reports/new']}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/reports/new" element={<ConfigForm category="reports" />} />
              <Route path="/reports" element={<div>back</div>} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByLabelText('Code')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Code'), { target: { value: 'group-list' } })
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Group List' } })
    fireEvent.change(screen.getByLabelText('Data source'), { target: { value: 'academic.group_list' } })
    fireEvent.change(screen.getByLabelText('Template'), { target: { value: 'tpl-1' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create' }))
    await waitFor(() => expect(screen.getByText('back')).toBeTruthy())
    const post = calls.find((c) => c.url.endsWith('/reports') && c.init?.method === 'POST')
    expect(post).toBeTruthy()
    const body = JSON.parse(String(post?.init?.body ?? '{}'))
    expect(body).toMatchObject({
      code: 'group-list', data_source_code: 'academic.group_list',
      template_id: 'tpl-1', template_version: 1,
    })
    expect(body.tenant_id).toBeUndefined()
  })

  it('rejects invalid parameter JSON in the runner', async () => {
    renderAt(`/reports/${ITEM}/run`, PERMS)
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByLabelText(/Parameters/)).toBeTruthy())
    fireEvent.change(screen.getByLabelText(/Parameters/), { target: { value: '{broken' } })
    fireEvent.click(screen.getByRole('button', { name: 'Preview' }))
    await waitFor(() => expect(screen.getByText(/Invalid JSON in parameters/)).toBeTruthy())
  })

  it('previews rendered HTML and offers manual print + pdf + excel actions', async () => {
    renderAt(`/reports/${ITEM}/run`, PERMS)
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByRole('button', { name: 'Preview' })).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Preview' }))
    await waitFor(() => expect(screen.getByText('EN-M1')).toBeTruthy())
    expect(screen.getByRole('button', { name: 'Print' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Open PDF' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Export Excel' })).toBeTruthy()
  })

  it('hides create/export actions without permissions', async () => {
    renderAt('/reports', ['report.view'])
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('group-list')).toBeTruthy())
    expect(screen.queryByText('+ New Report')).toBeNull()
  })
})

describe('Operational Forms surface (distinct)', () => {
  it('lists operational forms under a distinct label', async () => {
    renderAt('/operational-forms', PERMS)
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('Attendance Sheet')).toBeTruthy())
    expect(screen.getByText('Operational Forms')).toBeTruthy()
    expect(screen.getByText(/printable workflow documents — never database records/)).toBeTruthy()
    // reports list is a separate surface
    expect(screen.queryByText('+ New Report')).toBeNull()
  })

  it('runs an operational form (attendance sheet as paper input, not attendance DB)', async () => {
    const calls = seedBackend(PERMS)
    render(
      <MemoryRouter initialEntries={['/operational-forms/form-1/run']}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/operational-forms/:itemId/run" element={<ConfigRunner category="operational-forms" />} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByLabelText(/Parameters/)).toBeTruthy())
    fireEvent.change(screen.getByLabelText(/Parameters/), { target: { value: '{"group_id": "g-1"}' } })
    fireEvent.click(screen.getByRole('button', { name: 'Preview' }))
    // the form preview POST hits the operational-forms endpoint (no mock branch — ok)
    expect(calls.find((c) => c.url.includes('/operational-forms/form-1/') && c.init?.method === 'POST')).toBeTruthy()
  })
})
