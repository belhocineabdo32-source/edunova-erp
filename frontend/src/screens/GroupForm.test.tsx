import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import GroupForm from '../screens/GroupForm'
import GroupsList from '../screens/GroupsList'

const SUBJECT = 'sub-1'
const PROGRAM = 'prg-1'
const LEVEL = 'lvl-1'
const CURRICULUM = 'cur-1'
const GROUP_ID = 'grp-1'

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
    if (u.endsWith('/subjects')) {
      return { ok: true, status: 200, json: async () => ([{ id: SUBJECT, code: 'MATH', name: 'Math' }]) } as Response
    }
    if (u.endsWith('/curricula')) {
      return { ok: true, status: 200, json: async () => ([{ id: CURRICULUM, code: 'CUR', name: 'Default', program_id: PROGRAM }]) } as Response
    }
    if (u.endsWith('/programs')) {
      return { ok: true, status: 200, json: async () => ([{ id: PROGRAM, code: 'PRG-B1', name: 'B1' }]) } as Response
    }
    if (u.endsWith('/levels')) {
      return { ok: true, status: 200, json: async () => ([{ id: LEVEL, code: 'L1', name: 'Level 1', curriculum_id: CURRICULUM }]) } as Response
    }
    if (u.endsWith(`/groups/${GROUP_ID}`)) {
      return {
        ok: true, status: 200,
        json: async () => ({ id: GROUP_ID, code: 'G-A1', name: 'Group A1', subject_id: SUBJECT, program_id: PROGRAM, level_id: LEVEL, min_capacity: 1, max_capacity: 30, status: 'PLANNING', is_active: true }),
      } as Response
    }
    if (u.endsWith('/groups')) {
      return {
        ok: true, status: 201,
        json: async () => ({ id: 'grp-new', code: 'G-NEW', name: 'New Group', subject_id: SUBJECT, program_id: PROGRAM, level_id: LEVEL, min_capacity: 1, max_capacity: 30, status: 'PLANNING', is_active: true }),
      } as Response
    }
    if (u.includes(`/groups/${GROUP_ID}`)) {
      return {
        ok: true, status: 200,
        json: async () => ({ id: GROUP_ID, code: 'G-A1', name: 'Group A1 Edited', subject_id: SUBJECT, program_id: PROGRAM, level_id: LEVEL, min_capacity: 1, max_capacity: 40, status: 'ACTIVE', is_active: true }),
      } as Response
    }
    if (u.startsWith('/groups?')) {
      return {
        ok: true, status: 200,
        json: async () => ([{ id: GROUP_ID, code: 'G-A1', name: 'Group A1', min_capacity: 1, max_capacity: 30, status: 'PLANNING' }]),
      } as Response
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
      <button data-testid="do-login" onClick={() => void login('a@b.c', 'pw')}>login</button>
      {children}
    </div>
  )
}

function renderAt(path: string, permissions: string[]) {
  seedBackend(permissions)
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/groups/new" element={<GroupForm />} />
            <Route path="/groups/:groupId/edit" element={<GroupForm />} />
            <Route path="/groups/:groupId" element={<div data-testid="group-detail-route">group detail</div>} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.click(screen.getByTestId('do-login'))
}

function fetchMockCalls(): FetchCall[] {
  const m = globalThis.fetch as unknown as { mock?: { calls: Array<[unknown, unknown]> } }
  if (!m.mock) return []
  return m.mock.calls.map(([url, init]) => ({ url: String(url), init: init as RequestInit | undefined }))
}

describe('GroupForm (create mode)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('submits the certified GroupCreate payload and navigates to the new group', async () => {
    renderAt('/groups/new', ['groups.create', 'groups.view', 'subjects.view', 'programs.view', 'curriculum.view', 'levels.view'])
    await waitFor(() => expect(screen.getByLabelText('Code')).toBeTruthy())
    await waitFor(() => expect(screen.getByRole('option', { name: 'MATH · Math' })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Code'), { target: { value: 'G-NEW' } })
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'New Group' } })
    fireEvent.change(screen.getByLabelText('Min capacity'), { target: { value: '2' } })
    fireEvent.change(screen.getByLabelText('Max capacity'), { target: { value: '25' } })
    fireEvent.change(screen.getByLabelText('Subject'), { target: { value: SUBJECT } })
    fireEvent.change(screen.getByLabelText('Program'), { target: { value: PROGRAM } })
    fireEvent.change(screen.getByLabelText('Curriculum'), { target: { value: CURRICULUM } })
    fireEvent.change(screen.getByLabelText('Level'), { target: { value: LEVEL } })
    fireEvent.click(screen.getByRole('button', { name: 'Create group' }))
    await waitFor(() => expect(screen.getByTestId('group-detail-route')).toBeTruthy())
    const create = fetchMockCalls().find((c) => c.url === '/groups' && c.init?.method === 'POST')
    expect(create).toBeTruthy()
    const body = JSON.parse(String(create!.init!.body))
    expect(body).toMatchObject({
      code: 'G-NEW', name: 'New Group', subject_id: SUBJECT, program_id: PROGRAM, level_id: LEVEL,
      min_capacity: 2, max_capacity: 25, status: 'PLANNING', is_active: true,
    })
    expect(body).not.toHaveProperty('tenant_id')
  })

  it('validates required fields, capacities and refs client-side without calling the API', async () => {
    const calls = seedBackend(['groups.create', 'groups.view', 'subjects.view', 'programs.view', 'curriculum.view', 'levels.view'])
    render(
      <MemoryRouter initialEntries={['/groups/new']}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/groups/new" element={<GroupForm />} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByLabelText('Code')).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Create group' }))
    await waitFor(() => expect(screen.getByText(/Code and name are required/)).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Code'), { target: { value: 'G-X' } })
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'X' } })
    fireEvent.change(screen.getByLabelText('Min capacity'), { target: { value: '50' } })
    fireEvent.change(screen.getByLabelText('Max capacity'), { target: { value: '10' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create group' }))
    await waitFor(() => expect(screen.getByText(/min_capacity cannot exceed max_capacity/)).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Min capacity'), { target: { value: '1' } })
    fireEvent.change(screen.getByLabelText('Max capacity'), { target: { value: '10' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create group' }))
    await waitFor(() => expect(screen.getByText(/Subject is required to create a group/)).toBeTruthy())
    expect(calls.filter((c) => c.url === '/groups').length).toBe(0)
  })

  it('gates the create form for roles without groups.create', async () => {
    renderAt('/groups/new', ['groups.view'])
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
    expect(screen.queryByLabelText('Code')).toBeNull()
  })
})

describe('GroupForm (edit mode)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('prefills from GET and submits the GroupUpdate payload', async () => {
    renderAt(`/groups/${GROUP_ID}/edit`, ['groups.update', 'groups.view'])
    await waitFor(() => expect((screen.getByLabelText('Code') as HTMLInputElement).value).toBe('G-A1'))
    expect((screen.getByLabelText('Name') as HTMLInputElement).value).toBe('Group A1')
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Group A1 Edited' } })
    fireEvent.change(screen.getByLabelText('Max capacity'), { target: { value: '40' } })
    fireEvent.change(screen.getByLabelText('Status'), { target: { value: 'ACTIVE' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save group' }))
    await waitFor(() => expect(screen.getByTestId('group-detail-route')).toBeTruthy())
    const put = fetchMockCalls().find((c) => c.url === `/groups/${GROUP_ID}` && c.init?.method === 'PUT')
    expect(put).toBeTruthy()
    const body = JSON.parse(String(put!.init!.body))
    // Status CHANGED (PLANNING → ACTIVE) → included; the domain rejects
    // no-op status transitions, so unchanged status must be omitted.
    expect(body).toMatchObject({ name: 'Group A1 Edited', max_capacity: 40, status: 'ACTIVE', code: 'G-A1' })
    expect(body).not.toHaveProperty('tenant_id')
  })

  it('omits status from the update payload when unchanged (no-op transitions are rejected by the backend)', async () => {
    renderAt(`/groups/${GROUP_ID}/edit`, ['groups.update', 'groups.view'])
    await waitFor(() => expect((screen.getByLabelText('Code') as HTMLInputElement).value).toBe('G-A1'))
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Only Name Changed' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save group' }))
    await waitFor(() => expect(screen.getByTestId('group-detail-route')).toBeTruthy())
    const put = fetchMockCalls().find((c) => c.url === `/groups/${GROUP_ID}` && c.init?.method === 'PUT')
    expect(put).toBeTruthy()
    const body = JSON.parse(String(put!.init!.body))
    expect(body).not.toHaveProperty('status')
    expect(body.name).toBe('Only Name Changed')
  })

  it('gates the edit form for roles without groups.update', async () => {
    renderAt(`/groups/${GROUP_ID}/edit`, ['groups.view'])
    await waitFor(() => expect(screen.getByText('No access')).toBeTruthy())
  })
})

describe('GroupsList CRUD affordances', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('shows Add button and Edit links only for granted permissions', async () => {
    seedBackend(['groups.view', 'groups.create', 'groups.update'])
    render(
      <MemoryRouter initialEntries={['/groups']}>
        <AuthProvider>
          <Harness>
            <GroupsList />
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByRole('link', { name: '+ Add Group' })).toBeTruthy())
    expect(screen.getByRole('link', { name: 'Edit' })).toBeTruthy()
  })

  it('hides Add button and Edit links without the permissions', async () => {
    seedBackend(['groups.view'])
    render(
      <MemoryRouter initialEntries={['/groups']}>
        <AuthProvider>
          <Harness>
            <GroupsList />
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('G-A1')).toBeTruthy())
    expect(screen.queryByRole('link', { name: '+ Add Group' })).toBeNull()
    expect(screen.queryAllByRole('link', { name: 'Edit' }).length).toBe(0)
  })
})

// D1 / acceptance Scenario E — a Program with no recorded Subject must be
// *explicitly represented* as unassigned, never silently presented as belonging
// to whichever Subject the operator happens to have chosen. It stays selectable,
// because the Programs D1 held pending an owner ruling include an active one
// (PRG-PL1) with a live group and enrollments whose work must remain recordable.
describe('GroupForm — unassigned Program representation (D1 / Scenario E)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('labels a Program with no recorded Subject as unassigned', async () => {
    renderAt('/groups/new', [
      'groups.create', 'groups.view', 'subjects.view', 'programs.view',
      'curriculum.view', 'levels.view',
    ])
    await waitFor(() => expect(screen.getByLabelText('Code')).toBeTruthy())

    // D2: programOptions are empty until a Subject is selected.
    await waitFor(() => expect(screen.getByRole('option', { name: 'MATH · Math' })).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Subject'), { target: { value: SUBJECT } })

    // The fixture Program carries no subject_id — exactly the state of the three
    // Programs D1 held (`eng`, `PRG-B1`, `PRG-PL1`).
    await waitFor(() =>
      expect(
        screen.getByRole('option', { name: 'PRG-B1 · B1 (no subject recorded)' }),
      ).toBeTruthy(),
    )
  })
})
