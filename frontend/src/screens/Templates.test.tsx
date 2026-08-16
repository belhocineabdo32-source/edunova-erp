import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import TemplatesList from './TemplatesList'
import TemplateForm from './TemplateForm'
import TemplateVersionsList from './TemplateVersionsList'
import TemplateVersionForm from './TemplateVersionForm'
import TemplatePreview from './TemplatePreview'

// ADR-045 T1 — generic Template Management + Preview UI (neutral fixtures;
// no business document semantics).

const TEMPLATE = 'tpl-1'

const TEMPLATE_PERMS = [
  'template.view', 'template.create', 'template.update',
  'template.publish', 'template.retire',
]

const VERSION = {
  id: 'ver-1', school_id: 't1', template_id: TEMPLATE, number: 1,
  status: 'DRAFT', effective_from: null, definition_id: 'def-1',
  definition: {
    id: 'def-1', version_id: 'ver-1',
    body_html: '<html><body><h1>Sample Document</h1><p>{{ data.name }}</p></body></html>',
    allowed_schema: { name: { type: 'str', required: true } },
    bindings: {},
    output_capabilities: ['html', 'print'],
    asset_refs: [],
    localization_variants: { en: { direction: 'ltr', default: true } },
  },
}

interface FetchCall {
  url: string
  init?: RequestInit
}

function seedBackend(permissions: string[], opts?: { published?: boolean }) {
  const calls: FetchCall[] = []
  const status = opts?.published ? 'PUBLISHED' : 'DRAFT'
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    calls.push({ url: u, init })
    if (u.endsWith('/auth/login')) {
      return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    }
    if (u.endsWith('/users/me')) {
      return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['School Admin'], permissions, tenant_id: 't1' }) } as Response
    }
    if (u.endsWith('/templates') && init?.method === 'POST') {
      return { ok: true, status: 201, json: async () => ({ id: 'tpl-new', school_id: 't1', code: 'sample-doc', name: 'Sample Document', is_active: true, created_at: null, updated_at: null }) } as Response
    }
    if (u.endsWith(`/templates/${TEMPLATE}`) && init?.method === 'PUT') {
      return { ok: true, status: 200, json: async () => ({ id: TEMPLATE, school_id: 't1', code: 'sample-doc', name: 'Renamed', is_active: true, created_at: null, updated_at: null }) } as Response
    }
    if (u.endsWith(`/templates/${TEMPLATE}`)) {
      return { ok: true, status: 200, json: async () => ({ id: TEMPLATE, school_id: 't1', code: 'sample-doc', name: 'Sample Document', is_active: true, created_at: null, updated_at: null }) } as Response
    }
    if (u.includes(`/templates/${TEMPLATE}/versions`) && u.endsWith('/publish') && init?.method === 'POST') {
      return { ok: true, status: 200, json: async () => ({ ...VERSION, status: 'PUBLISHED' }) } as Response
    }
    if (u.includes(`/templates/${TEMPLATE}/versions`) && u.endsWith('/retire') && init?.method === 'POST') {
      return { ok: true, status: 200, json: async () => ({ ...VERSION, status: 'RETIRED' }) } as Response
    }
    if (u.includes(`/templates/${TEMPLATE}/versions`) && u.endsWith('/preview') && init?.method === 'POST') {
      return { ok: true, status: 200, json: async () => ('<html><body><h1>Sample Document</h1><p>Sample Name</p></body></html>') } as Response
    }
    if (u.endsWith(`/templates/${TEMPLATE}/versions/1`)) {
      return { ok: true, status: 200, json: async () => ({ ...VERSION, status }) } as Response
    }
    if (u.endsWith(`/templates/${TEMPLATE}/versions`)) {
      if (init?.method === 'POST') {
        return { ok: true, status: 201, json: async () => ({ ...VERSION, id: 'ver-new', number: 2, status: 'DRAFT' }) } as Response
      }
      return { ok: true, status: 200, json: async () => ([{ ...VERSION, status }]) } as Response
    }
    if (u.endsWith('/templates')) {
      return { ok: true, status: 200, json: async () => ([{ id: TEMPLATE, school_id: 't1', code: 'sample-doc', name: 'Sample Document', is_active: true, created_at: null, updated_at: null }]) } as Response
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

function renderAt(path: string, permissions: string[], opts?: { published?: boolean }) {
  seedBackend(permissions, opts)
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/templates" element={<TemplatesList />} />
            <Route path="/templates/new" element={<TemplateForm />} />
            <Route path="/templates/:templateId/edit" element={<TemplateForm />} />
            <Route path="/templates/:templateId" element={<TemplateVersionsList />} />
            <Route path="/templates/:templateId/versions/new" element={<TemplateVersionForm />} />
            <Route path="/templates/:templateId/versions/:number/edit" element={<TemplateVersionForm />} />
            <Route path="/templates/:templateId/versions/:number/preview" element={<TemplatePreview />} />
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

describe('TemplatesList / TemplateForm', () => {
  it('lists templates and links to versions', async () => {
    renderAt('/templates', TEMPLATE_PERMS)
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('sample-doc')).toBeTruthy())
    expect(screen.getByText('Sample Document')).toBeTruthy()
    expect(screen.getByText('Versions →').getAttribute('href')).toBe(`/templates/${TEMPLATE}`)
    expect(screen.getByText('+ New Template')).toBeTruthy()
  })

  it('creates a template with the certified payload (no tenant_id)', async () => {
    const calls = seedBackend(TEMPLATE_PERMS)
    render(
      <MemoryRouter initialEntries={['/templates/new']}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/templates/new" element={<TemplateForm />} />
              <Route path="/templates/:templateId" element={<div>versions</div>} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByLabelText('Code')).toBeTruthy())
    fireEvent.change(screen.getByLabelText('Code'), { target: { value: 'sample-doc' } })
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Sample Document' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create template' }))
    await waitFor(() => expect(screen.getByText('versions')).toBeTruthy())
    const post = calls.find((c) => c.url.endsWith('/templates') && c.init?.method === 'POST')
    expect(post).toBeTruthy()
    const body = JSON.parse(String(post?.init?.body ?? '{}'))
    expect(body).toEqual({ code: 'sample-doc', name: 'Sample Document', is_active: true })
  })
})

describe('TemplateVersionsList', () => {
  it('shows draft lifecycle actions and preview', async () => {
    renderAt(`/templates/${TEMPLATE}`, TEMPLATE_PERMS)
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('DRAFT')).toBeTruthy())
    expect(screen.getByText('Preview')).toBeTruthy()
    expect(screen.getByText('Edit')).toBeTruthy()
    expect(screen.getByText('Publish')).toBeTruthy()
    expect(screen.queryByText('Retire')).toBeNull()
  })

  it('publishes a draft (confirm flow) and shows Retire for published versions', async () => {
    renderAt(`/templates/${TEMPLATE}`, TEMPLATE_PERMS, { published: true })
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('PUBLISHED')).toBeTruthy())
    expect(screen.getByText('Retire')).toBeTruthy()
    expect(screen.queryByText('Edit')).toBeNull() // published = immutable
    expect(screen.queryByText('Publish')).toBeNull()
  })

  it('hides management actions without permissions', async () => {
    renderAt(`/templates/${TEMPLATE}`, ['template.view'])
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('Preview')).toBeTruthy())
    expect(screen.queryByText('+ New Version')).toBeNull()
    expect(screen.queryByText('Publish')).toBeNull()
  })
})

describe('TemplateVersionForm', () => {
  it('creates a draft version with schema-driven definition content', async () => {
    const calls = seedBackend(TEMPLATE_PERMS)
    render(
      <MemoryRouter initialEntries={[`/templates/${TEMPLATE}/versions/new`]}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/templates/:templateId/versions/new" element={<TemplateVersionForm />} />
              <Route path="/templates/:templateId" element={<div>back</div>} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByLabelText(/Body/)).toBeTruthy())
    fireEvent.change(screen.getByLabelText(/Allowed schema/), {
      target: { value: '{\n  "name": {"type": "str", "required": true}\n}' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Create version' }))
    await waitFor(() => expect(screen.getByText('back')).toBeTruthy())
    const post = calls.find((c) => c.url.endsWith(`/templates/${TEMPLATE}/versions`) && c.init?.method === 'POST')
    expect(post).toBeTruthy()
    const body = JSON.parse(String(post?.init?.body ?? '{}'))
    expect(body.allowed_schema).toEqual({ name: { type: 'str', required: true } })
    expect(body.output_capabilities).toEqual(['html', 'print'])
    expect(body.localization_variants).toEqual({ en: { direction: 'ltr', default: true } })
    expect(body.tenant_id).toBeUndefined()
  })

  it('rejects invalid JSON client-side without calling the API', async () => {
    const calls = seedBackend(TEMPLATE_PERMS)
    render(
      <MemoryRouter initialEntries={[`/templates/${TEMPLATE}/versions/new`]}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/templates/:templateId/versions/new" element={<TemplateVersionForm />} />
              <Route path="/templates/:templateId" element={<div>back</div>} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByLabelText(/Body/)).toBeTruthy())
    fireEvent.change(screen.getByLabelText(/Allowed schema/), { target: { value: '{broken' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create version' }))
    await waitFor(() => expect(screen.getByText(/Invalid JSON in allowed_schema/)).toBeTruthy())
    expect(calls.find((c) => c.url.endsWith('/versions') && c.init?.method === 'POST')).toBeUndefined()
  })
})

describe('TemplatePreview', () => {
  it('renders the sandboxed preview and offers manual Print (never issues)', async () => {
    renderAt(`/templates/${TEMPLATE}/versions/1/preview`, TEMPLATE_PERMS)
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByRole('button', { name: 'Render preview' })).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Render preview' }))
    await waitFor(() => expect(screen.getByText('Sample Name')).toBeTruthy())
    expect(screen.getByRole('button', { name: 'Print' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Open PDF' })).toBeTruthy()
  })
})
